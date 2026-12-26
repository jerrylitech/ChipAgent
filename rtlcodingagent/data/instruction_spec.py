"""Five-element instruction specification for RTL teacher annotation."""

from __future__ import annotations

import json
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "data" / "instruction-spec.md"
SPEC_REL_PATH = "data/instruction-spec.md"
FENCE_RE = re.compile(r"```[A-Za-z0-9_+-]*[ \t]*\r?\n(.*?)\r?\n```", re.DOTALL)
REQUIRED_SECTIONS = (
    "功能定义",
    "接口契约",
    "关键行为",
    "关键约束",
    "设计意图",
)


def spec_path() -> pathlib.Path:
    override = os.environ.get("INSTRUCTION_SPEC_PATH", "").strip()
    return pathlib.Path(override).expanduser() if override else SPEC_PATH


def load_instruction_spec(path: pathlib.Path | None = None) -> str:
    return (path or spec_path()).read_text(encoding="utf-8").strip()


def strip_code_fence(text: str) -> str:
    """Unwrap fenced teacher output; an unclosed fence is a truncated completion."""
    if "```" not in text:
        return text.strip()
    match = FENCE_RE.search(text)
    return match.group(1).strip() if match else ""


def build_spec_prompt(
    top: str,
    rtl: str,
    spec_text: str | None = None,
) -> str:
    spec = (spec_text if spec_text is not None else load_instruction_spec()).strip()
    return f"{spec}\n\n待分析模块名：{top}\n\nRTL 代码：\n{rtl.strip()}\n"


def parse_instruction_response(text: str) -> str:
    cleaned = strip_code_fence(text).strip()
    if not cleaned:
        return ""
    decoder = json.JSONDecoder()
    payload: object = None
    for index, char in enumerate(cleaned):
        if char != "{":
            continue
        try:
            candidate, _ = decoder.raw_decode(cleaned[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict):
            payload = candidate
            break
    if not isinstance(payload, dict):
        return ""
    instruction = payload.get("instruction")
    if not isinstance(instruction, str):
        return ""
    return instruction.strip()


def has_required_sections(instruction: str) -> bool:
    return all(
        re.search(rf"^##\s+{re.escape(section)}\s*$", instruction, re.MULTILINE)
        for section in REQUIRED_SECTIONS
    )
