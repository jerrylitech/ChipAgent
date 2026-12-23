"""Stage 4: teacher annotation - reverse spec and forward black-box cocotb testbench."""

from __future__ import annotations

import json
import os
import pathlib

from openai import OpenAI

from rtlcodingagent.data import funnel_counters

IN = pathlib.Path("artifacts/deduped.jsonl")
OUT = pathlib.Path("artifacts/annotated.jsonl")

SPEC_PROMPT = (
    "Reverse-engineer a concise design specification from this RTL. "
    "List every port with name, direction and width, then describe behavior. RTL:\n{rtl}"
)
TB_PROMPT = (
    "Write a black-box cocotb testbench (Python, cocotb 2.x) for this RTL. "
    "Drive clocks/resets, check outputs against the specification, cover corner cases. "
    "Return only the Python file content. RTL:\n{rtl}"
)


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("TEACHER_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.environ.get("TEACHER_API_KEY", "local"),
    )
    model = os.environ.get("TEACHER_MODEL", "Qwen/Qwen3-Coder-480B-A35B-Instruct")
    kept = dropped = 0
    with IN.open() as fi, OUT.open("w") as fo:
        for line in fi:
            rec = json.loads(line)
            try:
                spec = (
                    client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": SPEC_PROMPT.format(rtl=rec["rtl"])}],
                    )
                    .choices[0]
                    .message.content
                )
                tb = (
                    client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": TB_PROMPT.format(rtl=rec["rtl"])}],
                    )
                    .choices[0]
                    .message.content
                )
            except Exception:  # noqa: BLE001 - any teacher API failure drops the sample
                dropped += 1
                continue
            rec.update(spec=spec, tb=tb, tb_kind="cocotb")
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            kept += 1
    funnel_counters.record("annotate", kept, dropped)


if __name__ == "__main__":
    main()
