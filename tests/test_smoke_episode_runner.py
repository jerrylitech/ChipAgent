"""CPU tests for the deterministic smoke episode (golden patch, recorded tools)."""

from __future__ import annotations

import json
import pathlib

from rtlcodingagent.harness.smoke_episode_runner import (
    RecordedSandbox,
    load_profile,
    load_smoke_task,
    run_smoke,
)

PROFILE_PATH = pathlib.Path("data/smoke/smoke_profile.yaml")


def _profile(out_dir: pathlib.Path) -> dict:
    profile = load_profile(PROFILE_PATH)
    profile["out_dir"] = str(out_dir)
    return profile


def test_load_smoke_task_resolves_ground_truth_file():
    profile = load_profile(PROFILE_PATH)
    task = load_smoke_task(profile["task"])
    assert task["extra_info"]["id"] == "smoke-counter8"
    assert task["extra_info"]["top"] == "counter8"
    assert "ground_truth_file" not in task["reward_model"]
    assert "@cocotb.test()" in task["reward_model"]["ground_truth"]


def test_golden_smoke_episode_passes_acceptance(tmp_path):
    profile = _profile(tmp_path)
    report = run_smoke(profile, with_model=False, live_sandbox=False, out_dir=tmp_path)
    assert report["ok"] is True
    assert report["tier"] == "golden"
    assert report["gate"] == "ppa"
    assert report["reward"] == 1.0
    assert all(report["acceptance"].values())

    trace = json.loads((tmp_path / "episode-trace.json").read_text(encoding="utf-8"))
    assert trace["task_id"] == "smoke-counter8"
    assert "module counter8" in trace["final_rtl"]

    tools = [call["tool"] for call in report["tool_calls"]]
    assert tools == ["compile", "sim", "sim", "ppa"]
    assert all(call["top"] == "counter8" for call in report["tool_calls"])


def test_recorded_sandbox_replays_fixture_values():
    recorded = RecordedSandbox(
        results={
            "compile": {"ok": True},
            "sim": {"icarus": {"passed": True, "tests": 3}, "verilator": {"passed": True}},
            "ppa": {"area": 420.0, "wns_ns": 0.85, "power_mw": 1.2},
        }
    )
    assert recorded.compile({"dut.v": "x"}, top="counter8").ok is True
    assert recorded.sim({"dut.v": "x"}, top="counter8", simulator="verilator").passed is True
    assert recorded.ppa({"dut.v": "x"}, top="counter8").area == 420.0
    assert [call["tool"] for call in recorded.calls] == ["compile", "sim", "ppa"]
