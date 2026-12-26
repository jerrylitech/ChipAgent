"""Tests for the 100-sample open-source RTL smoke profile."""

from __future__ import annotations

import json
import pathlib

from rtlcodingagent.data import normalize as data_normalize
from rtlcodingagent.harness.smoke_episode_runner import load_profile, run_smoke

PROFILE_PATH = pathlib.Path("data/smoke/open100_profile.yaml")
FIXTURE_DIR = pathlib.Path("data/smoke/open100")


def _records() -> list[dict]:
    return [
        json.loads(line)
        for line in (FIXTURE_DIR / "raw.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_open100_fixture_carries_real_source_provenance():
    profile = load_profile(PROFILE_PATH)
    assert profile["name"] == "local-smoke-open100"
    assert profile["data_samples"] == "data/smoke/open100/raw.jsonl"
    assert profile["data_expected_records"] == 100

    manifest = json.loads((FIXTURE_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["sample_count"] == 100
    assert manifest["excluded_eval_benchmarks"] == [
        "VerilogEval",
        "RTLLM",
        "CVDP",
        "internal-rtl",
    ]
    assert {source["name"] for source in manifest["sources"]} == {
        "Cores-VeeR-EH1",
        "pulp-axi",
    }
    assert sum(source["selected"] for source in manifest["sources"]) == 100

    records = _records()
    assert len(records) == 100
    assert len({record["id"] for record in records}) == 100
    assert len({record["split_group"] for record in records}) == 100
    assert {record["source"] for record in records} == {"Cores-VeeR-EH1", "pulp-axi"}
    assert {record["license"] for record in records} == {
        "Apache-2.0",
        "Solderpad-0.51",
    }
    assert all(record["repo"].startswith("https://github.com/") for record in records)
    assert all(len(record["commit"]) == 40 for record in records)
    assert all(record["path"].endswith((".v", ".sv")) for record in records)
    assert all("module" in data_normalize.normalize(record["rtl"]) for record in records)


def test_open100_smoke_runs_data_stage_on_all_samples(tmp_path):
    profile = load_profile(PROFILE_PATH)
    profile["out_dir"] = str(tmp_path)
    report = run_smoke(profile, with_model=False, live_sandbox=False, out_dir=tmp_path)

    assert report["ok"] is True
    assert report["funnel_counters"] == {
        "ingest": {"kept": 100, "dropped": 0},
        "normalize": {"kept": 100, "dropped": 0},
        "dedup": {"kept": 100, "dropped": 0},
        "split": {"kept": 100, "dropped": 0},
    }
    data_stage = report["stage_smokes"]["data"]
    assert data_stage["ok"] is True
    assert data_stage["summary"] == "raw=100 -> norm=100 -> dedup=100 -> train=96/val=2/test=2"
    assert data_stage["split_counts"] == {"train": 96, "val": 2, "test": 2}
    assert data_stage["sources"] == ["Cores-VeeR-EH1", "pulp-axi"]

    stage_dir = tmp_path / "stage_runs" / "data"
    manifest = json.loads((stage_dir / "split-manifest.json").read_text(encoding="utf-8"))
    assert manifest["policy"] == "task-split-v1"
    assert manifest["counts"] == {"train": 96, "val": 2, "test": 2}
    assert len(manifest["assignments"]) == 100
    assert len(manifest["task_ids"]) == 100
    assert {entry["difficulty"] for entry in manifest["assignments"].values()} == {"unrated"}
    assert {entry["module_scope"] for entry in manifest["assignments"].values()} == {
        "single-module",
        "multi-module",
    }

    for name, expected in (("raw", 100), ("normalized", 100), ("deduped", 100)):
        rows = (stage_dir / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
        assert len(rows) == expected
    for split, expected in (("train", 96), ("val", 2), ("test", 2)):
        rows = (stage_dir / "sft" / f"{split}.jsonl").read_text(encoding="utf-8").splitlines()
        assert len(rows) == expected
        first = json.loads(rows[0])
        assert [message["role"] for message in first["messages"]] == ["user", "assistant"]
        assert first["messages"][0]["content"].startswith("Open-source RTL sample: ")
        assert "module" in first["messages"][1]["content"]
