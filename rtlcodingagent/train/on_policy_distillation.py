"""On-policy distillation (OPD): dense token-level teacher supervision on student rollouts.

The student samples from its own policy; a served teacher scores the student's own tokens.
The per-token reverse-KL estimate (logp_T - logp_S) is averaged into a dense reward and added
to the progressive outcome reward. Syntax failures and dual-sim disagreement keep the pure
outcome reward, so malformed or reward-hacking trajectories never earn a distillation bonus.
See docs/training-objectives.md for the ladder, teacher tiers and serving modes.
"""

from __future__ import annotations

import os
import pathlib

from openai import OpenAI

from rtlcodingagent.telemetry.opentelemetry_tracing import record_span, setup
from rtlcodingagent.train import reward as outcome

setup("opd")
OUT = pathlib.Path("artifacts/opd")
W_KL = float(os.environ.get("OPD_W_KL", "0.5"))
W_OUT = float(os.environ.get("OPD_W_OUT", "1.0"))
TEACHER_MODEL = os.environ.get("OPD_TEACHER_MODEL", "XiaomiMiMo/MiMo-V2.6-Pro")
_TEACHER: OpenAI | None = None


def dense_kl(student_lp: list[float], teacher_lp: list[float]) -> list[float]:
    """Single-sample reverse-KL reward per token: -(logp_S - logp_T)."""
    n = min(len(student_lp), len(teacher_lp))
    return [teacher_lp[i] - student_lp[i] for i in range(n)]


def combine(base: float, gate: str, kl: list[float]) -> float:
    if gate in ("parse", "elab", "compile", "disagree") or not kl:
        return base
    return W_OUT * base + W_KL * sum(kl) / len(kl)


def _logprob(entry) -> float:
    v = next(iter(entry.values()))
    return v["logprob"] if isinstance(v, dict) else v.logprob


def teacher_client() -> OpenAI:
    global _TEACHER
    if _TEACHER is None:
        _TEACHER = OpenAI(
            base_url=os.environ.get("OPD_TEACHER_BASE_URL", "http://localhost:8001/v1"),
            api_key=os.environ.get("OPD_TEACHER_API_KEY", "local"),
        )
    return _TEACHER


def teacher_logprobs(
    client: OpenAI, model: str, prompt: str, response: str, n_tokens: int
) -> list[float]:
    """Score the student's continuation with the teacher.

    vLLM prompt_logprobs=0 returns the logprob of each actual prompt token. The teacher is
    fed raw prompt+response text; chat-template/tokenizer alignment with the student rollout
    is an approximation pinned at kickoff (docs/training-objectives.md).
    """
    r = client.completions.create(
        model=model,
        prompt=prompt + response,
        max_tokens=1,
        temperature=0.0,
        extra_body={"prompt_logprobs": 0},
    )
    entries = (getattr(r, "prompt_logprobs", None) or [])[-n_tokens:]
    return [_logprob(e) for e in entries if e]


def _prompt_text(task: dict) -> str:
    return "\n".join(m["content"] for m in task.get("prompt", []) if m.get("role") == "user")


def compute_reward(code: str, task: dict, use_ppa: bool | None = None) -> tuple[float, str]:
    """verl custom reward: progressive outcome + dense teacher KL on the student's own tokens."""
    base, gate = outcome.compute_reward(code, task, use_ppa)
    info = task.get("extra_info", {})
    student_lp = info.get("student_logprobs") or []
    if not student_lp or gate in ("parse", "elab", "compile", "disagree"):
        return base, gate
    teacher_lp = teacher_logprobs(
        teacher_client(), TEACHER_MODEL, _prompt_text(task), code, len(student_lp)
    )
    kl = dense_kl(student_lp, teacher_lp)
    total = combine(base, gate, kl)
    record_span(
        "opd",
        {
            "task_id": info.get("id"),
            "teacher": TEACHER_MODEL,
            "mean_reverse_kl": -sum(kl) / len(kl) if kl else 0.0,
        },
        reward=total,
        gate=gate,
    )
    return total, gate


def main() -> None:
    """Audit the student-teacher KL gap on RL-pool prompts; decides whether OPD is worth running."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    pool = pq.read_table("artifacts/rl/train.parquet").to_pylist()
    student = OpenAI(
        base_url=os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1"), api_key="local"
    )
    model = os.environ.get("EVAL_MODEL", "XiaomiMiMo/MiMo-V2.6-Flash")
    rows = []
    for task in pool[: int(os.environ.get("OPD_AUDIT_N", "64"))]:
        choice = student.chat.completions.create(
            model=model,
            messages=task["prompt"],
            n=1,
            logprobs=True,
        ).choices[0]
        code = choice.message.content or ""
        lp = choice.logprobs
        student_lp = [t.logprob for t in (lp.content or [])] if lp else []
        teacher_lp = teacher_logprobs(
            teacher_client(), TEACHER_MODEL, _prompt_text(task), code, len(student_lp)
        )
        kl = dense_kl(student_lp, teacher_lp)
        base, gate = outcome.compute_reward(code, task)
        rows.append(
            {
                "task_id": task["extra_info"]["id"],
                "gate": gate,
                "outcome_reward": base,
                "mean_reverse_kl": -sum(kl) / len(kl) if kl else 0.0,
                "combined": combine(base, gate, kl),
            }
        )
    OUT.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), OUT / "audit.parquet")
    mean_kl = sum(r["mean_reverse_kl"] for r in rows) / max(1, len(rows))
    print(f"opd_audit tasks={len(rows)} mean_reverse_kl={mean_kl:.3f}")


if __name__ == "__main__":
    main()
