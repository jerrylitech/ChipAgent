"""Assemble the SFT training set by concatenating the plain train split and trajectory view."""

from __future__ import annotations

import pathlib

from rtlcodingagent.data import funnel_counters

OUT = pathlib.Path("artifacts/sft")
VIEWS = (
    OUT / "train.jsonl",
    OUT / "trajectories/train.jsonl",
)


def main() -> None:
    target = OUT / "train_set.jsonl"
    total = 0
    with target.open("w") as fo:
        for path in VIEWS:
            if not path.exists():
                continue
            for line in path.open():
                fo.write(line)
                total += 1
    funnel_counters.record("sft:train_set", total)


if __name__ == "__main__":
    main()
