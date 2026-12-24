"""CPU tests for cocotb simulator log summary parsing."""

from __future__ import annotations

from rtlcodingagent.sandbox.sim_result_parser import sim_outcome


def test_parses_cocotb_summary_passes_without_failures():
    log = "** TEST **\n** TESTS=3 PASS=3 FAIL=0 SKIP=0 **\n"
    assert sim_outcome(0, log) == (True, 3, 0)


def test_parses_cocotb_summary_failures_even_with_zero_fail_token():
    log = "** test_x FAIL **\n** TESTS=3 PASS=2 FAIL=1 SKIP=0 **\n"
    assert sim_outcome(2, log) == (False, 3, 1)


def test_falls_back_when_summary_missing():
    assert sim_outcome(0, "PASS\n") == (True, 1, 0)
    assert sim_outcome(0, "FAIL\n") == (False, 0, 1)
