"""Local smoke episode for the RTL agent: golden patch (default) or one 7B rollout.

Validates wiring and latency magnitude, not model quality (docs/smoke-test.md):

- golden tier (default, `make smoke`): the recorded golden patch runs through
  the real reward ladder (syntax -> dual-sim function -> PPA) with recorded
  sandbox results, and the EpisodeTrace JSON is written and asserted.
  Pure CPU, no Docker, no downloads, CI-safe.
- model tier (`SMOKE_WITH_MODEL=1 make smoke`): one rollout of
  Qwen2.5-Coder-7B-Instruct 4bit through `run_episode` against an
  OpenAI-compatible endpoint (`SMOKE_MODEL_BASE_URL`); tool calls then hit the
  live sandbox (`make sandbox-up`, `SANDBOX_URL`). ~15 min budget.

Output lands in `artifacts/smoke/`: `episode-trace.json`, `smoke-report.json`
and `dashboard.html` (a temporary dashboard rendered from the run; the CLI
prints its `file://` link to the terminal).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import pathlib
import sys
import time

import yaml
from openai import OpenAI

from rtlcodingagent.harness.agent_loop import run_episode
from rtlcodingagent.harness.smoke_dashboard import dashboard_link, write_smoke_dashboard
from rtlcodingagent.harness.stage_smoke_pipeline import run_all_stage_smokes
from rtlcodingagent.harness.tool_call_schema import EpisodeTrace
from rtlcodingagent.sandbox.client import CompileResult, PPAResult, Sandbox, SimResult
from rtlcodingagent.train import reward as reward_module


@dataclasses.dataclass
class RecordedSandbox(Sandbox):
    """Replays recorded compile / sim / ppa results and logs every call."""

    results: dict = dataclasses.field(default_factory=dict)
    calls: list[dict] = dataclasses.field(default_factory=list)

    def compile(self, sources: dict[str, str], top: str = "dut") -> CompileResult:
        self.calls.append({"tool": "compile", "top": top, "files": sorted(sources)})
        return CompileResult(**self.results["compile"])

    def sim(
        self,
        sources: dict[str, str],
        top: str = "dut",
        simulator: str = "icarus",
        coverage: bool = False,
    ) -> SimResult:
        self.calls.append(
            {
                "tool": "sim",
                "top": top,
                "simulator": simulator,
                "coverage": coverage,
                "files": sorted(sources),
            }
        )
        return SimResult(**self.results["sim"][simulator])

    def ppa(
        self,
        sources: dict[str, str],
        top: str = "dut",
        clock_ns: float = 10.0,
        liberty: str = "nangate45",
        activity: str | None = None,
    ) -> PPAResult:
        self.calls.append({"tool": "ppa", "top": top, "liberty": liberty, "files": sorted(sources)})
        return PPAResult(**self.results["ppa"])


def load_profile(path: str | pathlib.Path) -> dict:
    profile = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(profile, dict):
        raise TypeError(f"{path}: profile must be a mapping")
    return dict(profile)


def load_smoke_task(task_path: str | pathlib.Path) -> dict:
    """Load the smoke task; `ground_truth_file` resolves to the TB source string."""
    path = pathlib.Path(task_path)
    task = json.loads(path.read_text(encoding="utf-8"))
    reward_model = task.get("reward_model", {})
    if "ground_truth_file" in reward_model:
        tb_path = pathlib.Path(reward_model["ground_truth_file"])
        if not tb_path.is_absolute():
            tb_path = pathlib.Path.cwd() / tb_path
        reward_model = {**reward_model, "ground_truth": tb_path.read_text(encoding="utf-8")}
        reward_model.pop("ground_truth_file")
        task["reward_model"] = reward_model
    return dict(task)


def run_golden_episode(
    task: dict, golden_rtl: str, recorded: RecordedSandbox, use_ppa: bool = True
) -> EpisodeTrace:
    """Replay the golden patch through the real reward ladder with recorded tools."""
    reward_module._SB = recorded
    reward_module._CACHE.clear()
    score, gate = reward_module.compute_reward(golden_rtl, task, use_ppa=use_ppa)
    trace = EpisodeTrace(
        task_id=str(task["extra_info"]["id"]),
        turns=[
            {
                "call": {"name": call["tool"], "arguments": call},
                "return": {"status": "ok", "metrics": {}},
            }
            for call in recorded.calls
        ],
        final_rtl=golden_rtl,
        reward=score,
        gate=gate,
    )
    return trace


def run_model_episode(task: dict, profile: dict) -> EpisodeTrace:
    """One rollout through the real agent loop against an OpenAI-compatible endpoint."""
    base_url = os.environ.get(str(profile.get("model_base_url_env", "SMOKE_MODEL_BASE_URL")), "")
    if not base_url:
        raise RuntimeError("model tier needs SMOKE_MODEL_BASE_URL (an OpenAI-compatible endpoint)")
    client = OpenAI(base_url=base_url, api_key=os.environ.get("SMOKE_MODEL_API_KEY", "smoke"))
    return run_episode(
        client,
        str(profile.get("model_id", "Qwen/Qwen2.5-Coder-7B-Instruct")),
        task,
        max_turns=int(profile.get("max_turns", 6)),
    )


def run_smoke(
    profile: dict,
    with_model: bool,
    live_sandbox: bool,
    out_dir: pathlib.Path,
) -> dict:
    started = time.perf_counter()
    task = load_smoke_task(profile["task"])
    task_id = str(task["extra_info"]["id"])
    top = str(task["extra_info"].get("top", "dut"))
    out_dir.mkdir(parents=True, exist_ok=True)

    recorded_calls: list[dict] = []
    golden_rtl = pathlib.Path(profile["golden_patch"]).read_text(encoding="utf-8")
    if with_model:
        trace = run_model_episode(task, profile)
    else:
        if live_sandbox:
            reward_module._CACHE.clear()
            score, gate = reward_module.compute_reward(golden_rtl, task, use_ppa=True)
            trace = EpisodeTrace(task_id=task_id, final_rtl=golden_rtl, reward=score, gate=gate)
        else:
            recorded = RecordedSandbox(
                results=json.loads(
                    pathlib.Path(profile["recorded_tool_results"]).read_text(encoding="utf-8")
                )
            )
            trace = run_golden_episode(task, golden_rtl, recorded)
            recorded_calls = recorded.calls

    min_reward = float(profile.get("min_reward", 0.9))
    trace_path = out_dir / "episode-trace.json"
    trace_path.write_text(trace.model_dump_json(indent=2), encoding="utf-8")

    if with_model:
        acceptance = {
            "task_id_matches": trace.task_id == task_id,
            "reward_computed": trace.reward is not None,
            "gate_recorded": bool(trace.gate),
            "trace_written": trace_path.exists(),
        }
    else:
        acceptance = {
            "gate_reached_ppa": trace.gate == "ppa",
            "reward_at_or_above_min": trace.reward is not None and trace.reward >= min_reward,
            "tool_top_from_task": all(call.get("top") == top for call in recorded_calls),
            "trace_written": trace_path.exists(),
        }
    stage_smokes = run_all_stage_smokes(
        profile=profile,
        task=task,
        golden_rtl=trace.final_rtl or golden_rtl,
        recorded_calls=recorded_calls,
        turns_count=len(trace.turns),
        reward_score=trace.reward,
        gate=trace.gate,
        out_dir=out_dir,
    )
    funnel_counters = stage_smokes["data"].pop("funnel_counters", {})
    stage_ms = {k: float(v.get("wall_ms", 0.0)) for k, v in stage_smokes.items()}
    acceptance["all_8_stages_passed"] = all(
        bool(item.get("ok")) for item in stage_smokes.values()
    )
    report = {
        "profile": str(profile.get("name", "")),
        "tier": "model" if with_model else "golden",
        "task_id": task_id,
        "top": top,
        "model_id": str(profile.get("model_id", "")) if with_model else "",
        "quantization": str(profile.get("quantization", "")) if with_model else "",
        "reward": trace.reward,
        "gate": trace.gate,
        "tool_calls": recorded_calls,
        "funnel_counters": funnel_counters,
        "stage_ms": stage_ms,
        "stage_smokes": stage_smokes,
        "acceptance": acceptance,
        "ok": all(acceptance.values()),
        "wall_s": round(time.perf_counter() - started, 3),
    }
    (out_dir / "smoke-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_smoke_dashboard(out_dir)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="data/smoke/smoke_profile.yaml")
    parser.add_argument(
        "--model",
        action="store_true",
        help="run the 7B rollout tier (also enabled by SMOKE_WITH_MODEL=1)",
    )
    parser.add_argument(
        "--live-sandbox",
        action="store_true",
        help="golden tier with the live sandbox (make sandbox-up) instead of recorded results",
    )
    parser.add_argument("--out", default=None, help="override the profile out_dir")
    args = parser.parse_args()
    profile = load_profile(args.profile)
    with_model = args.model or os.environ.get("SMOKE_WITH_MODEL", "0") == "1"
    out_dir = pathlib.Path(args.out or profile.get("out_dir", "artifacts/smoke"))
    report = run_smoke(profile, with_model, args.live_sandbox, out_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"dashboard: {dashboard_link(out_dir)}")
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
