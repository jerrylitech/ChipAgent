import json

from rtlcodingagent.data.annotate import strip_code_fence
from rtlcodingagent.data.instruction_spec import (
    build_spec_prompt,
    has_required_sections,
    load_instruction_spec,
    parse_instruction_response,
)


def test_strip_code_fence_unwraps_and_rejects_truncation() -> None:
    assert strip_code_fence("```python\nimport cocotb\n```") == "import cocotb"
    assert strip_code_fence("Here:\n```python\nx = 1\n```\n") == "x = 1"
    assert strip_code_fence("```python\nimport cocotb\n") == ""
    assert strip_code_fence("plain text\n") == "plain text"


def test_instruction_spec_is_canonical_five_element_prompt() -> None:
    spec = load_instruction_spec()
    for heading in (
        "## 五要素 Instruction 规范",
        "### 1. 功能定义",
        "### 2. 接口契约",
        "### 3. 关键行为",
        "### 4. 关键约束",
        "### 5. 设计意图",
        "### 明确不包含",
        "### 输出格式",
    ):
        assert heading in spec
    prompt = build_spec_prompt("counter8", "module counter8; endmodule")
    assert spec in prompt
    assert "待分析模块名：counter8" in prompt
    assert "module counter8; endmodule" in prompt


def test_parse_instruction_response_accepts_json_and_fenced_json() -> None:
    instruction = (
        "## 功能定义\n生成一个计数器。\n"
        "## 接口契约\n端口表。\n"
        "## 关键行为\n每个时钟周期累加。\n"
        "## 关键约束\n单时钟单复位，无需跨域处理。\n"
        "## 设计意图\n用于测试计数逻辑。"
    )
    raw = json.dumps({"module_name": "counter8", "instruction": instruction}, ensure_ascii=False)
    assert parse_instruction_response(raw) == instruction
    assert parse_instruction_response(f"```json\n{raw}\n```") == instruction
    assert parse_instruction_response("not json") == ""
    assert parse_instruction_response('{"module_name": "counter8"}') == ""
    assert has_required_sections(instruction)
    assert not has_required_sections("仅一节。")
