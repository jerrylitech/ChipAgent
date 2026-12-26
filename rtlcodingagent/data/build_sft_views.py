"""SFT trajectory view: rejection-sampled reasoning + tool-call trajectories.

One teacher trajectory = thinking (reasoning_content), tool calls and tool returns, then the
final RTL. Each train task is sampled G times (SFT_SAMPLE_G, default 2). A sample is kept only
when its final RTL passes the task testbench on both Icarus and Verilator; that filter is the
rejection sampling. The per-task pass count also sets empirical difficulty: G of G easy,
partial medium, 0 hard. Plain SFT train files cover the no-reasoning baseline.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys

from openai import OpenAI

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.data.normalize import module_name
from rtlcodingagent.data.task_difficulty import classify_sample_difficulty
from rtlcodingagent.data.task_split import SEED, assign_split
from rtlcodingagent.data.teacher_client import teacher_client, teacher_extra_body
from rtlcodingagent.harness.agent_loop import run_episode
from rtlcodingagent.sandbox.client import Sandbox

IN = pathlib.Path("artifacts/verified.jsonl")
OUT = pathlib.Path("artifacts/sft/trajectories/train.jsonl")
STATS = pathlib.Path("artifacts/sft/trajectory_stats.json")
G = int(os.environ.get("SFT_SAMPLE_G", "2"))


def _teacher_model() -> str:
    return (
        os.environ.get("COT_TEACHER_MODEL")
        or os.environ.get("TEACHER_MODEL")
        or "Qwen/Qwen3-Coder-480B-A35B-Instruct"
    )


def _thinking_enabled(model: str) -> dict:
    if "deepseek" in model.lower():
        return {"thinking": {"type": "enabled"}}
    if "Qwen3" in model:
        return {"enable_thinking": True}
    return {}


def _verified(sb: Sandbox, rtl: str, tb: str) -> bool:
    sources = {"dut.v": rtl, "test_dut.py": tb}
    top = module_name(rtl)
    a = sb.sim(sources, top=top, simulator="icarus")
    b = sb.sim(sources, top=top, simulator="verilator")
    return a.passed and b.passed


def _trajectory_messages(trace, rec: dict) -> list[dict]:
    messages = [{"role": "user", "content": rec["spec"]}]
    turns = trace.turns
    i = 0
    while i < len(turns):
        batch = turns[i].get("batch")
        group = [turns[i]]
        i += 1
        while i < len(turns) and turns[i].get("batch") == batch:
            group.append(turns[i])
            i += 1
        messages.append(
            {
                "role": "assistant",
                "content": group[0].get("reasoning", ""),
                "tool_calls": [
                    {
                        "id": turn["call"]["id"],
                        "type": "function",
                        "function": {
                            "name": turn["call"]["name"],
                            "arguments": json.dumps(turn["call"]["arguments"]),
                        },
                    }
                    for turn in group
                ],
            }
        )
        for turn in group:
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": turn["call"]["id"],
                    "content": turn["return"]["content"],
                }
            )
    content = trace.final_rtl
    if trace.final_reasoning:
        content = f"{trace.final_reasoning}\n\n{trace.final_rtl}"
    messages.append({"role": "assistant", "content": content})
    return messages


def build_task(
    client: OpenAI, model: str, rec: dict, sb: Sandbox, extra_body: dict
) -> tuple[list[dict], dict]:
    task = {
        "prompt": [{"role": "user", "content": rec["spec"]}],
        "reward_model": {"ground_truth": rec["tb"]},
        "extra_info": {
            "id": rec["id"],
            "top": rec.get("module") or module_name(rec["rtl"]),
            "ppa": {},
        },
    }
    rows: list[dict] = []
    for g in range(G):
        trace = run_episode(client, model, task, extra_body=extra_body)
        if not trace.final_rtl or not _verified(sb, trace.final_rtl, rec["tb"]):
            continue
        rows.append(
            {
                "messages": _trajectory_messages(trace, rec),
                "is_filtered": True,
                "task_id": rec["id"],
                "sample": g,
            }
        )
    passes = len(rows)
    stats = {
        "samples": G,
        "passes": passes,
        "pass_rate": passes / G if G else 0.0,
        "difficulty": classify_sample_difficulty(passes, G),
        "tool_turns": sum(1 for row in rows if any(m.get("tool_calls") for m in row["messages"])),
    }
    return rows, stats


def main() -> None:
    recs = [
        rec
        for rec in (json.loads(line) for line in IN.open())
        if assign_split(rec, SEED) == "train"
    ]
    model = _teacher_model()
    client, sb = teacher_client(), Sandbox()
    extra_body = {**teacher_extra_body(), **_thinking_enabled(model)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    stats: dict[str, dict] = json.loads(STATS.read_text()) if STATS.exists() else {}
    kept = dropped = 0
    with OUT.open("a") as fo:
        for i, rec in enumerate(recs, 1):
            if rec["id"] in stats:
                continue
            rows, task_stats = build_task(client, model, rec, sb, extra_body)
            for row in rows:
                fo.write(json.dumps(row, ensure_ascii=False) + "\n")
            fo.flush()
            stats[rec["id"]] = task_stats
            STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2))
            kept += len(rows)
            dropped += task_stats["samples"] - len(rows)
            print(
                f"sft:trajectories {i}/{len(recs)} {rec['id']} pass={task_stats['passes']}/{G} "
                f"difficulty={task_stats['difficulty']}",
                file=sys.stderr,
                flush=True,
            )
    funnel_counters.record("sft:trajectories", kept, dropped)


if __name__ == "__main__":
    main()
