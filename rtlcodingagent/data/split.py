"""Stage 7: shared task-level split and plain SFT messages view."""

from __future__ import annotations

import json
import pathlib

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.data.internal_benchmark import MANIFEST as BENCHMARK_MANIFEST
from rtlcodingagent.data.internal_benchmark import validate_disjoint
from rtlcodingagent.data.task_split import SEED, split_records, write_manifest

IN = pathlib.Path("artifacts/verified.jsonl")
OUT = pathlib.Path("artifacts/sft")
SPLIT_MANIFEST = pathlib.Path("artifacts/splits/manifest.json")


def main() -> None:
    recs = [json.loads(line) for line in IN.open()]
    if any(rec.get("eval_only") for rec in recs):
        raise ValueError("eval_only rows must stay outside artifacts/verified.jsonl")
    data = write_manifest(SPLIT_MANIFEST, recs, SEED)
    if BENCHMARK_MANIFEST.exists():
        validate_disjoint(json.loads(BENCHMARK_MANIFEST.read_text()), data)
    splits = split_records(recs, SEED)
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
