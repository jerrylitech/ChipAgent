"""Distributed data funnel on Ray Data (production path).

rtlcodingagent/rtlcodingagent/data/*.py remain the single-node smoke path; this module runs the same stages as Ray Data
operators on a Ray cluster. Shared actors hold the near-dup index and funnel counters so all
workers see one view; verification fans out across the sandbox replicas in SANDBOX_URLS.
Output keeps the artifacts/verified.jsonl contract, so split / SFT views / RL pool builders
are unchanged. See docs/distributed.md for cluster topology and sizing.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
from typing import Any, cast

import pandas as pd
import ray
from datasketch import MinHashLSH
from openai import OpenAI

from rtlcodingagent.data import funnel_counters
from rtlcodingagent.data.align_ports import aligned
from rtlcodingagent.data.annotate import TB_PROMPT
from rtlcodingagent.data.deduplicate import _minhash
from rtlcodingagent.data.instruction_spec import (
    build_spec_prompt,
    has_required_sections,
    parse_instruction_response,
    strip_code_fence,
)
from rtlcodingagent.data.normalize import module_name, normalize, parse_ports
from rtlcodingagent.sandbox.client import Sandbox

IN = os.environ.get("RAY_DATA_IN", "artifacts/raw.jsonl")
OUT = pathlib.Path("artifacts/verified.jsonl")
URLS = [
    u.strip()
    for u in os.environ.get("SANDBOX_URLS", "http://localhost:8080").split(",")
    if u.strip()
]
N_NORMALIZE = int(os.environ.get("RAY_CONCURRENCY_NORMALIZE", "8"))
N_DEDUP = int(os.environ.get("RAY_CONCURRENCY_DEDUP", "4"))
N_ANNOTATE = int(os.environ.get("RAY_CONCURRENCY_ANNOTATE", "16"))
N_VERIFY = int(os.environ.get("RAY_CONCURRENCY_VERIFY", str(4 * len(URLS))))


@ray.remote
class DedupIndex:
    """Single shared near-dup view; the index is small relative to the corpus."""

    def __init__(self, threshold: float = 0.8, num_perm: int = 128):
        self.lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
        self.seen: set[str] = set()
        self.exact = self.near = 0

    def admit(self, digest: str, mh) -> bool:
        if digest in self.seen:
            self.exact += 1
            return False
        if self.lsh.query(mh):
            self.near += 1
            return False
        self.seen.add(digest)
        self.lsh.insert(digest, mh)
        return True

    def counts(self) -> tuple[int, int]:
        return self.exact, self.near


@ray.remote
class Stats:
    def __init__(self):
        self.rows: dict[str, list[int]] = {}

    def inc(self, stage: str, kept: int, dropped: int, tokens: int = 0) -> None:
        row = self.rows.setdefault(stage, [0, 0, 0])
        row[0] += kept
        row[1] += dropped
        row[2] += tokens

    def snapshot(self) -> dict[str, list[int]]:
        return self.rows


def _frame(df: pd.DataFrame, rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=df.columns)


class Normalize:
    def __init__(self, stats):
        self.stats = stats

    def __call__(self, df: pd.DataFrame) -> pd.DataFrame:
        out, kept, dropped, tokens = [], 0, 0, 0
        for rec in df.to_dict("records"):
            rtl = normalize(rec["rtl"])
            if "module" not in rtl:
                dropped += 1
                continue
            rec["rtl"] = rtl
            rec["port_meta"] = parse_ports(rtl)
            tokens += len(rtl.split())
            kept += 1
            out.append(rec)
        self.stats.inc.remote("normalize", kept, dropped, tokens)
        return _frame(df, out)


class Dedup:
    def __init__(self, index, stats):
        self.index, self.stats = index, stats

    def __call__(self, df: pd.DataFrame) -> pd.DataFrame:
        recs = df.to_dict("records")
        digests = [hashlib.sha256(r["rtl"].encode()).hexdigest() for r in recs]
        mhs = [_minhash(r["rtl"]) for r in recs]
        admit = ray.get([self.index.admit.remote(d, m) for d, m in zip(digests, mhs)])
        out = [r for r, ok in zip(recs, admit) if ok]
        self.stats.inc.remote("dedup", len(out), len(recs) - len(out))
        return _frame(df, out)


class Annotate:
    def __init__(self, stats):
        self.stats = stats
        self.client = OpenAI(
            base_url=os.environ.get("TEACHER_BASE_URL", "http://localhost:8000/v1"),
            api_key=os.environ.get("TEACHER_API_KEY", "local"),
        )
        self.model = os.environ.get("TEACHER_MODEL", "Qwen/Qwen3-Coder-480B-A35B-Instruct")

    def _ask(self, prompt: str) -> str:
        message = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        ).choices[0].message
        return (message.content or "").strip()

    def __call__(self, df: pd.DataFrame) -> pd.DataFrame:
        out, kept, dropped = [], 0, 0
        for rec in df.to_dict("records"):
            top = rec.get("module") or module_name(rec["rtl"])
            try:
                spec_raw = self._ask(build_spec_prompt(top, rec["rtl"]))
                tb_raw = self._ask(TB_PROMPT.format(top=top, rtl=rec["rtl"]))
            except Exception:  # noqa: BLE001 - any teacher API failure drops the sample
                dropped += 1
                continue
            spec = parse_instruction_response(spec_raw)
            tb = strip_code_fence(tb_raw)
            if not spec or not has_required_sections(spec) or not tb:
                dropped += 1
                continue
            rec["spec"] = spec
            rec["tb"] = tb
            rec["tb_kind"] = "cocotb"
            kept += 1
            out.append(rec)
        self.stats.inc.remote("annotate", kept, dropped)
        return _frame(df, out)


class Align:
    def __init__(self, stats):
        self.stats = stats

    def __call__(self, df: pd.DataFrame) -> pd.DataFrame:
        out, dropped = [], 0
        for rec in df.to_dict("records"):
            rec["align_ok"] = aligned(rec)
            if not rec["align_ok"]:
                dropped += 1
                continue
            out.append(rec)
        self.stats.inc.remote("align", len(out), dropped)
        return _frame(df, out)


class Verify:
    """Dual-sim self-equivalence; each worker spreads requests over the sandbox replicas."""

    def __init__(self, stats):
        self.stats = stats
        self.sbs = [Sandbox(base_url=u) for u in URLS]

    def __call__(self, df: pd.DataFrame) -> pd.DataFrame:
        out, kept, dropped, disagree = [], 0, 0, 0
        for i, rec in enumerate(df.to_dict("records")):
            sb = self.sbs[hash(rec["id"]) % len(self.sbs)]
            sources = {"dut.v": rec["rtl"], "test_dut.py": rec["tb"]}
            a = sb.sim(sources, top="dut", simulator="icarus")
            b = sb.sim(sources, top="dut", simulator="verilator")
            if a.passed and b.passed:
                kept += 1
                out.append(rec)
            else:
                dropped += 1
                disagree += a.passed != b.passed
        self.stats.inc.remote("verify", kept, dropped)
        self.stats.inc.remote("disagree", disagree, 0)
        return _frame(df, out)


def main() -> None:
    ray.init(address=os.environ.get("RAY_ADDRESS", "auto"))
    index = cast(Any, DedupIndex).remote()
    stats = cast(Any, Stats).remote()
    ds = ray.data.read_json(IN)
    ds = ds.map_batches(
        Normalize, fn_constructor_args=(stats,), batch_format="pandas", concurrency=N_NORMALIZE
    )
    ds = ds.map_batches(
        Dedup, fn_constructor_args=(index, stats), batch_format="pandas", concurrency=N_DEDUP
    )
    ds = ds.map_batches(
        Annotate, fn_constructor_args=(stats,), batch_format="pandas", concurrency=N_ANNOTATE
    )
    ds = ds.map_batches(
        Align, fn_constructor_args=(stats,), batch_format="pandas", concurrency=N_NORMALIZE
    )
    ds = ds.map_batches(
        Verify, fn_constructor_args=(stats,), batch_format="pandas", concurrency=N_VERIFY
    )
    rows = ds.take_all()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as fo:
        for rec in rows:
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
    exact, near = ray.get(index.counts.remote())
    for stage, (kept, dropped, tokens) in ray.get(stats.snapshot.remote()).items():
        note = f"exact={exact} near={near}" if stage == "dedup" else ""
        funnel_counters.record(stage, kept, dropped, tokens or None, note=note)
    funnel_counters.record("verified_total", len(rows))
    from rtlcodingagent.data import split

    split.main()


if __name__ == "__main__":
    main()
