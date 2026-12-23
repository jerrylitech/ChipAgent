"""Stage 3: exact then near-duplicate removal."""

from __future__ import annotations

import hashlib
import json
import pathlib

from datasketch import MinHash, MinHashLSH

from rtlcodingagent.data import funnel_counters

IN = pathlib.Path("artifacts/normalized.jsonl")
OUT = pathlib.Path("artifacts/deduped.jsonl")
THRESHOLD = 0.8


def _minhash(text: str) -> MinHash:
    m = MinHash(num_perm=128)
    for tok in text.split():
        m.update(tok.encode())
    return m


def main() -> None:
    seen: set[str] = set()
    lsh = MinHashLSH(threshold=THRESHOLD, num_perm=128)
    kept = exact = near = 0
    with IN.open() as fi, OUT.open("w") as fo:
        for line in fi:
            rec = json.loads(line)
            digest = hashlib.sha256(rec["rtl"].encode()).hexdigest()
            if digest in seen:
                exact += 1
                continue
            mh = _minhash(rec["rtl"])
            if lsh.query(mh):
                near += 1
                continue
            seen.add(digest)
            lsh.insert(rec["id"], mh)
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            kept += 1
    funnel_counters.record("dedup", kept, exact + near, note=f"exact={exact} near={near}")


if __name__ == "__main__":
    main()
