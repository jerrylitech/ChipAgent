"""Stage 7: stratified split and SFT messages view."""

from __future__ import annotations

import json
import pathlib
import random

from rtlcodingagent.data import funnel_counters

IN = pathlib.Path("artifacts/verified.jsonl")
OUT = pathlib.Path("artifacts/sft")
SEED = 42


def main() -> None:
    recs = [json.loads(line) for line in IN.open()]
    rng = random.Random(SEED)
    by_source: dict[str, list[dict]] = {}
    for rec in recs:
        by_source.setdefault(rec["source"], []).append(rec)
    splits: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    for group in by_source.values():
        rng.shuffle(group)
        n = len(group)
        n_val = max(1, round(n * 0.025))
        splits["val"] += group[:n_val]
        splits["test"] += group[n_val : 2 * n_val]
        splits["train"] += group[2 * n_val :]
    OUT.mkdir(parents=True, exist_ok=True)
    for name, group in splits.items():
        with (OUT / f"{name}.jsonl").open("w") as fo:
            for rec in group:
                fo.write(
                    json.dumps(
                        {
                            "messages": [
                                {"role": "user", "content": rec["spec"]},
                                {"role": "assistant", "content": rec["rtl"]},
                            ]
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        funnel_counters.record(f"split:{name}", len(group))


if __name__ == "__main__":
    main()
