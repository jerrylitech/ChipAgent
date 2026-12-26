"""Stage 4: teacher annotation - five-element spec and black-box cocotb testbench."""

from __future__ import annotations

import json
import os
import pathlib
import sys

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.data.instruction_spec import (
    build_spec_prompt,
    has_required_sections,
    parse_instruction_response,
    strip_code_fence,
)
from rtlcodingagent.data.normalize import module_name
from rtlcodingagent.data.teacher_client import teacher_client, teacher_extra_body

IN = pathlib.Path("artifacts/deduped.jsonl")
OUT = pathlib.Path("artifacts/annotated.jsonl")

TB_PROMPT = (
    "Write a black-box cocotb testbench (Python, cocotb 2.x) for the top-level module "
    "`{top}` in this RTL. Drive clocks/resets, check outputs against the behavior, "
    "exercise every branch and toggle every output bit (use exhaustive or directed "
    "vectors for small inputs). Return only the Python file content, without markdown "
    "fences. RTL:\n{rtl}"
)


def _chat(client, model: str, prompt: str) -> str:
    msg = (
        client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=int(os.environ.get("TEACHER_MAX_TOKENS", "8192")),
            extra_body=teacher_extra_body(),
        )
        .choices[0]
        .message
    )
    return (msg.content or "").strip()


def _existing(path: pathlib.Path) -> tuple[list[str], set[str]]:
    """Valid lines already written; lets an interrupted run resume without re-annotating."""
    lines: list[str] = []
    ids: set[str] = set()
    if not path.exists():
        return lines, ids
    for line in path.open():
        try:
            ids.add(json.loads(line)["id"])
        except (json.JSONDecodeError, KeyError):
            continue
        lines.append(line if line.endswith("\n") else line + "\n")
    return lines, ids


def main() -> None:
    client = teacher_client()
    model = os.environ.get("TEACHER_MODEL", "Qwen/Qwen3-Coder-480B-A35B-Instruct")
    existing, done = _existing(OUT)
    kept, dropped = len(existing), 0
    with IN.open() as fi, OUT.open("w") as fo:
        fo.writelines(existing)
        for i, line in enumerate(fi, 1):
            rec = json.loads(line)
            if rec["id"] in done:
                continue
            top = rec.get("module") or module_name(rec["rtl"])
            try:
                spec_raw = _chat(client, model, build_spec_prompt(top, rec["rtl"]))
                tb = _chat(client, model, TB_PROMPT.format(top=top, rtl=rec["rtl"]))
            except Exception:  # noqa: BLE001 - any teacher API failure drops the sample
                dropped += 1
                continue
            spec = parse_instruction_response(spec_raw)
            tb = strip_code_fence(tb)
            if not spec or not has_required_sections(spec) or not tb:
                dropped += 1
                continue
            rec.update(spec=spec, tb=tb, tb_kind="cocotb")
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fo.flush()
            kept += 1
            print(f"annotate {i} kept={kept} dropped={dropped}", file=sys.stderr, flush=True)
    funnel_counters.record("annotate", kept, dropped)


if __name__ == "__main__":
    main()
