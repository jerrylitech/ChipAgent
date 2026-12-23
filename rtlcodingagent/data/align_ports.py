"""Stage 5: parser-based port alignment between spec, RTL and TB."""

from __future__ import annotations

import json
import pathlib
import re

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.data.normalize import parse_ports

IN = pathlib.Path("artifacts/annotated.jsonl")
OUT = pathlib.Path("artifacts/aligned.jsonl")


def aligned(rec: dict) -> bool:
    ports = rec.get("port_meta") or parse_ports(rec["rtl"])
    if not ports:
        return False
    text = rec.get("spec", "") + rec.get("tb", "")
    return all(re.search(rf"\b{re.escape(p['name'])}\b", text) for p in ports)


def main() -> None:
    kept = dropped = ok = 0
    with IN.open() as fi, OUT.open("w") as fo:
        for line in fi:
            rec = json.loads(line)
            rec["align_ok"] = aligned(rec)
            ok += rec["align_ok"]
            if not rec["align_ok"]:
                dropped += 1
                continue
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            kept += 1
    rate = ok / (kept + dropped) if kept + dropped else 0.0
    funnel_counters.record("align", kept, dropped, note=f"ok_rate={rate:.3f}")


if __name__ == "__main__":
    main()
