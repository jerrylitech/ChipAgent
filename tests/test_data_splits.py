import pytest

from rtlcodingagent.data.internal_benchmark import POLICY, TASKS, load_tasks, validate_disjoint
from rtlcodingagent.data.internal_benchmark import build_manifest as build_benchmark_manifest
from rtlcodingagent.data.task_difficulty import (
    classify_difficulty,
    classify_module_scope,
    classify_sample_difficulty,
)
from rtlcodingagent.data.task_split import assign_split, manifest, split_records
from rtlcodingagent.eval.benchmark_adapters import load_suite


def test_module_scope_counts_declarations():
    single = "module top(input a, output y); assign y = a; endmodule"
    multi = "module sub(input a, output y); assign y = a; endmodule\n" + single
    assert classify_module_scope(single) == "single-module"
    assert classify_module_scope(multi) == "multi-module"


def test_difficulty_uses_pass_rate_then_reward():
    assert classify_difficulty(pass_rate=0.0, mean_reward=0.9) == "hard"
    assert classify_difficulty(pass_rate=0.49) == "medium"
    assert classify_difficulty(pass_rate=0.5) == "easy"
    assert classify_difficulty(mean_reward=0.0) == "hard"
    assert classify_difficulty(mean_reward=0.74) == "medium"
    assert classify_difficulty(mean_reward=0.75) == "easy"
    assert classify_difficulty() == "unrated"


def test_sample_difficulty_uses_pass_count():
    assert classify_sample_difficulty(2, 2) == "easy"
    assert classify_sample_difficulty(1, 2) == "medium"
    assert classify_sample_difficulty(0, 2) == "hard"


def test_split_is_deterministic_and_group_scoped():
    recs = [{"id": f"t-{i}", "split_group": f"g-{i}"} for i in range(100)]
    first = split_records(recs)
    second = split_records(recs)
    assert {k: [r["id"] for r in v] for k, v in first.items()} == {
        k: [r["id"] for r in v] for k, v in second.items()
    }
    same_group = [{"id": "a", "split_group": "shared"}, {"id": "b", "split_group": "shared"}]
    assert assign_split(same_group[0]) == assign_split(same_group[1])


def test_manifest_records_derived_fields():
    rec = {
        "id": "t-1",
        "source": "demo",
        "module_scope": "multi-module",
        "difficulty": "hard",
    }
    data = manifest([rec])
    assert data["policy"] == "task-split-v1"
    assert data["task_ids"] == {"t-1": "t-1"}
    assert data["assignments"]["t-1"] == {
        "split": assign_split(rec),
        "source": "demo",
        "module_scope": "multi-module",
        "difficulty": "hard",
    }


def test_internal_benchmark_manifest_is_frozen_and_sliced():
    multi = "module sub(input a, output y); assign y = a; endmodule\nmodule top; endmodule"
    rec = {
        "id": "ib-1",
        "split_group": "ib-group",
        "source": "internal",
        "rtl": multi,
        "tb": "cocotb testbench",
        "spec": "multi-module design",
        "license": "internal",
        "task_type": "rtl-repair",
        "checks": ["syntax", "function"],
    }
    data = build_benchmark_manifest([rec], benchmark_id="internal-rtl", version="v1")
    assert data["policy"] == POLICY
    assert data["benchmark_id"] == "internal-rtl"
    assert data["version"] == "v1"
    assert data["role"] == "acceptance_gate"
    assert data["eval_only"] is True
    assert data["frozen"] is True
    assert data["counts"]["total"] == 1
    assert data["counts"]["by_module_scope"] == {"multi-module": 1}
    assert data["counts"]["by_capability_slice"] == {"rtl-repair": 1}
    task = data["tasks"]["ib-1"]
    assert task["eval_only"] is True
    assert task["module_scope"] == "multi-module"
    assert task["difficulty"] == "unrated"
    assert task["checks"] == ["syntax", "function"]
    assert task["golden_rtl_sha256"].startswith("sha256:")
    assert task["digest"].startswith("sha256:")


def test_internal_benchmark_seed_tasks_are_complete():
    assert TASKS.exists()
    records = load_tasks()
    assert len(records) >= 6
    assert {rec["id"] for rec in records} >= {f"ib-{i}" for i in range(1, 7)}
    for rec in records:
        assert rec["source"] == "internal"
        assert rec["eval_only"] is True
        assert rec["spec"].strip()
        assert "module " in rec["rtl"]
        assert rec["tb"].strip()
    data = build_benchmark_manifest(records)
    assert data["counts"]["total"] == len(records)
    assert data["counts"]["by_module_scope"].get("multi-module", 0) >= 1
    assert data["counts"]["by_module_scope"].get("single-module", 0) >= 1
    assert set(data["counts"]["by_capability_slice"]) == {"rtl-gen"}


def test_internal_benchmark_suite_loads_from_tracked_tasks():
    suite = load_suite("internal")
    records = load_tasks()
    assert [task["id"] for task in suite] == [rec["id"] for rec in records]
    for task in suite:
        assert task["prompt"][0]["role"] == "user"
        assert task["prompt"][0]["content"].strip()
        assert task["tb"].strip()
        assert task["top"]
        assert task["checks"]


def test_internal_benchmark_must_be_disjoint_from_split():
    rec = {"id": "ib-1", "split_group": "ib-group", "source": "internal", "rtl": "", "tb": ""}
    bench = build_benchmark_manifest([rec])
    split = manifest([{"id": "train-1", "split_group": "other"}])
    validate_disjoint(bench, split)
    overlapping = manifest([{"id": "train-1", "split_group": "ib-group"}])
    with pytest.raises(ValueError, match="overlaps training split"):
        validate_disjoint(bench, overlapping)
    overlap_id = manifest([{"id": "ib-1", "split_group": "other"}])
    with pytest.raises(ValueError, match="overlaps training split"):
        validate_disjoint(bench, overlap_id)
