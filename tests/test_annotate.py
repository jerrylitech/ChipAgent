from rtlcodingagent.data.annotate import strip_code_fence


def test_strip_code_fence_unwraps_and_rejects_truncation() -> None:
    assert strip_code_fence("```python\nimport cocotb\n```") == "import cocotb"
    assert strip_code_fence("Here:\n```python\nx = 1\n```\n") == "x = 1"
    assert strip_code_fence("```python\nimport cocotb\n") == ""
    assert strip_code_fence("plain text\n") == "plain text"
