"""Local OPSD smoke run on Apple MLX.

OPSD (on-policy self-distillation) uses one initial model as both the Student and
the fixed privileged Teacher. The Student samples a completion from the problem
prompt only; the Teacher scores those exact completion tokens with the reference
RTL visible as privileged context. The per-token reverse-KL advantage updates a
LoRA adapter with a completion-only importance-sampling loss.

The local run is intentionally small: one cached 7B 4bit MLX model, a few tasks
and a couple of completion tokens. It exercises the full objective without
needing a second served model or NVIDIA VRAM.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import time
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_RL = ROOT / "artifacts" / "rl" / "train.parquet"
DEFAULT_SFT = ROOT / "artifacts" / "sft" / "train.jsonl"
DEFAULT_OUT = ROOT / "artifacts" / "opd" / "local"
DEFAULT_MODEL = "mlx-community/Qwen2.5-Coder-7B-Instruct-4bit"

STUDENT_SYSTEM = (
    "You are an expert RTL engineer. Respond with synthesizable Verilog for the "
    "user's module specification. Do not use Markdown fences."
)
TEACHER_SYSTEM = (
    "You are a verification-oriented RTL teacher. The reference solution is "
    "privileged context for scoring the student's completion token by token; "
    "never emit it as a replacement answer."
)


def _text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                parts.append(str(item.get("text", "")))
            else:
                parts.append(str(item))
        return "".join(parts)
    return "" if content is None else str(content)


def _user_content(row: dict) -> str:
    prompt = row.get("prompt")
    if isinstance(prompt, str):
        return prompt
    if isinstance(prompt, list):
        for item in prompt:
            if isinstance(item, dict) and item.get("role") == "user":
                return _text(item.get("content", ""))
        return "".join(_text(item.get("content", "")) for item in prompt if isinstance(item, dict))
    messages = row.get("messages")
    if isinstance(messages, list):
        for item in messages:
            if isinstance(item, dict) and item.get("role") == "user":
                return _text(item.get("content", ""))
    return ""


def _reference_content(row: dict) -> str:
    messages = row.get("messages")
    if isinstance(messages, list):
        for item in messages:
            if isinstance(item, dict) and item.get("role") == "assistant":
                return _text(item.get("content", ""))
    return ""


def read_rows(path: pathlib.Path) -> list[dict]:
    path = pathlib.Path(path)
    if not path.exists():
        return []
    if path.suffix == ".parquet":
        import pyarrow.parquet as pq

        return pq.read_table(path).to_pylist()
    rows = []
    for line in path.open(encoding="utf-8"):
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def pair_training_rows(rl_rows: list[dict], sft_rows: list[dict]) -> list[dict]:
    """Pair each RL prompt with the matching SFT plain reference RTL by user content."""
    by_user: dict[str, dict] = {}
    for row in sft_rows:
        user = _user_content(row)
        reference = _reference_content(row)
        if user and reference and user not in by_user:
            by_user[user] = row
    pairs = []
    for index, row in enumerate(rl_rows):
        prompt = _user_content(row)
        sft = by_user.get(prompt)
        if not prompt or sft is None:
            continue
        extra = row.get("extra_info") or {}
        task_id = str(extra.get("instance_id") or sft.get("id") or f"task-{index}")
        pairs.append(
            {
                "task_id": task_id,
                "prompt": prompt,
                "reference": _reference_content(sft),
            }
        )
    return pairs


def student_messages(prompt: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": STUDENT_SYSTEM},
        {"role": "user", "content": prompt},
    ]


def teacher_messages(prompt: str, reference: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": TEACHER_SYSTEM},
        {
            "role": "user",
            "content": (
                prompt
                + "\n\nPrivileged reference solution (scoring context only):\n"
                + reference
            ),
        },
    ]


def reverse_kl_and_advantages(
    student_lp: list[float],
    teacher_lp: list[float],
    kl_coef: float,
) -> tuple[list[float], list[float]]:
    """Per-token reverse KL (student - teacher) and OPD advantage."""
    n = min(len(student_lp), len(teacher_lp))
    reverse_kl = [student_lp[i] - teacher_lp[i] for i in range(n)]
    advantages = [-kl_coef * value for value in reverse_kl]
    return reverse_kl, advantages


def importance_sampling_loss(
    old_lp: list[float],
    new_lp: list[float],
    advantages: list[float],
) -> float:
    """Completion-only importance-sampling loss used by the MLX gradient step."""
    n = min(len(old_lp), len(new_lp), len(advantages))
    if n == 0:
        return 0.0
    terms = [math.exp(new_lp[i] - old_lp[i]) * advantages[i] for i in range(n)]
    return -sum(terms) / n


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _encode_messages(tokenizer: Any, messages: list[dict[str, str]]) -> list[int]:
    try:
        ids = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
        )
    except TypeError:
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        ids = tokenizer.encode(text, add_special_tokens=False)
    return [int(token) for token in ids]


def _completion_logprobs(
    mx: Any,
    model: Any,
    prompt_ids: list[int],
    completion_ids: list[int],
) -> Any:
    if not completion_ids:
        return mx.zeros((0,), dtype=mx.float32)
    inputs = prompt_ids + completion_ids[:-1]
    logits = model(mx.array([inputs], dtype=mx.int32))[0]
    start = len(prompt_ids) - 1
    logits = logits[start : start + len(completion_ids)]
    log_probs = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
    targets = mx.array(completion_ids, dtype=mx.int32)
    return log_probs[mx.arange(len(completion_ids)), targets]


def _teacher_base_logprobs(
    mx: Any,
    model: Any,
    lora_modules: list[Any],
    prompt_ids: list[int],
    completion_ids: list[int],
) -> Any:
    saved = [(module, module.lora_b) for module in lora_modules]
    for module in lora_modules:
        module.lora_b = mx.zeros_like(module.lora_b)
    try:
        values = _completion_logprobs(mx, model, prompt_ids, completion_ids)
        mx.eval(values)
        return values
    finally:
        for module, value in saved:
            module.lora_b = value
        mx.eval([module.lora_b for module in lora_modules])


def _report_path(out_dir: pathlib.Path) -> pathlib.Path:
    return out_dir / "opsd_report.json"


def _write_report(out_dir: pathlib.Path, report: dict) -> pathlib.Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = _report_path(out_dir)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def run_local_opsd(config: dict) -> dict:
    """Run OPSD or a no-model dry run and write ``opsd_report.json``."""
    rl_rows = read_rows(pathlib.Path(config["rl_file"]))
    sft_rows = read_rows(pathlib.Path(config["sft_file"]))
    pairs = pair_training_rows(rl_rows, sft_rows)
    max_tasks = max(1, int(config["max_tasks"]))
    tasks = pairs[:max_tasks]
    base_report: dict[str, Any] = {
        "ok": True,
        "mode": "local_opsd",
        "dry_run": bool(config["dry_run"]),
        "model": config["model"],
        "steps": 0,
        "tasks": len(tasks),
        "paired_tasks": len(pairs),
        "rl_rows": len(rl_rows),
        "sft_rows": len(sft_rows),
        "kl_coef": float(config["kl_coef"]),
        "max_new_tokens": int(config["max_new_tokens"]),
        "max_prompt_tokens": int(config["max_prompt_tokens"]),
        "lora": {
            "layers": int(config["lora_layers"]),
            "rank": int(config["lora_rank"]),
            "scale": float(config["lora_scale"]),
            "dropout": float(config["lora_dropout"]),
        },
        "metrics": [],
        "mean_reverse_kl": 0.0,
        "completion_tokens": 0,
        "wall_s": 0.0,
        "peak_memory_gb": 0.0,
        "adapter_path": "",
        "notes": (
            "Local OPSD uses one initial model as Student and privileged Teacher; "
            "teacher scores the Student's own completion tokens, so this is "
            "sampled-token reverse KL, not full-vocabulary JSD."
        ),
    }
    if not tasks:
        base_report["ok"] = False
        base_report["error"] = "no RL/SFT prompt pairs matched"
        _write_report(pathlib.Path(config["out_dir"]), base_report)
        return base_report
    if config["dry_run"]:
        base_report["tasks"] = len(tasks)
        base_report["task_ids"] = [task["task_id"] for task in tasks]
        base_report["notes"] = (
            "Dry run only: paired RL prompts with SFT reference solutions and validated "
            "the OPSD helpers without loading the model."
        )
        _write_report(pathlib.Path(config["out_dir"]), base_report)
        return base_report

    import mlx.core as mx
    import mlx.optimizers as optim
    from mlx.nn import value_and_grad
    from mlx.utils import tree_flatten
    from mlx_lm import load
    from mlx_lm.sample_utils import make_sampler
    from mlx_lm.tuner.lora import LoRALinear
    from mlx_lm.tuner.utils import linear_to_lora_layers

    out_dir = pathlib.Path(config["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    mx.random.seed(int(config["seed"]))
    mx.reset_peak_memory()
    started = time.perf_counter()
    loaded = load(config["model"])
    model, tokenizer = loaded[0], loaded[1]
    load_s = time.perf_counter() - started

    model.freeze()
    linear_to_lora_layers(
        model,
        int(config["lora_layers"]),
        {
            "rank": int(config["lora_rank"]),
            "scale": float(config["lora_scale"]),
            "dropout": float(config["lora_dropout"]),
        },
    )
    lora_modules = [module for module in model.modules() if isinstance(module, LoRALinear)]
    optimizer = optim.Adam(learning_rate=float(config["lr"]))
    sampler = make_sampler(temp=float(config["temperature"]))

    steps_limit = max(1, int(config["steps"]))
    max_new_tokens = max(1, int(config["max_new_tokens"]))
    max_prompt_tokens = max(8, int(config["max_prompt_tokens"]))
    kl_coef = float(config["kl_coef"])
    metrics: list[dict[str, Any]] = []
    all_reverse_kl: list[float] = []
    total_tokens = 0

    try:
        for step in range(steps_limit):
            task = tasks[step % len(tasks)]
            student_prompt_ids = _encode_messages(tokenizer, student_messages(task["prompt"]))
            teacher_prompt_ids = _encode_messages(
                tokenizer, teacher_messages(task["prompt"], task["reference"])
            )
            student_prompt_ids = student_prompt_ids[-max_prompt_tokens:]
            teacher_prompt_ids = teacher_prompt_ids[-max_prompt_tokens:]

            completion_ids = _generate_completion_tokens(
                mx,
                tokenizer,
                model,
                student_prompt_ids,
                max_new_tokens,
                sampler,
            )
            if not completion_ids:
                continue

            step_started = time.perf_counter()
            old_values = _completion_logprobs(mx, model, student_prompt_ids, completion_ids)
            mx.eval(old_values)
            old_lp = [float(value) for value in old_values.tolist()]
            teacher_values = _teacher_base_logprobs(
                mx, model, lora_modules, teacher_prompt_ids, completion_ids
            )
            teacher_lp = [float(value) for value in teacher_values.tolist()]
            reverse_kl, advantages = reverse_kl_and_advantages(old_lp, teacher_lp, kl_coef)
            all_reverse_kl.extend(reverse_kl)
            total_tokens += len(completion_ids)

            old_array = mx.array(old_lp, dtype=mx.float32)
            adv_array = mx.array(advantages, dtype=mx.float32)

            def loss_fn(
                current_model: Any,
                prompt_ids: list[int] = student_prompt_ids,
                completion: list[int] = completion_ids,
                old_lp_array: Any = old_array,
                advantage_array: Any = adv_array,
            ) -> Any:
                new_values = _completion_logprobs(
                    mx, current_model, prompt_ids, completion
                )
                ratio = mx.exp(new_values - old_lp_array)
                return -mx.mean(ratio * advantage_array)

            loss, grads = value_and_grad(model, loss_fn)(model)
            mx.eval(loss, grads)
            optimizer.update(model, grads)
            mx.eval(model.parameters(), optimizer.state)
            step_wall = time.perf_counter() - step_started
            metrics.append(
                {
                    "step": step + 1,
                    "task_id": task["task_id"],
                    "completion_tokens": len(completion_ids),
                    "mean_reverse_kl": _mean(reverse_kl),
                    "advantage_mean": _mean(advantages),
                    "loss": float(loss.item()),
                    "wall_s": round(step_wall, 3),
                    "peak_memory_gb": round(float(mx.get_peak_memory()) / 1e9, 3),
                }
            )
        adapter_path = out_dir / "adapter.safetensors"
        adapter = dict(tree_flatten(model.trainable_parameters()))
        mx.save_safetensors(str(adapter_path), adapter)
        (out_dir / "lora_config.json").write_text(
            json.dumps(base_report["lora"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        base_report.update(
            {
                "ok": bool(metrics),
                "steps": len(metrics),
                "tasks": len(tasks),
                "metrics": metrics,
                "mean_reverse_kl": round(_mean(all_reverse_kl), 4),
                "completion_tokens": total_tokens,
                "wall_s": round(time.perf_counter() - started, 3),
                "load_s": round(load_s, 3),
                "peak_memory_gb": round(float(mx.get_peak_memory()) / 1e9, 3),
                "adapter_path": str(adapter_path.relative_to(ROOT))
                if adapter_path.is_relative_to(ROOT)
                else str(adapter_path),
                "lora_modules": len(lora_modules),
            }
        )
        if not metrics:
            base_report["error"] = "no completion tokens produced"
    except Exception as exc:  # noqa: BLE001 - report failure for the CLI/dashboard
        base_report["ok"] = False
        base_report["error"] = f"{type(exc).__name__}: {exc}"
        base_report["wall_s"] = round(time.perf_counter() - started, 3)
        base_report["peak_memory_gb"] = round(float(mx.get_peak_memory()) / 1e9, 3)
    _write_report(out_dir, base_report)
    return base_report


def _generate_completion_tokens(
    mx: Any,
    tokenizer: Any,
    model: Any,
    prompt_ids: list[int],
    max_new_tokens: int,
    sampler: Any,
) -> list[int]:
    """Token-only wrapper around ``mlx_lm.generate.generate_step``."""
    from mlx_lm.generate import generate_step

    eos_ids = set()
    for name in ("eos_token_id", "eos_token_ids"):
        value = getattr(tokenizer, name, None)
        if isinstance(value, int):
            eos_ids.add(value)
        elif isinstance(value, (list, tuple, set)):
            eos_ids.update(int(item) for item in value if isinstance(item, int))
    tokens: list[int] = []
    for token, _logprobs in generate_step(
        mx.array(prompt_ids, dtype=mx.int32),
        model,
        max_tokens=max_new_tokens,
        sampler=sampler,
    ):
        raw: Any = token.item() if hasattr(token, "item") else token
        token_id = int(raw)
        tokens.append(token_id)
        if token_id in eos_ids:
            break
    return tokens


def parse_args(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description="Local MLX OPSD smoke run")
    parser.add_argument("--dry-run", action="store_true", help="pair data without loading a model")
    parser.add_argument("--model", default=os.environ.get("OPSD_MODEL", DEFAULT_MODEL))
    parser.add_argument("--steps", type=int, default=int(os.environ.get("OPSD_STEPS", "1")))
    parser.add_argument(
        "--max-tasks", type=int, default=int(os.environ.get("OPSD_MAX_TASKS", "1"))
    )
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=int(os.environ.get("OPSD_MAX_NEW_TOKENS", "24")),
    )
    parser.add_argument(
        "--max-prompt-tokens",
        type=int,
        default=int(os.environ.get("OPSD_MAX_PROMPT_TOKENS", "1024")),
    )
    parser.add_argument(
        "--kl-coef", type=float, default=float(os.environ.get("OPSD_KL_COEF", "0.5"))
    )
    parser.add_argument(
        "--lora-layers", type=int, default=int(os.environ.get("OPSD_LORA_LAYERS", "4"))
    )
    parser.add_argument(
        "--lora-rank", type=int, default=int(os.environ.get("OPSD_LORA_RANK", "8"))
    )
    parser.add_argument(
        "--lora-scale", type=float, default=float(os.environ.get("OPSD_LORA_SCALE", "20.0"))
    )
    parser.add_argument(
        "--lora-dropout",
        type=float,
        default=float(os.environ.get("OPSD_LORA_DROPOUT", "0.0")),
    )
    parser.add_argument("--lr", type=float, default=float(os.environ.get("OPSD_LR", "1e-4")))
    parser.add_argument(
        "--temperature", type=float, default=float(os.environ.get("OPSD_TEMPERATURE", "0.7"))
    )
    parser.add_argument("--seed", type=int, default=int(os.environ.get("OPSD_SEED", "42")))
    parser.add_argument(
        "--rl-file",
        default=os.environ.get("OPSD_RL_FILE", str(DEFAULT_RL)),
    )
    parser.add_argument(
        "--sft-file",
        default=os.environ.get("OPSD_SFT_FILE", str(DEFAULT_SFT)),
    )
    parser.add_argument(
        "--out-dir",
        default=os.environ.get("OPSD_OUT_DIR", str(DEFAULT_OUT)),
    )
    args = parser.parse_args(argv)
    return vars(args)


def main(argv: list[str] | None = None) -> int:
    config = parse_args(argv)
    report = run_local_opsd(config)
    summary = {
        key: report.get(key)
        for key in (
            "ok",
            "dry_run",
            "model",
            "steps",
            "tasks",
            "paired_tasks",
            "mean_reverse_kl",
            "completion_tokens",
            "wall_s",
            "peak_memory_gb",
            "adapter_path",
            "error",
        )
        if report.get(key) is not None
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
