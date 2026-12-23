"""SFT distillation views: plain IFT, CoT-IFT and tool-integrated (TIR-IFT) traces.

The base model has no native thinking mode, so reasoning and tool-use behavior are
distilled from teachers and kept only when sim-verified.
"""

from __future__ import annotations

import json
import os
import pathlib

from openai import OpenAI

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.harness.agent_loop import run_episode
from rtlcodingagent.sandbox.client import Sandbox

IN = pathlib.Path("artifacts/verified.jsonl")
OUT = pathlib.Path("artifacts/sft")
COT_PROMPT = (
    "Reason step by step about the design, then emit the final Verilog module.\n"
    "Specification:\n{spec}"
)


def _client() -> OpenAI:
    return OpenAI(
        base_url=os.environ.get("TEACHER_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.environ.get("TEACHER_API_KEY", "local"),
    )


def _verified(sb: Sandbox, rtl: str, tb: str) -> bool:
    sources = {"dut.v": rtl, "test_dut.py": tb}
    a = sb.sim(sources, simulator="icarus")
    b = sb.sim(sources, simulator="verilator")
    return a.passed and b.passed


def build_cot(client: OpenAI, recs: list[dict], sb: Sandbox) -> list[dict]:
    model = os.environ.get("COT_TEACHER_MODEL", "deepseek-ai/DeepSeek-R1-0528")
    rows = []
    for rec in recs:
        msg = (
            client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": COT_PROMPT.format(spec=rec["spec"])}],
                extra_body={"enable_thinking": True} if "Qwen3" in model else {},
            )
            .choices[0]
            .message
        )
        reasoning = getattr(msg, "reasoning_content", None) or ""
        rtl = (
            (msg.content or "").split("```")[-2]
            if "```" in (msg.content or "")
            else (msg.content or "")
        )
        if not reasoning or not _verified(sb, rtl, rec["tb"]):
            continue
        rows.append(
            {
                "messages": [
                    {"role": "user", "content": rec["spec"]},
                    {"role": "assistant", "content": f"\n{reasoning}\n\n{rtl}"},
                ]
            }
        )
    return rows


def build_tir(client: OpenAI, recs: list[dict]) -> list[dict]:
    model = os.environ.get("TEACHER_MODEL", "Qwen/Qwen3-Coder-480B-A35B-Instruct")
    rows = []
    for rec in recs:
        task = {
            "prompt": [{"role": "user", "content": rec["spec"]}],
            "reward_model": {"ground_truth": rec["tb"]},
            "extra_info": {"id": rec["id"], "ppa": {}},
        }
        trace = run_episode(client, model, task)
        if trace.gate not in {"sim_pass", "ppa"} or not trace.final_rtl or not trace.turns:
            continue
        rows.append({"messages": _episode_messages(trace, rec)})
    return rows


def _episode_messages(trace, rec: dict) -> list[dict]:
    messages = [{"role": "user", "content": rec["spec"]}]
    for turn in trace.turns:
        call, ret = turn["call"], turn["return"]
        messages.append(
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": call["id"],
                        "type": "function",
                        "function": {
                            "name": call["name"],
                            "arguments": json.dumps(call["arguments"]),
                        },
                    }
                ],
            }
        )
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": ret["content"]})
    messages.append({"role": "assistant", "content": trace.final_rtl})
    return messages


def main() -> None:
    recs = [json.loads(line) for line in IN.open()]
    client, sb = _client(), Sandbox()
    views = {"cot": build_cot(client, recs, sb), "tir": build_tir(client, recs)}
    for name, rows in views.items():
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        with (d / "rtlcodingagent.train.jsonl").open("w") as fo:
            for row in rows:
                fo.write(json.dumps(row, ensure_ascii=False) + "\n")
        funnel_counters.record(f"sft:{name}", len(rows), len(recs) - len(rows))
    mix = OUT / "mixture"
    mix.mkdir(parents=True, exist_ok=True)
    with (mix / "rtlcodingagent.train.jsonl").open("w") as fo:
        for path in [
            OUT / "rtlcodingagent.train.jsonl",
            OUT / "cot/train.jsonl",
            OUT / "tir/train.jsonl",
        ]:
            if path.exists():
                fo.write(path.read_text())
    funnel_counters.record(
        "sft:mixture", sum(1 for _ in (mix / "rtlcodingagent.train.jsonl").open())
    )


if __name__ == "__main__":
    main()
