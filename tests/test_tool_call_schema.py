import json

from rtlcodingagent.data.build_sft_views import _trajectory_messages
from rtlcodingagent.harness.tool_call_schema import EpisodeTrace, ToolCall, ToolReturn


def test_tool_call_roundtrip():
    call = ToolCall(id="1", name="sim", arguments={"sources": {"dut.v": "x"}})
    assert ToolCall.model_validate_json(call.model_dump_json()) == call


def test_tool_return_envelope():
    ret = ToolReturn(
        id="1",
        name="sim",
        status="ok",
        content=json.dumps({"passed": True}),
        metrics={"passed": True},
        semantic_mode="4-state",
    )
    d = json.loads(ret.model_dump_json())
    assert d["status"] == "ok" and d["semantic_mode"] == "4-state"


def test_trajectory_messages_keep_reasoning_and_tool_batches():
    trace = EpisodeTrace(task_id="t-1", final_rtl="module m; endmodule", final_reasoning="final think")
    for name in ("compile", "sim"):
        trace.turns.append(
            {
                "call": {"id": f"c-{name}", "name": name, "arguments": {"sources": {}}},
                "return": {"id": f"c-{name}", "name": name, "status": "ok", "content": "ok"},
                "reasoning": "plan",
                "batch": 0,
            }
        )
    messages = _trajectory_messages(trace, {"spec": "make a mux"})
    assert [m["role"] for m in messages] == ["user", "assistant", "tool", "tool", "assistant"]
    assert messages[1]["content"] == "plan"
    assert [c["function"]["name"] for c in messages[1]["tool_calls"]] == ["compile", "sim"]
    assert messages[-1]["content"] == "final think\n\nmodule m; endmodule"
