"""Stage 6: dual-simulator self-equivalence verification of each testbench."""

from __future__ import annotations

import json
import pathlib

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.sandbox.client import Sandbox

IN = pathlib.Path("artifacts/aligned.jsonl")
OUT = pathlib.Path("artifacts/verified.jsonl")


def main() -> None:
    sb = Sandbox()
    kept = dropped = disagree = 0
    with IN.open() as fi, OUT.open("w") as fo:
        for line in fi:
            rec = json.loads(line)
            sources = {"dut.v": rec["rtl"], "test_dut.py": rec["tb"]}
            a = sb.sim(sources, top="dut", simulator="icarus")
            b = sb.sim(sources, top="dut", simulator="verilator")
            if a.passed and b.passed:
                fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
                kept += 1
            else:
                dropped += 1
                disagree += a.passed != b.passed
    funnel_counters.record("verify", kept, dropped, note=f"disagree={disagree}")


if __name__ == "__main__":
    main()
