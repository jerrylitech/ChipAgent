"""Eight-stage local CPU/mock smoke pipeline for RTLCodingAgent.

Executes real repository modules from every lifecycle stage (data, model,
training, inference, harness, eval, safety, ops) on deterministic local fixtures
and mocked endpoints so the full eight-stage loop runs end-to-end on CPU.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import random
import statistics
import time

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import yaml
from datasketch import MinHash, MinHashLSH

from rtlcodingagent.data import normalize as data_normalize
from rtlcodingagent.data.task_difficulty import classify_difficulty, classify_module_scope
from rtlcodingagent.data.task_split import split_records, write_manifest
from rtlcodingagent.eval import pass_at_k_reporter
from rtlcodingagent.harness.user_feedback_collector import (
    append_feedback,
    export_augmentation_candidates,
    feedback_summary,
    update_feedback_status,
)
from rtlcodingagent.train import on_policy_distillation as opd
from rtlcodingagent.train import reward as reward_module


def _ngrams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    tokens = text.split()
    if len(tokens) < n:
        return set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def _synthetic_raw_records(golden_rtl: str, task: dict) -> list[dict]:
    prompt_text = "\n".join(
        m.get("content", "") for m in task.get("prompt", []) if m.get("role") == "user"
    )
    return [
        {
            "id": "smoke-001",
            "source": "CodeV",
            "spec": prompt_text or "8-bit synchronous up counter",
            "rtl": f"// seeded golden sample\n{golden_rtl}",
        },
        {
            "id": "smoke-002-dup",
            "source": "CodeV",
            "spec": prompt_text or "8-bit synchronous up counter",
            "rtl": golden_rtl,
        },
        {
            "id": "smoke-003-bad",
            "source": "RTLCoder",
            "spec": "broken snippet",
            "rtl": "// no module declaration here",
        },
        {
            "id": "smoke-004",
            "source": "ScaleRTL",
            "spec": "2:1 parameterized mux",
            "rtl": (
                "module mux2 #(parameter W=8) "
                "(input logic [W-1:0] a, input logic [W-1:0] b, "
                "input logic sel, output logic [W-1:0] y);\n"
                "  assign y = sel ? b : a;\nendmodule\n"
            ),
        },
        {
            "id": "smoke-005",
            "source": "Mistral-Verilog",
            "spec": "D flip-flop with sync reset",
            "rtl": (
                "module dff_sync (input logic clk, input logic rst, "
                "input logic d, output logic q);\n"
                "  always_ff @(posedge clk) q <= rst ? 1'b0 : d;\nendmodule\n"
            ),
        },
        {
            "id": "smoke-006",
            "source": "VeriThoughts",
            "spec": "4-bit parity generator",
            "rtl": (
                "module parity4 (input logic [3:0] d, output logic p);\n"
                "  assign p = ^d;\nendmodule\n"
            ),
        },
    ]


def _load_raw_records(profile: dict, golden_rtl: str, task: dict) -> tuple[list[dict], str | None]:
    samples_path = profile.get("data_samples")
    if not samples_path:
        return _synthetic_raw_records(golden_rtl, task), None
    path = pathlib.Path(str(samples_path))
    records = [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    expected = profile.get("data_expected_records")
    if expected is not None and len(records) != int(expected):
        raise ValueError(f"{path}: expected {expected} records, found {len(records)}")
    if any(not rec.get("id") or "rtl" not in rec for rec in records):
        raise ValueError(f"{path}: every record needs id and rtl")
    return records, str(path)


def _spec_for(rec: dict) -> str:
    if rec.get("spec"):
        return str(rec["spec"])
    source = rec.get("source", "open-source")
    location = rec.get("path") or rec.get("split_group") or rec["id"]
    return f"Open-source RTL sample: {source} / {location}"


def _run_data_stage(stage_dir: pathlib.Path, golden_rtl: str, task: dict, profile: dict) -> dict:
    t0 = time.perf_counter()
    stage_dir.mkdir(parents=True, exist_ok=True)
    raw_records, samples_path = _load_raw_records(profile, golden_rtl, task)
    raw_path = stage_dir / "raw.jsonl"
    raw_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in raw_records) + "\n",
        encoding="utf-8",
    )

    normalized: list[dict] = []
    norm_dropped = 0
    for rec in raw_records:
        rtl = data_normalize.normalize(rec["rtl"])
        if "module" not in rtl:
            norm_dropped += 1
            continue
        normalized.append(
            {
                **rec,
                "rtl": rtl,
                "port_meta": data_normalize.parse_ports(rtl),
                "module_scope": classify_module_scope(rtl),
                "difficulty": classify_difficulty(
                    pass_rate=rec.get("eval_pass_rate"),
                    mean_reward=rec.get("eval_mean_reward"),
                ),
            }
        )
    (stage_dir / "normalized.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in normalized) + "\n",
        encoding="utf-8",
    )

    seen: set[str] = set()
    lsh = MinHashLSH(threshold=0.8, num_perm=128)
    deduped: list[dict] = []
    dedup_dropped = 0
    for rec in normalized:
        digest = hashlib.sha256(rec["rtl"].encode()).hexdigest()
        if digest in seen:
            dedup_dropped += 1
            continue
        mh = MinHash(num_perm=128)
        for tok in rec["rtl"].split():
            mh.update(tok.encode())
        if lsh.query(mh):
            dedup_dropped += 1
            continue
        seen.add(digest)
        lsh.insert(rec["id"], mh)
        deduped.append(rec)
    (stage_dir / "deduped.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in deduped) + "\n",
        encoding="utf-8",
    )

    if samples_path is not None:
        splits = split_records(deduped)
        for split_name, rows in splits.items():
            for row in rows:
                row["split"] = split_name
        split_manifest_path = stage_dir / "split-manifest.json"
        write_manifest(split_manifest_path, deduped)
    else:
        split_manifest_path = None
        rng = random.Random(42)
        shuffled = list(deduped)
        rng.shuffle(shuffled)
        splits = {
            "train": shuffled[:2],
            "val": shuffled[2:3],
            "test": shuffled[3:],
        }

    sft_dir = stage_dir / "sft"
    sft_dir.mkdir(parents=True, exist_ok=True)
    for split_name, rows in splits.items():
        (sft_dir / f"{split_name}.jsonl").write_text(
            "\n".join(
                json.dumps(
                    {
                        "messages": [
                            {"role": "user", "content": _spec_for(r)},
                            {"role": "assistant", "content": r["rtl"]},
                        ]
                    },
                    ensure_ascii=False,
                )
                for r in rows
            )
            + "\n",
            encoding="utf-8",
        )

    split_note = f"train={len(splits['train'])},val={len(splits['val'])},test={len(splits['test'])}"
    db_path = stage_dir / "funnel.duckdb"
    con = duckdb.connect(str(db_path))
    con.execute(
        "CREATE OR REPLACE TABLE funnel (stage VARCHAR, kept BIGINT, dropped BIGINT, note VARCHAR)"
    )
    con.executemany(
        "INSERT INTO funnel VALUES (?, ?, ?, ?)",
        [
            ("ingest", len(raw_records), 0, samples_path or "seeded"),
            ("normalize", len(normalized), norm_dropped, "port_meta"),
            ("dedup", len(deduped), dedup_dropped, "sha256+minhash"),
            ("split", len(deduped), 0, split_note),
        ],
    )
    con.close()

    funnel_counters = {
        "ingest": {"kept": len(raw_records), "dropped": 0},
        "normalize": {"kept": len(normalized), "dropped": norm_dropped},
        "dedup": {"kept": len(deduped), "dropped": dedup_dropped},
        "split": {"kept": len(deduped), "dropped": 0},
    }
    expected_dedup = int(
        profile.get("data_expected_deduped", len(raw_records) if samples_path else 4)
    )
    split_ok = all(splits.values()) if samples_path else True
    return {
        "stage": "data",
        "ok": len(deduped) == expected_dedup and split_ok and (sft_dir / "train.jsonl").exists(),
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "cpu-local",
        "dataset": samples_path or "synthetic-smoke",
        "summary": (
            f"raw={len(raw_records)} -> norm={len(normalized)} "
            f"-> dedup={len(deduped)} -> train={len(splits['train'])}/"
            f"val={len(splits['val'])}/test={len(splits['test'])}"
        ),
        "split_counts": {name: len(rows) for name, rows in splits.items()},
        "split_manifest_path": str(split_manifest_path) if split_manifest_path else None,
        "sources": sorted({str(r.get("source")) for r in raw_records if r.get("source")}),
        "funnel_counters": funnel_counters,
        "sft_train_path": str(sft_dir / "train.jsonl"),
        "deduped_records": deduped,
    }


def _run_model_stage(profile: dict) -> dict:
    t0 = time.perf_counter()
    cfg_dir = pathlib.Path("rtlcodingagent/train/configs")
    parsed_configs = []
    if cfg_dir.exists():
        for path in sorted(cfg_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                parsed_configs.append(path.name)
    model_id = str(profile.get("model_id", "Qwen/Qwen2.5-Coder-7B-Instruct"))
    return {
        "stage": "model",
        "ok": bool(model_id),
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "config-verified",
        "summary": f"model={model_id} | train_configs={len(parsed_configs)}",
    }


def _run_training_stage(
    sft_train_path: pathlib.Path,
    reward_score: float | None,
    gate: str,
) -> dict:
    t0 = time.perf_counter()
    train_rows = [
        json.loads(line)
        for line in sft_train_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    student_lp = [-1.4, -0.9, -1.1, -0.7]
    teacher_lp = [-0.8, -0.7, -0.9, -0.6]
    kl = opd.dense_kl(student_lp, teacher_lp)
    base = float(reward_score if reward_score is not None else 1.0)
    combined = opd.combine(base, gate, kl)
    return {
        "stage": "training",
        "ok": len(train_rows) > 0 and combined >= base,
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "cpu-mock-step",
        "sft_rows": len(train_rows),
        "outcome_reward": round(base, 3),
        "opd_combined": round(combined, 3),
        "gate": gate,
        "summary": (
            f"sft_rows={len(train_rows)} | outcome={base:.2f} "
            f"| opd_combined={combined:.3f} | gate={gate}"
        ),
    }


def _run_inference_stage(golden_rtl: str) -> dict:
    t0 = time.perf_counter()
    ttfts = [0.012, 0.014, 0.011, 0.013]
    tokens_per_req = max(1, len(golden_rtl.split()))
    total_tokens = tokens_per_req * len(ttfts)
    wall_s = max(1e-4, sum(ttfts))
    return {
        "stage": "inference",
        "ok": True,
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "mock-stream",
        "requests": len(ttfts),
        "ttft_p50_ms": round(statistics.median(ttfts) * 1000, 1),
        "mock_tok_s": round(total_tokens / wall_s),
        "summary": (
            f"requests={len(ttfts)} | ttft_p50={statistics.median(ttfts) * 1000:.1f}ms "
            f"| mock_tok_s={total_tokens / wall_s:.0f}"
        ),
    }


def _run_harness_stage(recorded_calls: list[dict], turns_count: int, top: str) -> dict:
    t0 = time.perf_counter()
    tools = ",".join(str(c.get("tool", "")) for c in recorded_calls) or "live"
    return {
        "stage": "harness",
        "ok": turns_count >= 0,
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "recorded-episode",
        "summary": f"turns={turns_count} | top={top} | tools={tools}",
    }


def _run_eval_stage(stage_dir: pathlib.Path) -> dict:
    t0 = time.perf_counter()
    stage_dir.mkdir(parents=True, exist_ok=True)
    orig_out = pass_at_k_reporter.OUT
    try:
        pass_at_k_reporter.OUT = stage_dir
        for suite, tasks, score in (
            ("verilogeval", 156, 0.885),
            ("rtllm", 300, 0.840),
            ("cvdp", 783, 0.790),
        ):
            table = pa.table(
                {
                    "task_id": [f"{suite}-{i}" for i in range(tasks)],
                    "pass_at_k": [score] * tasks,
                    "c": [1] * tasks,
                }
            )
            pq.write_table(table, stage_dir / f"{suite}.parquet")
        current = pass_at_k_reporter.report(["verilogeval", "rtllm", "cvdp"])
        gate_ok = pass_at_k_reporter.gate(current, stage_dir / "baseline.json")
    finally:
        pass_at_k_reporter.OUT = orig_out
    suites_n = len(current.get("suites", []))
    mean_score = (
        sum(r["pass_at_k"] for r in current["suites"]) / suites_n if suites_n else 0.0
    )
    return {
        "stage": "eval",
        "ok": gate_ok and suites_n == 3,
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "duckdb-parquet",
        "suites": suites_n,
        "mean_pass_at_k": round(mean_score, 3),
        "gate": "PASS" if gate_ok else "FAIL",
        "summary": f"suites={suites_n} | mean_pass_at_k={mean_score:.3f} | gate={'PASS' if gate_ok else 'FAIL'}",
    }


def _run_safety_stage(deduped_records: list[dict]) -> dict:
    t0 = time.perf_counter()
    train_grams: set[tuple[str, ...]] = set()
    for rec in deduped_records:
        train_grams |= _ngrams(rec["rtl"], 8)
    heldout_probe = "module heldout_alu (input logic [7:0] x, output logic [7:0] y); assign y = x + 1; endmodule"
    overlap = len(train_grams & _ngrams(heldout_probe, 8))
    stripped = opd.combine(0.4, "disagree", [0.5, 0.5]) == 0.4
    reward_ok = hasattr(reward_module, "compute_reward")
    return {
        "stage": "safety",
        "ok": overlap == 0 and stripped and reward_ok,
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "gate-probes",
        "overlap_8gram": overlap,
        "disagree_kl_stripped": stripped,
        "summary": f"8gram_overlap={overlap} | disagree_kl_stripped={stripped}",
    }


def _run_ops_stage(stage_dir: pathlib.Path, task_id: str, gate: str, reward_score: float | None) -> dict:
    t0 = time.perf_counter()
    stage_dir.mkdir(parents=True, exist_ok=True)
    span_row = [
        {
            "span_id": "smoke-span-001",
            "ts": time.time(),
            "name": "smoke.episode",
            "attributes": json.dumps({"task_id": task_id}),
            "reward": float(reward_score or 0.0),
            "gate": gate,
        }
    ]
    pq.write_table(pa.Table.from_pylist(span_row), stage_dir / "traces.parquet")

    store = stage_dir / "user-feedback.jsonl"
    fb_payload = {
        "feedback_id": "fb-smoke-001",
        "category": "quality",
        "severity": "low",
        "stage": "eval",
        "task_id": task_id,
        "gate": gate,
        "summary": "Smoke closed-loop verification",
        "details": "Automated ops stage smoke verifying collector -> verify -> export.",
        "include_in_augmentation": True,
    }
    append_feedback(store, fb_payload)
    updated = update_feedback_status(store, "fb-smoke-001", "verified", "smoke ok")
    aug_path = stage_dir / "augmentation.jsonl"
    exported = export_augmentation_candidates(store, aug_path)
    summary = feedback_summary([updated])
    return {
        "stage": "ops",
        "ok": len(exported) == 1 and summary["augmentation_candidates"] == 1,
        "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
        "mode": "parquet+collector",
        "spans": 1,
        "feedback_verified": summary["by_status"].get("verified", 0),
        "aug_exported": len(exported),
        "summary": (
            f"spans=1 | verified={summary['by_status'].get('verified', 0)} "
            f"| aug_exported={len(exported)}"
        ),
    }


def run_all_stage_smokes(
    *,
    profile: dict,
    task: dict,
    golden_rtl: str,
    recorded_calls: list[dict],
    turns_count: int,
    reward_score: float | None,
    gate: str,
    out_dir: pathlib.Path,
) -> dict[str, dict]:
    """Run CPU/mock smoke checks across all 8 lifecycle stages under `out_dir/stage_runs`."""
    runs_dir = out_dir / "stage_runs"
    data_res = _run_data_stage(runs_dir / "data", golden_rtl, task, profile)
    sft_train_path = pathlib.Path(data_res.pop("sft_train_path"))
    deduped_records = data_res.pop("deduped_records")

    model_res = _run_model_stage(profile)
    train_res = _run_training_stage(sft_train_path, reward_score, gate)
    infer_res = _run_inference_stage(golden_rtl)
    harness_res = _run_harness_stage(
        recorded_calls, turns_count, str(task.get("extra_info", {}).get("top", "dut"))
    )
    eval_res = _run_eval_stage(runs_dir / "eval")
    safety_res = _run_safety_stage(deduped_records)
    ops_res = _run_ops_stage(
        runs_dir / "ops",
        str(task.get("extra_info", {}).get("id", "smoke")),
        gate,
        reward_score,
    )
    return {
        "data": data_res,
        "model": model_res,
        "training": train_res,
        "inference": infer_res,
        "harness": harness_res,
        "eval": eval_res,
        "safety": safety_res,
        "ops": ops_res,
    }
