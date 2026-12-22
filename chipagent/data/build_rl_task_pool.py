"""RL pool: tasks with TB, port metadata and PPA constraints, in verl and ms-swift views."""

from __future__ import annotations

import json
import os
import pathlib
import random

import pyarrow as pa
import pyarrow.parquet as pq

from chipagent.data import funnel_counters

IN = pathlib.Path("artifacts/verified.jsonl")
OUT = pathlib.Path("artifacts/rl")
N = int(os.environ.get("RL_POOL_SIZE", "2000"))
SEED = 42
DEFAULT_PPA = {
    "clock_ns": 10.0,
    "liberty": "nangate45",
    "activity": None,
    "area_um2": 1000.0,
    "power_mw": 10.0,
}


def main() -> None:
    recs = [json.loads(line) for line in IN.open() if json.loads(line).get("align_ok", True)]
    rng = random.Random(SEED)
    rng.shuffle(recs)
    pool = recs[:N]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for rec in pool:
        rec["ppa"] = DEFAULT_PPA
        rows.append(
            {
                "data_source": rec["source"],
                "prompt": [{"role": "user", "content": rec["spec"]}],
                "ability": "rtl",
                "reward_model": {"style": "rule", "ground_truth": rec["tb"]},
                "extra_info": {"id": rec["id"], "port_meta": rec["port_meta"], "ppa": rec["ppa"]},
            }
        )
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
