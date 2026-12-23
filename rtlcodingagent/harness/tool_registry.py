"""Tool registry: every tool returns the same envelope, whatever backend implements it."""

from __future__ import annotations

import json

from rtlcodingagent.harness.tool_call_schema import ToolCall, ToolReturn
from rtlcodingagent.sandbox.client import Sandbox

_SB = Sandbox()


def _wrap(call: ToolCall, fn) -> ToolReturn:
    try:
        result = fn(**call.arguments)
        return ToolReturn(
            id=call.id,
            name=call.name,
            status="ok",
            content=json.dumps(result.__dict__),
            metrics=result.__dict__,
            semantic_mode=getattr(result, "semantic_mode", ""),
        )
    except Exception as exc:  # noqa: BLE001 - tool failures go back to the agent as error returns
        return ToolReturn(id=call.id, name=call.name, status="error", content=str(exc))


def execute(call: ToolCall) -> ToolReturn:
    fn = {"compile": _SB.compile, "sim": _SB.sim, "ppa": _SB.ppa}.get(call.name)
    if fn is None:
        return ToolReturn(id=call.id, name=call.name, status="error", content="unknown tool")
    return _wrap(call, fn)
