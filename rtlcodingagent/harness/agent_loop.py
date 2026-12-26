"""Multi-turn agent loop: model proposes tool calls, harness executes, observations feed back.

Interface is compatible with verl's agent-loop rollout: run_episode returns an EpisodeTrace
whose final_rtl and reward are consumed by the trainer.
"""

from __future__ import annotations

import json
import re
import uuid
from typing import Any, cast

from openai import OpenAI

from rtlcodingagent.harness.tool_call_schema import TOOL_SCHEMAS, EpisodeTrace, ToolCall
from rtlcodingagent.harness.tool_registry import execute
from rtlcodingagent.train.reward import compute_reward

SYSTEM = (
    "You are an RTL design agent. Emit Verilog for the specification. You may call compile, "
    "sim and ppa to check your candidate; iterate until tests pass, then answer with the "
    "final Verilog module only."
)


_RTL_FENCE = re.compile(r"```(?:[A-Za-z0-9_+-]+)?\s*\n(.*?)```", re.DOTALL)


def extract_rtl(text: str) -> str:
    match = _RTL_FENCE.search(text)
    return (match.group(1) if match else text).strip() + "\n"


def run_episode(
    client: OpenAI, model: str, task: dict, max_turns: int = 6, extra_body: dict | None = None
) -> EpisodeTrace:
    trace = EpisodeTrace(task_id=task["extra_info"]["id"])
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": task["prompt"][0]["content"]},
    ]
    for _ in range(max_turns):
        resp = client.chat.completions.create(
            model=model,
            messages=cast(Any, messages),
            tools=cast(Any, TOOL_SCHEMAS),
            extra_body=extra_body or {},
        )
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))
        reasoning = getattr(msg, "reasoning_content", None) or ""
        if not msg.tool_calls:
            trace.final_rtl = extract_rtl(msg.content or "")
            trace.final_reasoning = reasoning
            break
        batch = len(trace.turns)
        for tc in msg.tool_calls:
            if tc.type != "function":
                continue
            call = ToolCall(
                id=tc.id or uuid.uuid4().hex,
                name=cast(Any, tc.function.name),
                arguments=json.loads(tc.function.arguments or "{}"),
            )
            ret = execute(call)
            trace.turns.append(
                {
                    "call": call.model_dump(),
                    "return": ret.model_dump(),
                    "reasoning": reasoning,
                    "batch": batch,
                }
            )
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": ret.content})
    trace.reward, trace.gate = compute_reward(trace.final_rtl, task)
    return trace
