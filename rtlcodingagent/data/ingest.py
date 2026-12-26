"""Stage 1: ingest raw RTL and open pairs into artifacts/raw.jsonl."""

from __future__ import annotations

import json
import pathlib
import subprocess
import tempfile

import yaml
from datasets import load_dataset

from rtlcodingagent.data import funnel_counters

OUT = pathlib.Path("artifacts/raw.jsonl")
RTL_EXT = {".v", ".sv", ".vh", ".svh"}
CHARS_PER_TOKEN = 3.5


def _emit(rec: dict, fh) -> int:
    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return len(rec.get("rtl", "")) + len(rec.get("spec", ""))


def ingest_hf(entry: dict, fh) -> tuple[int, int]:
    kept = chars = 0
    ds = load_dataset(entry["id"], streaming=True, split="train")
    for row in ds:
        if entry["kind"] == "rtl_slice":
            if row.get("language") not in {"Verilog", "SystemVerilog"}:
                continue
            rtl = row.get("content", "")
        else:
            rtl = row.get("rtl") or row.get("code") or ""
        if not rtl:
            continue
        chars += _emit({"id": f"{entry['id']}:{kept}", "source": entry["id"], "rtl": rtl}, fh)
        kept += 1
    return kept, chars


def ingest_git(entry: dict, fh) -> tuple[int, int]:
    kept = chars = 0
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["git", "clone", "--depth", "1", entry["url"], tmp],
            check=True,
            capture_output=True,
        )
        for p in pathlib.Path(tmp).rglob("*"):
            if p.suffix not in RTL_EXT or not p.is_file():
                continue
            rtl = p.read_text(errors="replace")
            chars += _emit(
                {"id": f"{entry['url']}:{p.name}:{kept}", "source": entry["url"], "rtl": rtl}, fh
            )
            kept += 1
    return kept, chars


def main() -> None:
    sources = yaml.safe_load(pathlib.Path("rtlcodingagent/data/sources.yaml").read_text())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    kept = chars = 0
    with OUT.open("w") as fh:
        for entry in sources.get("hf", []):
            if entry.get("kind") == "eval_only":
                continue
            k, c = ingest_hf(entry, fh)
            kept, chars = kept + k, chars + c
        for entry in sources.get("git", []):
            if entry.get("kind") == "eval_only":
                continue
            k, c = ingest_git(entry, fh)
            kept, chars = kept + k, chars + c
    funnel_counters.record("ingest", kept, tokens=int(chars / CHARS_PER_TOKEN))


if __name__ == "__main__":
    main()
