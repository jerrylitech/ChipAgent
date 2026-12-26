"""RL pool: tasks with TB, port metadata and PPA constraints, in verl and ms-swift views.

Rows follow the MiMo-V2.6-RL-oss contract (`data_source`, `ability`, `agent_name`,
`prompt`, `reward_model`, `extra_info`) so they drop into the same verl
Parquet path the MiMo team trains on. `agent_name` assigns each row a harness
from `rtlcodingagent.harness.harness_registry`, so one pool trains across harnesses
instead of a single loop. `extra_info.instance_json` carries the per-instance
environment (cwd, docker image, problem statement) like the released dataset.
"""

from __future__ import annotations

import json
import os
import pathlib
import random

import pyarrow as pa
import pyarrow.parquet as pq

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.data.task_difficulty import classify_difficulty, classify_module_scope
from rtlcodingagent.data.task_split import (
    SPLIT_NAMES,
    TEST_FRACTION,
    VAL_FRACTION,
    assign_split,
    split_records,
)
from rtlcodingagent.harness.harness_registry import HARNESS_MIX, assign_harnesses

IN = pathlib.Path("artifacts/verified.jsonl")
OUT = pathlib.Path("artifacts/rl")
N = int(os.environ.get("RL_POOL_SIZE", "2000"))
SEED = 42
DOCKER_IMAGE = os.environ.get("RL_DOCKER_IMAGE", "rtlcodingagent/sim:0.1")
DATASET_TYPE = "rtlcodingagent-rtl"
DEFAULT_PPA = {
    "clock_ns": 10.0,
    "liberty": "nangate45",
    "activity": None,
    "area_um2": 1000.0,
    "power_mw": 10.0,
}


def build_rows(pool: list[dict], mix: tuple[str, ...] = HARNESS_MIX) -> list[dict]:
    """One RL-oss-contract row per task; harness labels rotate deterministically."""
    harnesses = assign_harnesses(len(pool), mix)
    rows = []
    for index, (rec, agent_name) in enumerate(zip(pool, harnesses)):
        ppa = rec.get("ppa") or DEFAULT_PPA
        module_scope = rec.get("module_scope") or classify_module_scope(rec.get("rtl", ""))
        difficulty = rec.get("difficulty") or classify_difficulty(
            pass_rate=rec.get("eval_pass_rate"),
            mean_reward=rec.get("eval_mean_reward"),
        )
        instance_json = json.dumps(
            {
                "cwd": "/workspace",
                "dataset_type": DATASET_TYPE,
                "docker_image": DOCKER_IMAGE,
                "instance_id": rec["id"],
                "problem_statement": rec["spec"],
                "port_meta": rec["port_meta"],
                "ppa": ppa,
                "module_scope": module_scope,
                "difficulty": difficulty,
                "split": assign_split(rec),
            },
            ensure_ascii=False,
        )
        rows.append(
            {
                "data_source": rec["source"],
                "ability": "rtl",
                "agent_name": agent_name,
                "prompt": [{"role": "user", "content": rec["spec"]}],
                "reward_model": {"ground_truth": rec["tb"], "style": "rule"},
                "extra_info": {
                    "dataset_type": DATASET_TYPE,
                    "index": index,
                    "instance_id": rec["id"],
                    "instance_json": instance_json,
                },
            }
        )
    return rows


def select_pool(recs: list[dict], n: int, seed: int = SEED) -> dict[str, list[dict]]:
    """Take up to n tasks while preserving the shared train/val/test assignment."""
    n = min(n, len(recs))
    by_split = split_records(recs, seed)
    rng = random.Random(seed)
    for group in by_split.values():
        rng.shuffle(group)
    if n <= 0:
        return {name: [] for name in SPLIT_NAMES}
    if n >= len(recs):
        return by_split
    n_val = min(len(by_split["val"]), max(1, round(n * VAL_FRACTION)))
    n_test = min(len(by_split["test"]), max(1, round(n * TEST_FRACTION)))
    n_train = min(len(by_split["train"]), max(0, n - n_val - n_test))
    return {
        "train": by_split["train"][:n_train],
        "val": by_split["val"][:n_val],
        "test": by_split["test"][:n_test],
    }


def main() -> None:
    recs = [rec for rec in (json.loads(line) for line in IN.open()) if rec.get("align_ok", True)]
    selected = select_pool(recs, N, SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for name in SPLIT_NAMES:
        rows = build_rows(selected[name])
        total += len(rows)
        pq.write_table(pa.Table.from_pylist(rows), OUT / f"{name}.parquet")
        with (OUT / f"{name}.swift.jsonl").open("w") as fo:
            for row in rows:
                fo.write(json.dumps(row, ensure_ascii=False) + "\n")
    funnel_counters.record("rl_pool", total)


if __name__ == "__main__":
    main()
