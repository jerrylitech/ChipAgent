"""Stage 6: testbench reliability gate before a record enters the verified pool.

Three checks per record: the teacher testbench passes on the source RTL in both Icarus and
Verilator (dual-sim), Verilator line coverage of the source RTL meets TB_COVERAGE_MIN, and
the testbench kills enough mutants of the source RTL (category-1 operator mutants) to meet
TB_MUTATION_MIN. Without the last two, a testbench that asserts nothing would pass.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.data.normalize import module_name
from rtlcodingagent.data.tb_reliability import mutation_report, score_coverage
from rtlcodingagent.sandbox.client import Sandbox

IN = pathlib.Path("artifacts/aligned.jsonl")
OUT = pathlib.Path("artifacts/verified.jsonl")
COVERAGE_MIN = float(os.environ.get("TB_COVERAGE_MIN", "0.5"))
MUTATION_MIN = float(os.environ.get("TB_MUTATION_MIN", "0.5"))
MUTANTS = int(os.environ.get("TB_MUTANTS", "4"))


def main() -> None:
    sb = Sandbox()
    kept = dropped = disagree = weak_tb = 0
    with IN.open() as fi, OUT.open("w") as fo:
        for line in fi:
            rec = json.loads(line)
            sources = {"dut.v": rec["rtl"], "test_dut.py": rec["tb"]}
            top = rec.get("module") or module_name(rec["rtl"])
            a = sb.sim(sources, top=top, simulator="icarus")
            b = sb.sim(sources, top=top, simulator="verilator", coverage=True)
            if not (a.passed and b.passed):
                dropped += 1
                disagree += a.passed != b.passed
                continue
            coverage = score_coverage(b.coverage)
            report = mutation_report(sb, rec["rtl"], rec["tb"], top, MUTANTS)
            mutation = report["score"] if report else None
            if coverage is None or coverage < COVERAGE_MIN:
                dropped += 1
                weak_tb += 1
                continue
            if mutation is not None and mutation < MUTATION_MIN:
                dropped += 1
                weak_tb += 1
                continue
            rec["tb_quality"] = {
                "coverage": b.coverage,
                "coverage_score": coverage,
                "mutation": report,
            }
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            kept += 1
            print(
                f"verify {rec['id']} kept={kept} coverage={coverage:.2f} mutation={mutation}",
                file=sys.stderr,
                flush=True,
            )
    funnel_counters.record("verify", kept, dropped, note=f"disagree={disagree} weak_tb={weak_tb}")


if __name__ == "__main__":
    main()
