"""Multi-harness rollout registry: each RL row picks its harness by agent_name.

Training is deliberately not tied to one harness. Every RL task row carries an
`agent_name` (the MiMo-V2.6-RL-oss row contract) and `run_episode` dispatches the
episode to that harness's adapter, so one training run mixes harness styles the
way XiaomiMiMo/mimoagent composes white-box loops and black-box coding CLIs over
one task/environment contract. Every adapter returns the same EpisodeTrace, so
the reward and the trainer see one trajectory shape no matter which harness
produced it (docs/training-objectives.md).
"""

from __future__ import annotations

import json
import os
import pathlib
import shlex
import subprocess
from dataclasses import dataclass

from openai import OpenAI

from rtlcodingagent.harness.agent_loop import run_episode as run_rtlcodingagent_episode
from rtlcodingagent.harness.tool_call_schema import EpisodeTrace
from rtlcodingagent.train.reward import compute_reward


class HarnessNotConfigured(RuntimeError):
    """The chosen harness has no runnable command in this environment."""


@dataclass(frozen=True)
class HarnessSpec:
    name: str
    kind: str  # "white_box": loop in-process; "black_box": upstream CLI in the task sandbox
    source: str
    notes: str


REGISTRY: dict[str, HarnessSpec] = {
    "rtlcodingagent": HarnessSpec(
        name="rtlcodingagent",
        kind="white_box",
        source="rtlcodingagent/harness/agent_loop.py",
        notes="native tool-call loop over the sandbox tool catalogue",
    ),
    "mimoagent": HarnessSpec(
        name="mimoagent",
        kind="white_box",
        source="github.com/XiaomiMiMo/mimoagent",
        notes=(
            "MiMo team rollout framework; its default agent loop runs against "
            "the same task / environment contract and writes a training trajectory"
        ),
    ),
    "pi": HarnessSpec(
        name="pi",
        kind="black_box",
        source="github.com/earendil-works/pi",
        notes="upstream CLI installed inside the task sandbox; we supply the task and grade the repository",
    ),
    "mini-swe-agent": HarnessSpec(
        name="mini-swe-agent",
        kind="black_box",
        source="github.com/SWE-agent/mini-swe-agent",
        notes="upstream CLI in the sandbox; mimoagent's upstream, kept as a harness contrast",
    ),
}

# Default training mix: white-box and black-box harnesses, never a single one.
HARNESS_MIX: tuple[str, ...] = tuple(REGISTRY)

# Adapter contract for black-box harnesses: the command writes this file under
# --out with the episode's final RTL; native output mapping is per-harness work.
RESULT_CONTRACT = "result.json"


def assign_harnesses(count: int, mix: tuple[str, ...] = HARNESS_MIX) -> list[str]:
    """Deterministic round-robin harness labels for a task pool."""
    if not mix:
        raise ValueError("harness mix must not be empty")
    unknown = [name for name in mix if name not in REGISTRY]
    if unknown:
        raise ValueError(f"harnesses not in registry: {unknown}")
    return [mix[i % len(mix)] for i in range(count)]


def resolve_command(
    name: str,
    task_id: str,
    dataset_path: str = "task.jsonl",
    out_dir: str = "out",
    config: str = "",
) -> list[str]:
    """Runnable command for one harness; env override wins over built-ins.

    RTLCODINGAGENT_HARNESS_CMD_<NAME> (e.g. RTLCODINGAGENT_HARNESS_CMD_PI) pins any
    harness's CLI at kickoff. mimoagent's built-in command follows its public
    CLI (`uv run mimoagent -c ... --dataset ... --slice 0:1 -o ...`).
    """
    if name not in REGISTRY:
        raise HarnessNotConfigured(f"unknown harness: {name}")
    override = os.environ.get(f"RTLCODINGAGENT_HARNESS_CMD_{name.upper().replace('-', '_')}", "")
    if override:
        return shlex.split(override)
    if name == "mimoagent":
        cfg = config or "example_configs/swe_docker.yaml"
        return [
            "uv",
            "run",
            "mimoagent",
            "-c",
            cfg,
            "--dataset",
            dataset_path,
            "--slice",
            "0:1",
            "-o",
            out_dir,
        ]
    raise HarnessNotConfigured(
        f"harness {name!r} has no built-in command; "
        f"set RTLCODINGAGENT_HARNESS_CMD_{name.upper().replace('-', '_')} "
        f"(pinned at kickoff, task {task_id})"
    )


def collect_result(out_dir: str) -> str:
    """Read final_rtl from the adapter result contract file."""
    result_file = pathlib.Path(out_dir) / RESULT_CONTRACT
    if not result_file.exists():
        raise HarnessNotConfigured(
            f"harness output {result_file} missing: adapters must map their "
            f"native trajectory to {RESULT_CONTRACT} with key 'final_rtl'"
        )
    return str(json.loads(result_file.read_text()).get("final_rtl", ""))


def run_black_box_episode(
    name: str,
    client: OpenAI,
    model: str,
    task: dict,
    max_turns: int = 6,
    out_dir: str = "",
) -> EpisodeTrace:
    """One episode through an upstream CLI in the task sandbox.

    The harness supplies the task and grades the repository (mimoagent's
    black-box design): the CLI produces `result.json` per the adapter contract,
    then the same reward grades the RTL as any white-box episode.
    """
    del client, max_turns  # the upstream CLI owns its own loop
    out = out_dir or f"artifacts/harness/{task['extra_info']['instance_id']}-{name}"
    command = resolve_command(name, task["extra_info"]["instance_id"], out_dir=out)
    env = dict(os.environ)
    env.setdefault("HARNESS_MODEL", model)
    subprocess.run(command, check=True, env=env)
    final_rtl = collect_result(out)
    trace = EpisodeTrace(
        task_id=task["extra_info"]["instance_id"],
        final_rtl=final_rtl,
    )
    trace.reward, trace.gate = compute_reward(final_rtl, task)
    return trace


def run_episode(client: OpenAI, model: str, task: dict, max_turns: int = 6) -> EpisodeTrace:
    """Trainer entry point: route the row to its harness by agent_name."""
    name = task.get("agent_name") or "rtlcodingagent"
    spec = REGISTRY.get(name)
    if spec is None:
        raise HarnessNotConfigured(f"row asks for unknown harness: {name!r}")
    if name == "rtlcodingagent":
        return run_rtlcodingagent_episode(client, model, task, max_turns)
    return run_black_box_episode(name, client, model, task, max_turns)
