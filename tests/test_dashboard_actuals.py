from __future__ import annotations

import pytest

from rtlcodingagent.harness.dashboard_actuals import (
    build_actual_dashboard_telemetry,
    build_actual_data_snapshot,
    build_actual_training_snapshot,
)


def test_actual_data_snapshot_reads_local_pipeline_artifacts():
    snapshot = build_actual_data_snapshot()
    if not snapshot["available"]:
        pytest.skip("local data artifacts not generated")
    values = {item["label_en"]: item["value"] for item in snapshot["kpis"]}
    assert values["Local verified corpus"] == "16"
    assert values["Local splits"] == "13 / 2 / 1"
    assert values["SFT train set"] == "35"
    assert values["Rejection sampling"] == "22 / 26"
    assert values["RL task pool"] == "16"
    stages = [row["stage_en"] for row in snapshot["stages"]["rows"]]
    assert stages[0] == "ingest"
    assert stages[-1] == "split"
    previous = None
    for row in snapshot["stages"]["rows"]:
        upstream = int(row["input"].replace(",", ""))
        downstream = int(row["output"].replace(",", ""))
        assert downstream <= upstream
        if previous is not None:
            assert upstream == previous
        previous = downstream
    assert len(snapshot["samples"]["rows"]) == 16
    assert {row["scope"] for row in snapshot["samples"]["rows"]} == {
        "single-module",
        "multi-module",
    }


def test_actual_training_snapshot_reads_opsd_report():
    snapshot = build_actual_training_snapshot()
    if not snapshot["available"]:
        pytest.skip("local OPSD report not generated")
    values = {item["label_en"]: item["value"] for item in snapshot["kpis"]}
    assert values["Local OPSD"] == "passed"
    assert snapshot["steps"]["rows"]
    assert snapshot["steps"]["rows"][0]["task"] == "sc-10"
    assert snapshot["steps"]["rows"][0]["tokens"] == "24"
    assert snapshot["sft"]["rows"]
    assert snapshot["rl"]["rows"]
    providers = {row["provider"] for row in snapshot["opd_cloud"]["rows"]}
    assert providers == {"PyTRIO", "Alibaba Cloud Bailian"}


def test_actual_dashboard_telemetry_covers_all_lifecycle_stages():
    telemetry = build_actual_dashboard_telemetry()
    if not telemetry["data"]["available"]:
        pytest.skip("local data artifacts not generated")
    assert telemetry["meta"]["kind"] == "actual_local_run"
    for stage in (
        "data",
        "annotation",
        "model",
        "training",
        "inference",
        "harness",
        "eval",
        "safety",
        "ops",
    ):
        assert telemetry[stage]["available"] is True, stage
        assert telemetry[stage]["kpis"], stage
