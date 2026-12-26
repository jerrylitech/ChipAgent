"""Internal benchmark manifest: frozen eval_only tasks outside train/val/test."""

from __future__ import annotations

import hashlib
import json
import pathlib
from collections import Counter

from rtlcodingagent.data.task_difficulty import classify_difficulty, classify_module_scope

POLICY = "internal-benchmark-v1"
BENCHMARK_ID = "internal-rtl"
VERSION = "v1"
DEFAULT_CHECKS = ("syntax", "function", "ppa")
TASKS = pathlib.Path("data/benchmarks/internal/tasks.jsonl")
MANIFEST = pathlib.Path("artifacts/benchmarks/internal/manifest.json")
SPLIT_MANIFEST = pathlib.Path("artifacts/splits/manifest.json")


def _sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def _task_digest(rec: dict) -> str:
    payload = {k: rec.get(k) for k in ("id", "source", "spec", "rtl", "tb", "port_meta", "ppa")}
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _split_group(rec: dict) -> str:
    return str(rec.get("split_group") or rec.get("id") or "")


def build_manifest(
    records: list[dict],
    *,
    benchmark_id: str = BENCHMARK_ID,
    version: str = VERSION,
) -> dict:
    tasks: dict[str, dict] = {}
    for rec in records:
        task_id = str(rec["id"])
        module_scope = rec.get("module_scope") or classify_module_scope(rec.get("rtl", ""))
        difficulty = rec.get("difficulty") or classify_difficulty(
            pass_rate=rec.get("eval_pass_rate"),
            mean_reward=rec.get("eval_mean_reward"),
        )
        tasks[task_id] = {
            "task_id": task_id,
            "split_group": _split_group(rec),
            "source": rec.get("source"),
            "eval_only": True,
            "capability_slice": rec.get("capability_slice") or rec.get("task_type") or "rtl-gen",
            "module_scope": module_scope,
            "difficulty": difficulty,
            "checks": list(rec.get("checks") or DEFAULT_CHECKS),
            "license": rec.get("license", "unknown"),
            "golden_rtl_sha256": _sha256(rec.get("rtl", "")),
            "tb_sha256": _sha256(rec.get("tb", "")),
            "digest": _task_digest(rec),
        }
    entries = list(tasks.values())
    return {
        "policy": POLICY,
        "benchmark_id": benchmark_id,
        "version": version,
        "role": "acceptance_gate",
        "eval_only": True,
        "frozen": True,
        "counts": {
            "total": len(tasks),
            "by_source": dict(sorted(Counter(t["source"] for t in entries).items())),
            "by_module_scope": dict(
                sorted(Counter(t["module_scope"] for t in entries).items())
            ),
            "by_difficulty": dict(sorted(Counter(t["difficulty"] for t in entries).items())),
            "by_capability_slice": dict(
                sorted(Counter(t["capability_slice"] for t in entries).items())
            ),
        },
        "contamination": {
            "ngram": 8,
            "max_overlap": 0.2,
            "status": "required",
            "checked_against": "artifacts/splits/manifest.json",
        },
        "tasks": tasks,
    }


def write_manifest(path: pathlib.Path, records: list[dict], **kwargs) -> dict:
    data = build_manifest(records, **kwargs)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return data


def validate_disjoint(benchmark_manifest: dict, split_manifest: dict) -> None:
    """Fail if any benchmark task id or split_group appears in the training split."""
    benchmark_keys = {
        key
        for task in benchmark_manifest.get("tasks", {}).values()
        for key in (task.get("task_id"), task.get("split_group"))
        if key
    }
    split_keys = set(split_manifest.get("assignments", {}))
    split_keys.update(split_manifest.get("task_ids", {}))
    overlap = sorted(benchmark_keys & split_keys)
    if overlap:
        sample = ", ".join(overlap[:5])
        raise ValueError(f"internal benchmark overlaps training split: {sample}")


def load_tasks(path: pathlib.Path = TASKS) -> list[dict]:
    """Load task rows and resolve optional rtl_file / tb_file references."""
    if not path.exists():
        raise SystemExit(f"internal benchmark tasks not found: {path}")
    base = path.parent
    records = []
    for line in path.open():
        rec = json.loads(line)
        for field, file_field in (("rtl", "rtl_file"), ("tb", "tb_file")):
            if file_field in rec:
                rec[field] = (base / rec[file_field]).read_text()
        records.append(rec)
    return records


def main() -> None:
    records = load_tasks()
    data = write_manifest(MANIFEST, records)
    if SPLIT_MANIFEST.exists():
        validate_disjoint(data, json.loads(SPLIT_MANIFEST.read_text()))
    print(f"wrote {MANIFEST}: {data['counts']['total']} tasks")


if __name__ == "__main__":
    main()
