import json

from rtlcodingagent.data.build_rl_task_pool import DATASET_TYPE, DOCKER_IMAGE, build_rows
from rtlcodingagent.harness.harness_registry import REGISTRY

REC = {
    "id": "task-0",
    "source": "demo",
    "spec": "a counter with enable",
    "tb": "cocotb testbench text",
    "port_meta": {"clk": {"direction": "input", "width": 1}},
}


def _recs(n: int) -> list[dict]:
    return [{**REC, "id": f"task-{i}"} for i in range(n)]


def test_rows_follow_rl_oss_contract():
    rows = build_rows(_recs(2), mix=("rtlcodingagent", "mimoagent"))
    row = rows[0]
    assert set(row) == {
        "data_source",
        "ability",
        "agent_name",
        "prompt",
        "reward_model",
        "extra_info",
    }
    assert row["ability"] == "rtl"
    assert row["prompt"] == [{"role": "user", "content": REC["spec"]}]
    assert row["reward_model"] == {"ground_truth": REC["tb"], "style": "rule"}
    assert row["agent_name"] in REGISTRY
    extra = row["extra_info"]
    assert extra["dataset_type"] == DATASET_TYPE
    assert extra["instance_id"] == "task-0"
    assert extra["index"] == 0
    instance = json.loads(extra["instance_json"])
    assert instance["docker_image"] == DOCKER_IMAGE
    assert instance["instance_id"] == "task-0"
    assert instance["problem_statement"] == REC["spec"]
    assert instance["port_meta"] == REC["port_meta"]
    assert instance["ppa"]["liberty"] == "nangate45"


def test_harness_mix_rotates():
    rows = build_rows(_recs(8))
    labels = [row["agent_name"] for row in rows]
    assert labels[:4] == labels[4:8]
    assert set(labels) == set(REGISTRY)
