"""Benchmark suite loaders. Eval-only sources never enter training pools."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess

CACHE = pathlib.Path("artifacts/benchmarks")


def _clone(url: str) -> pathlib.Path:
    dest = CACHE / url.rstrip("/").split("/")[-1]
    if not dest.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--depth", "1", url, str(dest)], check=True, capture_output=True
        )
    return dest


def _tasks_from_dir(root: pathlib.Path) -> list[dict]:
    tasks = []
    for p in sorted(root.rglob("*.json")) + sorted(root.rglob("*.jsonl")):
        for line in p.read_text().splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "prompt" in rec and ("tb" in rec or "testbench" in rec):
                tasks.append(
                    {
                        "id": rec.get("task_id", p.stem),
                        "prompt": [{"role": "user", "content": rec["prompt"]}],
                        "tb": rec.get("tb") or rec.get("testbench"),
                    }
                )
    return tasks


def load_suite(name: str) -> list[dict]:
    if name == "internal":
        from rtlcodingagent.data.internal_benchmark import load_tasks

        return [
            {
                "id": rec["id"],
                "prompt": [{"role": "user", "content": rec["spec"]}],
                "tb": rec["tb"],
                "top": rec.get("top"),
                "checks": rec.get("checks", []),
            }
            for rec in load_tasks()
        ]
    if name == "verilogeval":
        return _tasks_from_dir(_clone("https://github.com/NVlabs/verilog-eval"))
    if name == "rtllm":
        return _tasks_from_dir(_clone("https://github.com/hkust-zhiyao/RTLLM"))
    if name == "cvdp":
        from datasets import load_dataset

        ds = load_dataset(
            "nvidia/cvdp-benchmark-dataset",
            name=os.environ.get("CVDP_CONFIG") or None,
            split="test",
        )
        return [
            {
                "id": str(r.get("id", i)),
                "prompt": [{"role": "user", "content": r.get("prompt", r.get("question", ""))}],
                "tb": r.get("tb", r.get("testbench", "")),
            }
            for i, r in enumerate(ds)
        ]
    raise ValueError(f"unknown suite {name}")
