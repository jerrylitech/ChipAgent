"""Deterministic task-level train/val/test assignment shared by training stages."""

from __future__ import annotations

import hashlib
import json
import pathlib

SEED = 42
VAL_FRACTION = 0.025
TEST_FRACTION = 0.025
TRAIN_FRACTION = 1.0 - VAL_FRACTION - TEST_FRACTION
SPLIT_NAMES = ("train", "val", "test")


def group_key(rec: dict) -> str:
    return str(rec.get("split_group") or rec.get("id") or "")


def _bucket(key: str, seed: int) -> float:
    digest = hashlib.sha256(f"{seed}:{key}".encode()).digest()
    return int.from_bytes(digest[:8], "big") / float(1 << 64)


def assign_split(rec: dict, seed: int = SEED) -> str:
    value = _bucket(group_key(rec), seed)
    if value < VAL_FRACTION:
        return "val"
    if value < VAL_FRACTION + TEST_FRACTION:
        return "test"
    return "train"


def split_records(records: list[dict], seed: int = SEED) -> dict[str, list[dict]]:
    splits: dict[str, list[dict]] = {name: [] for name in SPLIT_NAMES}
    for rec in records:
        splits[assign_split(rec, seed)].append(rec)
    return splits


def manifest(records: list[dict], seed: int = SEED) -> dict:
    assignments = {}
    task_ids = {}
    for rec in records:
        key = group_key(rec)
        if rec.get("id"):
            task_ids[str(rec["id"])] = key
        assignments[key] = {
            "split": assign_split(rec, seed),
            "source": rec.get("source"),
            "module_scope": rec.get("module_scope"),
            "difficulty": rec.get("difficulty", "unrated"),
        }
    counts = {name: 0 for name in SPLIT_NAMES}
    for entry in assignments.values():
        counts[entry["split"]] += 1
    return {
        "policy": "task-split-v1",
        "seed": seed,
        "ratios": {
            "train": TRAIN_FRACTION,
            "val": VAL_FRACTION,
            "test": TEST_FRACTION,
        },
        "counts": counts,
        "task_ids": task_ids,
        "assignments": assignments,
    }


def write_manifest(path: pathlib.Path, records: list[dict], seed: int = SEED) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = manifest(records, seed)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return data
