"""Stage 2: normalize text and extract ports."""

from __future__ import annotations

import json
import pathlib
import re

from rtlcodingagent.data import funnel_counters

IN = pathlib.Path("artifacts/raw.jsonl")
OUT = pathlib.Path("artifacts/normalized.jsonl")

PORT_RE = re.compile(
    r"\b(input|output|inout)\s+(?:wire|reg|logic)?\s*(\[[^\]]+\])?\s*([A-Za-z_]\w*)"
)
COMMENT_RE = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)


def parse_ports(rtl: str) -> list[dict]:
    ports = []
    for direction, width, name in PORT_RE.findall(rtl):
        ports.append({"name": name, "direction": direction, "width": width or "1"})
    return ports


def normalize(rtl: str) -> str:
    rtl = COMMENT_RE.sub("", rtl)
    rtl = "\n".join(line.rstrip() for line in rtl.splitlines())
    return re.sub(r"\n{3,}", "\n\n", rtl).strip() + "\n"


def main() -> None:
    kept = dropped = 0
    with IN.open() as fi, OUT.open("w") as fo:
        for line in fi:
            rec = json.loads(line)
            rtl = normalize(rec["rtl"])
            if "module" not in rtl:
                dropped += 1
                continue
            rec["rtl"] = rtl
            rec["port_meta"] = parse_ports(rtl)
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            kept += 1
    funnel_counters.record("normalize", kept, dropped)


if __name__ == "__main__":
    main()
