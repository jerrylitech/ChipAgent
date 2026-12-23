import json

from rtlcodingagent.harness.tool_call_schema import ToolCall, ToolReturn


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
