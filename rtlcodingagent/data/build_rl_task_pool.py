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
        rec["ppa"] = DEFAULT_PPA
        instance_json = json.dumps(
            {
                "cwd": "/workspace",
                "dataset_type": DATASET_TYPE,
                "docker_image": DOCKER_IMAGE,
                "instance_id": rec["id"],
                "problem_statement": rec["spec"],
                "port_meta": rec["port_meta"],
                "ppa": rec["ppa"],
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


def main() -> None:
    recs = [json.loads(line) for line in IN.open() if json.loads(line).get("align_ok", True)]
    rng = random.Random(SEED)
    rng.shuffle(recs)
    pool = recs[:N]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = build_rows(pool)
    table = pa.Table.from_pylist(rows)
    n_val = max(1, round(len(pool) * 0.025))
    for name, sl in (
        ("train", slice(2 * n_val, None)),
        ("val", slice(0, n_val)),
        ("test", slice(n_val, 2 * n_val)),
    ):
        pq.write_table(
            table.slice(sl.start or 0, (sl.stop or len(rows)) - (sl.start or 0)),
            OUT / f"{name}.parquet",
        )
        with (OUT / f"{name}.swift.jsonl").open("w") as fo:
            for row in rows[sl]:
                fo.write(json.dumps(row, ensure_ascii=False) + "\n")
    funnel_counters.record("rl_pool", len(pool))


if __name__ == "__main__":
    main()
