"""Parse cocotb summary lines from simulator logs into pass / test / failure counts."""

from __future__ import annotations

import re

_SUMMARY = re.compile(r"TESTS=(\d+)\s+PASS=(\d+)\s+FAIL=(\d+)")


def sim_outcome(rc: int, log: str) -> tuple[bool, int, int]:
    match = _SUMMARY.search(log)
    if match:
        tests, failures = int(match.group(1)), int(match.group(3))
        return rc == 0 and failures == 0, tests, failures
    return rc == 0 and "FAIL" not in log, log.count("PASS"), log.count("FAIL")
