"""Parse Verilator coverage.dat into branch/expr and toggle hit ratios."""

from __future__ import annotations

import pathlib

KINDS = {"toggle": "toggle", "expr": "branch", "branch": "branch"}


def parse_verilator_coverage(path: pathlib.Path) -> dict | None:
    """Return {"branch": ratio|None, "toggle": ratio|None, "points": int} or None."""
    if not path.exists():
        return None
    totals = {"branch": 0, "toggle": 0}
    hits = {"branch": 0, "toggle": 0}
    for line in path.read_text(errors="replace").splitlines():
        if not line.startswith("C '"):
            continue
        meta, _, count = line.rpartition("' ")
        fields = {}
        for part in meta[3:].split("\x01"):
            if "\x02" in part:
                key, value = part.split("\x02", 1)
                fields[key] = value
        kind = KINDS.get(fields.get("t", ""))
        if not kind:
            continue
        totals[kind] += 1
        if count and int(count.split()[0]) > 0:
            hits[kind] += 1
    if not any(totals.values()):
        return None
    return {
        "branch": hits["branch"] / totals["branch"] if totals["branch"] else None,
        "toggle": hits["toggle"] / totals["toggle"] if totals["toggle"] else None,
        "points": totals["branch"] + totals["toggle"],
    }
