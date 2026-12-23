"""RFT line: teacher CoT+RTL sampling with sim-verified rejection filtering."""

from __future__ import annotations

import json
import os
import pathlib

from openai import OpenAI

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.sandbox.client import Sandbox

IN = pathlib.Path("artifacts/verified.jsonl")
OUT = pathlib.Path("artifacts/rft/train.jsonl")
G = int(os.environ.get("RFT_G", "4"))

PROMPT = (
    "Given the specification, reason step by step then emit the final Verilog module.\n"
    "Specification:\n{spec}"
)


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("TEACHER_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.environ.get("TEACHER_API_KEY", "local"),
    )
    model = os.environ.get("TEACHER_MODEL", "Qwen/Qwen3-Coder-480B-A35B-Instruct")
    sb = Sandbox()
    kept = dropped = 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with IN.open() as fi, OUT.open("w") as fo:
        for line in fi:
            rec = json.loads(line)
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": PROMPT.format(spec=rec["spec"])}],
                n=G,
            )
            for choice in resp.choices:
                text = choice.message.content or ""
                rtl = text.split("```")[-2] if "```" in text else text
                sim = sb.sim({"dut.v": rtl, "test_dut.py": rec["tb"]}, top="dut")
                if not sim.passed:
                    dropped += 1
                    continue
                fo.write(
                    json.dumps(
                        {
                            "messages": [
                                {"role": "user", "content": rec["spec"]},
                                {"role": "assistant", "content": text},
                            ],
                            "is_filtered": True,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                kept += 1
    funnel_counters.record("rft", kept, dropped)


if __name__ == "__main__":
    main()
