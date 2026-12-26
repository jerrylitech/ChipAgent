"""Actual local run snapshots for the lifecycle dashboard tabs.

Every section reads the files produced by the offline data pipeline, the local
smoke/OPSD runs and repository configs. Missing artifacts are rendered as an
explicit "not run yet" state instead of raising.
"""

from __future__ import annotations

import collections
import json
import os
import pathlib
import re
from datetime import UTC, datetime

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _count_lines(path: pathlib.Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for line in path.open(encoding="utf-8") if line.strip())


def _read_json(path: pathlib.Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_jsonl(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.open(encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def _parquet_rows(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        import pyarrow.parquet as pq

        return pq.read_table(path).to_pylist()
    except Exception:  # noqa: BLE001 - fall back to JSONL when pyarrow cannot read the file
        return []


def _table(columns: list[dict], rows: list[dict]) -> dict:
    return {"columns": columns, "rows": rows}


def _col(key: str, label_en: str, label_zh: str, cell_format: str = "text") -> dict:
    return {"key": key, "label_en": label_en, "label_zh": label_zh, "format": cell_format}


def _int(value: object) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return 0


def _frac(part: int, total: int) -> str:
    if total <= 0:
        return "0.0%"
    return f"{100.0 * part / total:.1f}%"


def _bin_counts(values: list[int], edges: list[int], unit: str) -> list[dict]:
    bins = []
    lower = 0
    for edge in edges:
        bins.append(
            {
                "label": f"{lower}-{edge}{unit}",
                "count": sum(1 for v in values if lower <= v < edge),
            }
        )
        lower = edge
    bins.append({"label": f">={lower}{unit}", "count": sum(1 for v in values if v >= lower)})
    return bins


def _fmt_num(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}"


def _read_text(path: pathlib.Path) -> str:
    if not path.exists():
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _shell_default(text: str, name: str) -> str:
    match = re.search(rf"\$\{{{name}:-([^}}]+)\}}", text)
    return match.group(1) if match else "-"


def _py_default(text: str, name: str) -> str:
    match = re.search(rf'os\.environ\.get\("{name}",\s*"([^"]*)"\)', text)
    return match.group(1) if match else "-"


def build_actual_data_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read the local offline data artifacts into render-ready tables and KPIs."""
    base = pathlib.Path(root) if root is not None else ROOT
    art = base / "artifacts"
    raw = _count_lines(art / "raw.jsonl")
    normalized = _count_lines(art / "normalized.jsonl")
    deduped = _count_lines(art / "deduped.jsonl")
    annotated = _count_lines(art / "annotated.jsonl")
    aligned = _count_lines(art / "aligned.jsonl")
    verified_rows = _read_jsonl(art / "verified.jsonl")
    verified = len(verified_rows)

    sft_counts = {
        split: _count_lines(art / "sft" / f"{split}.jsonl") for split in ("train", "val", "test")
    }
    sft_train_set = _count_lines(art / "sft" / "train_set.jsonl")
    trajectories = _count_lines(art / "sft" / "trajectories" / "train.jsonl")
    traj_stats = _read_json(art / "sft" / "trajectory_stats.json")
    sample_total = sum(_int(v.get("samples", 0)) for v in traj_stats.values())
    pass_total = sum(_int(v.get("passes", 0)) for v in traj_stats.values())
    difficulties = {"easy": 0, "medium": 0, "hard": 0}
    for stats in traj_stats.values():
        name = str(stats.get("difficulty", ""))
        if name in difficulties:
            difficulties[name] += 1

    rl_counts: dict[str, int] = {}
    for split in ("train", "val", "test"):
        rows = _parquet_rows(art / "rl" / f"{split}.parquet")
        rl_counts[split] = len(rows) if rows else _count_lines(art / "rl" / f"{split}.swift.jsonl")
    rl_total = sum(rl_counts.values())

    manifest = _read_json(art / "splits" / "manifest.json")
    assignments = manifest.get("assignments", {})
    task_ids = manifest.get("task_ids", {})
    split_lookup: dict[str, str] = {}
    for task_id, group in task_ids.items():
        info = assignments.get(group, {})
        if isinstance(info, dict) and info.get("split"):
            split_lookup[str(task_id)] = str(info["split"])

    scopes: dict[str, int] = {}
    coverage_values: list[float] = []
    mutation_values: list[float] = []
    spec_lengths: list[int] = []
    rtl_lengths: list[int] = []
    sample_rows = []
    browser_samples = []
    annotated_rows = _read_jsonl(art / "annotated.jsonl")
    aligned_rows = _read_jsonl(art / "aligned.jsonl")
    align_lookup = {str(row.get("id", "")): bool(row.get("align_ok")) for row in aligned_rows}
    for row in verified_rows[:16]:
        scope = str(row.get("module_scope") or "unknown")
        scopes[scope] = scopes.get(scope, 0) + 1
        quality = row.get("tb_quality") or {}
        coverage = quality.get("coverage_score")
        mutation = (quality.get("mutation") or {}).get("score")
        if isinstance(coverage, (int, float)):
            coverage_values.append(float(coverage))
        if isinstance(mutation, (int, float)):
            mutation_values.append(float(mutation))
        task_id = str(row.get("id", ""))
        spec_len = len(str(row.get("spec", "")))
        rtl_len = len(str(row.get("rtl", "")))
        spec_lengths.append(spec_len)
        rtl_lengths.append(rtl_len)
        split = split_lookup.get(task_id, "unassigned")
        coverage_text = f"{float(coverage):.2f}" if isinstance(coverage, (int, float)) else "-"
        mutation_text = f"{float(mutation):.2f}" if isinstance(mutation, (int, float)) else "-"
        sample = {
            "id": task_id,
            "module": str(row.get("module", "")),
            "scope": scope,
            "split": split,
            "coverage": coverage_text,
            "mutation": mutation_text,
            "spec_chars": f"{spec_len:,}",
            "rtl_chars": f"{rtl_len:,}",
        }
        sample_rows.append(sample)
        browser_samples.append(
            {
                "sample_id": task_id,
                "facets": {
                    "scope": scope,
                    "split": split,
                    "tb_kind": str(row.get("tb_kind") or "unknown"),
                },
                "cells": sample,
                "details": [
                    {
                        "label_en": "Task ID",
                        "label_zh": "任务 ID",
                        "value": task_id,
                    },
                    {
                        "label_en": "Source",
                        "label_zh": "来源",
                        "value": str(row.get("source", "")),
                    },
                    {
                        "label_en": "Module",
                        "label_zh": "模块",
                        "value": sample["module"],
                    },
                    {
                        "label_en": "Scope",
                        "label_zh": "范围",
                        "value": scope,
                    },
                    {
                        "label_en": "Split",
                        "label_zh": "切分",
                        "value": split,
                    },
                    {
                        "label_en": "Spec status",
                        "label_zh": "规格状态",
                        "value": str(row.get("spec_status", "")),
                    },
                    {
                        "label_en": "Difficulty",
                        "label_zh": "难度",
                        "value": str(row.get("difficulty", "")),
                    },
                    {
                        "label_en": "Testbench kind",
                        "label_zh": "测试平台类型",
                        "value": str(row.get("tb_kind", "")),
                    },
                    {
                        "label_en": "Coverage score",
                        "label_zh": "覆盖率分数",
                        "value": coverage_text,
                    },
                    {
                        "label_en": "Mutation score",
                        "label_zh": "变异分数",
                        "value": mutation_text,
                    },
                    {
                        "label_en": "Spec chars",
                        "label_zh": "规格字符",
                        "value": sample["spec_chars"],
                    },
                    {
                        "label_en": "Design code chars",
                        "label_zh": "设计代码 字符",
                        "value": sample["rtl_chars"],
                    },
                    {
                        "label_en": "License",
                        "label_zh": "许可证",
                        "value": str(row.get("license", "")),
                    },
                    {
                        "label_en": "Design code",
                        "label_zh": "设计代码",
                        "value": str(row.get("rtl", "")),
                    },
                    {
                        "label_en": "Spec",
                        "label_zh": "规格",
                        "value": str(row.get("spec", "")),
                    },
                    {
                        "label_en": "Test code",
                        "label_zh": "测试代码",
                        "value": str(row.get("tb", "")),
                    },
                ],
            }
        )

    tool_turn_counts: dict[int, int] = {}
    for stats in traj_stats.values():
        turns = _int(stats.get("tool_turns", 0))
        tool_turn_counts[turns] = tool_turn_counts.get(turns, 0) + 1

    split_total = sum(sft_counts.values())
    avg_coverage = sum(coverage_values) / len(coverage_values) if coverage_values else 0.0
    avg_mutation = sum(mutation_values) / len(mutation_values) if mutation_values else 0.0

    kpis = [
        {
            "label_en": "Local verified corpus",
            "label_zh": "本地验证语料",
            "value": str(verified),
            "unit": "tasks",
            "sub_en": f"{scopes.get('single-module', 0)} single-module | {scopes.get('multi-module', 0)} multi-module",
            "sub_zh": f"{scopes.get('single-module', 0)} 单模块 | {scopes.get('multi-module', 0)} 多模块",
            "status": "ok" if verified else "warn",
        },
        {
            "label_en": "Local splits",
            "label_zh": "本地切分",
            "value": f"{sft_counts['train']} / {sft_counts['val']} / {sft_counts['test']}",
            "unit": "",
            "sub_en": "train / val / test | seed 42",
            "sub_zh": "训练 / 验证 / 测试 | seed 42",
            "status": "info",
        },
        {
            "label_en": "SFT train set",
            "label_zh": "SFT 训练集",
            "value": str(sft_train_set),
            "unit": "rows",
            "sub_en": f"{sft_counts['train']} plain + {trajectories} rejection-sampled trajectories",
            "sub_zh": f"{sft_counts['train']} 条 plain + {trajectories} 条拒绝采样轨迹",
            "status": "ok" if sft_train_set else "warn",
        },
        {
            "label_en": "Rejection sampling",
            "label_zh": "拒绝采样",
            "value": f"{pass_total} / {sample_total}",
            "unit": "",
            "sub_en": (
                f"G=2 | easy {difficulties['easy']} | medium {difficulties['medium']} "
                f"| hard {difficulties['hard']}"
            ),
            "sub_zh": (
                f"G=2 | 简单 {difficulties['easy']} | 中等 {difficulties['medium']} "
                f"| 困难 {difficulties['hard']}"
            ),
            "status": "ok" if pass_total else "warn",
        },
        {
            "label_en": "RL task pool",
            "label_zh": "RL 任务池",
            "value": str(rl_total),
            "unit": "rows",
            "sub_en": (
                f"{rl_counts['train']} train | {rl_counts['val']} val | {rl_counts['test']} test "
                "| parquet + ms-swift JSONL"
            ),
            "sub_zh": (
                f"{rl_counts['train']} 训练 | {rl_counts['val']} 验证 | {rl_counts['test']} 测试 "
                "| parquet + ms-swift JSONL"
            ),
            "status": "ok" if rl_total else "warn",
        },
        {
            "label_en": "Testbench reliability",
            "label_zh": "测试平台可靠性",
            "value": f"coverage {avg_coverage:.2f}",
            "unit": "",
            "sub_en": f"mean mutation score {avg_mutation:.2f} | gates >= 0.50",
            "sub_zh": f"平均变异分数 {avg_mutation:.2f} | 门禁 >= 0.50",
            "status": "ok" if coverage_values and avg_coverage >= 0.5 else "warn",
        },
    ]

    stages = _table(
        [
            _col("stage", "stage", "阶段", "bilingual"),
            _col("input", "input", "输入"),
            _col("output", "output", "输出"),
            _col("dropped", "dropped", "丢弃"),
            _col("note", "note", "说明"),
        ],
        [
            {
                "stage_en": "ingest",
                "stage_zh": "入库",
                "input": f"{raw:,}",
                "output": f"{raw:,}",
                "dropped": "0",
                "note": _frac(raw, raw),
            },
            {
                "stage_en": "normalize",
                "stage_zh": "规范化",
                "input": f"{raw:,}",
                "output": f"{normalized:,}",
                "dropped": f"{max(0, raw - normalized):,}",
                "note": _frac(normalized, raw),
            },
            {
                "stage_en": "deduplicate",
                "stage_zh": "去重",
                "input": f"{normalized:,}",
                "output": f"{deduped:,}",
                "dropped": f"{max(0, normalized - deduped):,}",
                "note": _frac(deduped, normalized),
            },
            {
                "stage_en": "annotate",
                "stage_zh": "标注",
                "input": f"{deduped:,}",
                "output": f"{annotated:,}",
                "dropped": f"{max(0, deduped - annotated):,}",
                "note": _frac(annotated, deduped),
            },
            {
                "stage_en": "align_ports",
                "stage_zh": "端口对齐",
                "input": f"{annotated:,}",
                "output": f"{aligned:,}",
                "dropped": f"{max(0, annotated - aligned):,}",
                "note": _frac(aligned, annotated),
            },
            {
                "stage_en": "verify_dual_sim",
                "stage_zh": "双仿真验证",
                "input": f"{aligned:,}",
                "output": f"{verified:,}",
                "dropped": f"{max(0, aligned - verified):,}",
                "note": "Icarus + Verilator",
            },
            {
                "stage_en": "split",
                "stage_zh": "切分",
                "input": f"{verified:,}",
                "output": f"{split_total:,}",
                "dropped": f"{max(0, verified - split_total):,}",
                "note": (
                    f"train {sft_counts['train']} | val {sft_counts['val']} | test {sft_counts['test']}"
                ),
            },
        ],
    )

    splits = _table(
        [
            _col("split", "split", "切分"),
            _col("sft", "SFT rows", "SFT 行数"),
            _col("rl", "RL rows", "RL 行数"),
            _col("note", "note", "说明"),
        ],
        [
            {
                "split": split,
                "sft": f"{sft_counts[split]:,}",
                "rl": f"{rl_counts[split]:,}",
                "note": "plain SFT view" if split != "train" else "plain + trajectories",
            }
            for split in ("train", "val", "test")
        ],
    )

    samples = _table(
        [
            _col("id", "task", "任务"),
            _col("module", "module", "模块"),
            _col("scope", "scope", "范围"),
            _col("split", "split", "切分"),
            _col("coverage", "coverage", "覆盖率"),
            _col("mutation", "mutation", "变异分数"),
            _col("spec_chars", "spec chars", "规格字符"),
            _col("rtl_chars", "Design code chars", "设计代码 字符"),
        ],
        sample_rows,
    )

    profile_charts = [
        {
            "title_en": "Module scope (verified corpus)",
            "title_zh": "模块范围（已验证语料）",
            "bins": [
                {"label": "single-module", "count": scopes.get("single-module", 0)},
                {"label": "multi-module", "count": scopes.get("multi-module", 0)},
            ],
            "color": "#0969da",
        },
        {
            "title_en": "Spec length distribution (chars)",
            "title_zh": "规格长度分布（字符）",
            "bins": _bin_counts(spec_lengths, [400, 600, 800, 1000], " chars"),
            "color": "#1a7f37",
        },
        {
            "title_en": "Design code length distribution (chars)",
            "title_zh": "设计代码长度分布（字符）",
            "bins": _bin_counts(rtl_lengths, [200, 300, 400, 500], " chars"),
            "color": "#8250df",
        },
        {
            "title_en": "Rejection-sampling difficulty (train)",
            "title_zh": "拒绝采样难度（训练集）",
            "bins": [
                {"label": "easy", "count": difficulties["easy"]},
                {"label": "medium", "count": difficulties["medium"]},
                {"label": "hard", "count": difficulties["hard"]},
            ],
            "color": "#bf8700",
        },
        {
            "title_en": "Tool turns per train task",
            "title_zh": "每个训练任务的工具轮数",
            "bins": [
                {"label": f"{turns} turns", "count": count}
                for turns, count in sorted(tool_turn_counts.items())
            ],
            "color": "#cf222e",
        },
    ]

    dataset = {
        "title_en": "Verified corpus (this local run)",
        "title_zh": "已验证语料（本轮本地运行）",
        "columns": [
            _col("id", "task", "任务", "id"),
            _col("module", "module", "模块", "code"),
            _col("scope", "scope", "范围", "pill"),
            _col("split", "split", "切分", "pill"),
            _col("coverage", "coverage", "覆盖率", "num"),
            _col("mutation", "mutation", "变异分数", "num"),
            _col("spec_chars", "spec chars", "规格字符", "num"),
            _col("rtl_chars", "Design code chars", "设计代码 字符", "num"),
        ],
        "filters": [
            {
                "key": "scope",
                "label_en": "Scope",
                "label_zh": "范围",
                "options": [
                    {"value": "single-module", "label_en": "single-module", "label_zh": "单模块"},
                    {"value": "multi-module", "label_en": "multi-module", "label_zh": "多模块"},
                ],
            },
            {
                "key": "split",
                "label_en": "Split",
                "label_zh": "切分",
                "options": [
                    {"value": "train", "label_en": "train", "label_zh": "训练"},
                    {"value": "val", "label_en": "val", "label_zh": "验证"},
                    {"value": "test", "label_en": "test", "label_zh": "测试"},
                ],
            },
            {
                "key": "tb_kind",
                "label_en": "Testbench",
                "label_zh": "测试平台",
                "options": [{"value": "cocotb", "label_en": "cocotb", "label_zh": "cocotb"}],
            },
        ],
        "samples": browser_samples,
        "empty_text_en": "No verified rows in artifacts/verified.jsonl",
        "empty_text_zh": "artifacts/verified.jsonl 中没有验证行",
    }

    mix_rows = [
        {
            "artifact": "artifacts/sft/train.jsonl",
            "rows": f"{sft_counts['train']:,}",
            "note": "plain SFT view",
        },
        {
            "artifact": "artifacts/sft/val.jsonl",
            "rows": f"{sft_counts['val']:,}",
            "note": "plain SFT validation view",
        },
        {
            "artifact": "artifacts/sft/test.jsonl",
            "rows": f"{sft_counts['test']:,}",
            "note": "plain SFT test view",
        },
        {
            "artifact": "artifacts/sft/trajectories/train.jsonl",
            "rows": f"{trajectories:,}",
            "note": "rejection-sampled trajectories",
        },
        {
            "artifact": "artifacts/sft/train_set.jsonl",
            "rows": f"{sft_train_set:,}",
            "note": "plain + trajectory view",
        },
        {
            "artifact": "artifacts/rl/train.parquet",
            "rows": f"{rl_counts['train']:,}",
            "note": "RL task pool train",
        },
        {
            "artifact": "artifacts/rl/val.parquet",
            "rows": f"{rl_counts['val']:,}",
            "note": "RL task pool val",
        },
        {
            "artifact": "artifacts/rl/test.parquet",
            "rows": f"{rl_counts['test']:,}",
            "note": "RL task pool test",
        },
    ]
    mix = _table(
        [
            _col("artifact", "artifact", "产物"),
            _col("rows", "rows", "行数", "num"),
            _col("note", "note", "说明"),
        ],
        mix_rows,
    )

    spec_status_counts = collections.Counter(
        str(row.get("spec_status", "")) for row in annotated_rows
    )
    aligned_ok = sum(1 for row in aligned_rows if bool(row.get("align_ok")))
    port_fields = sum(
        len(row.get("port_meta") or [])
        for row in annotated_rows
        if isinstance(row.get("port_meta"), (list, dict))
    )
    annotation_rows = []
    for row in annotated_rows:
        task_id = str(row.get("id", ""))
        port_meta = row.get("port_meta")
        port_count = len(port_meta) if isinstance(port_meta, (list, dict)) else 0
        annotation_rows.append(
            {
                "id": task_id,
                "module": str(row.get("module", "")),
                "scope": str(row.get("module_scope", "")),
                "spec_status": str(row.get("spec_status", "")),
                "difficulty": str(row.get("difficulty", "")),
                "ports": str(port_count),
                "align_ok": "true" if align_lookup.get(task_id, False) else "false",
                "split": split_lookup.get(task_id, "unassigned"),
            }
        )
    annotation = {
        "available": bool(annotated_rows),
        "kpis": [
            {
                "label_en": "Annotated tasks",
                "label_zh": "已标注任务",
                "value": str(len(annotated_rows)),
                "unit": "tasks",
                "sub_en": f"from {deduped} deduplicated rows",
                "sub_zh": f"来自 {deduped} 条去重行",
                "status": "ok" if annotated_rows else "warn",
            },
            {
                "label_en": "Spec status",
                "label_zh": "规格状态",
                "value": ", ".join(f"{k} {v}" for k, v in sorted(spec_status_counts.items()))
                or "-",
                "unit": "",
                "sub_en": "annotated rows",
                "sub_zh": "已标注行",
                "status": "info",
            },
            {
                "label_en": "Port alignment",
                "label_zh": "端口对齐",
                "value": f"{aligned_ok} / {len(aligned_rows)}",
                "unit": "",
                "sub_en": "alignment passed",
                "sub_zh": "对齐通过",
                "status": "ok" if aligned_ok else "warn",
            },
            {
                "label_en": "Port metadata fields",
                "label_zh": "端口元数据字段",
                "value": str(port_fields),
                "unit": "",
                "sub_en": "declared ports across annotated tasks",
                "sub_zh": "已标注任务的声明端口总数",
                "status": "info",
            },
        ],
        "tasks": _table(
            [
                _col("id", "task", "任务"),
                _col("module", "module", "模块"),
                _col("scope", "scope", "范围"),
                _col("spec_status", "spec status", "规格状态"),
                _col("difficulty", "difficulty", "难度"),
                _col("ports", "ports", "端口数", "num"),
                _col("align_ok", "align ok", "对齐通过"),
                _col("split", "split", "切分"),
            ],
            annotation_rows,
        ),
    }

    return {
        "available": verified > 0,
        "kpis": kpis,
        "stages": stages,
        "splits": splits,
        "samples": samples,
        "dataset_browser": dataset,
        "profile_charts": profile_charts,
        "mix": mix,
        "annotation": annotation,
    }


def _package_version(name: str) -> str:
    try:
        from importlib.metadata import version
    except ImportError:
        return "not installed"
    try:
        return version(name)
    except Exception:  # noqa: BLE001 - package metadata is optional
        return "not installed"


def _config_scale(cfg: dict) -> str:
    trainer = cfg.get("trainer") or {}
    if trainer.get("nnodes") and trainer.get("n_gpus_per_node"):
        return f"{trainer['nnodes']} nodes x {trainer['n_gpus_per_node']} GPUs"
    resources = (cfg.get("training") or {}).get("resources") or {}
    if resources.get("mtu_spec_code"):
        return f"{resources.get('mtu_spec_code')} | capacity {resources.get('mtu_capacity')}"
    return "-"


def _config_lr(cfg: dict) -> str:
    train_cfg = cfg.get("train") or {}
    if train_cfg.get("lr") is not None:
        return str(train_cfg["lr"])
    actor_cfg = ((cfg.get("actor_rollout_ref") or {}).get("actor") or {}).get("optim") or {}
    if actor_cfg.get("lr") is not None:
        return str(actor_cfg["lr"])
    hyper = (cfg.get("training") or {}).get("hyper_parameters") or {}
    if hyper.get("learning_rate") is not None:
        return str(hyper["learning_rate"])
    return "-"


def _config_model(cfg: dict) -> str:
    model_cfg = cfg.get("model") or {}
    value = model_cfg.get("path") or model_cfg.get("name")
    if value:
        return str(value)
    path = ((cfg.get("actor_rollout_ref") or {}).get("model") or {}).get("path")
    return str(path) if path else "-"


def build_actual_training_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read the local OPSD report, training configs and provider readiness."""
    base = pathlib.Path(root) if root is not None else ROOT
    art = base / "artifacts"
    config_dir = base / "rtlcodingagent" / "train" / "configs"
    report_path = art / "opd" / "local" / "opsd_report.json"
    report = _read_json(report_path)
    bailian_key_set = bool(os.environ.get("DASHSCOPE_API_KEY"))
    pytrio_key_set = bool(os.environ.get("PYTRIO_API_KEY"))

    sft_cfg = _load_yaml(config_dir / "sft.yaml")
    grpo_cfg = _load_yaml(config_dir / "grpo.yaml")
    grpo_pro_cfg = _load_yaml(config_dir / "grpo_pro.yaml")
    dapo_cfg = _load_yaml(config_dir / "dapo.yaml")
    bailian_cfg = _load_yaml(config_dir / "bailian_opd.yaml")
    sft_train_rows = _count_lines(art / "sft" / "train_set.jsonl")
    sft_val_rows = _count_lines(art / "sft" / "val.jsonl")
    rl_train_rows = len(_parquet_rows(art / "rl" / "train.parquet"))
    rl_val_rows = len(_parquet_rows(art / "rl" / "val.parquet"))
    swift_train_rows = _count_lines(art / "rl" / "train.swift.jsonl")

    sft_rows = [
        {
            "method": "verl fsdp_sft_trainer",
            "config": "rtlcodingagent/train/configs/sft.yaml",
            "model": _config_model(sft_cfg),
            "data": (
                f"artifacts/sft/train_set.jsonl ({sft_train_rows} rows) | "
                f"val.jsonl ({sft_val_rows} rows)"
            ),
            "lr": _config_lr(sft_cfg),
            "scale": _config_scale(sft_cfg),
            "status": "configured" if sft_cfg else "missing",
        },
        {
            "method": "ms-swift ZeRO-3",
            "config": "rtlcodingagent/train/swift_sft.sh",
            "model": "XiaomiMiMo/MiMo-V2.6-Pro",
            "data": (
                f"artifacts/sft/train_set.jsonl ({sft_train_rows} rows) | "
                f"val.jsonl ({sft_val_rows} rows)"
            ),
            "lr": "1.0e-5",
            "scale": "8 nodes x 8 GPUs",
            "status": "configured" if (config_dir / "zero3.json").exists() else "missing",
        },
    ]
    sft = _table(
        [
            _col("method", "method", "方法"),
            _col("config", "config", "配置", "code"),
            _col("model", "model", "模型", "code"),
            _col("data", "data", "数据", "code"),
            _col("lr", "lr", "学习率"),
            _col("scale", "scale", "规模"),
            _col("status", "status", "状态"),
        ],
        sft_rows,
    )

    rl_rows = []
    for method, cfg, config_name in (
        ("GRPO", grpo_cfg, "grpo.yaml"),
        ("GRPO Pro", grpo_pro_cfg, "grpo_pro.yaml"),
        ("DAPO", dapo_cfg, "dapo.yaml"),
    ):
        rl_rows.append(
            {
                "method": method,
                "config": f"rtlcodingagent/train/configs/{config_name}",
                "model": _config_model(cfg),
                "data": (
                    f"artifacts/rl/train.parquet ({rl_train_rows} rows) | "
                    f"val.parquet ({rl_val_rows} rows)"
                ),
                "lr": _config_lr(cfg),
                "scale": _config_scale(cfg),
                "status": "configured" if cfg else "missing",
            }
        )
    rl = _table(
        [
            _col("method", "method", "方法"),
            _col("config", "config", "配置", "code"),
            _col("model", "model", "模型", "code"),
            _col("data", "data", "数据", "code"),
            _col("lr", "lr", "学习率"),
            _col("scale", "scale", "规模"),
            _col("status", "status", "状态"),
        ],
        rl_rows,
    )

    student_model = str((bailian_cfg.get("model") or {}).get("name") or "-")
    teacher_model = str(bailian_cfg.get("teacher_model") or "-")
    opd_cloud = _table(
        [
            _col("provider", "provider", "提供方"),
            _col("config", "config", "配置", "code"),
            _col("model", "model", "模型", "code"),
            _col("data", "data", "数据", "code"),
            _col("status", "status", "状态"),
            _col("detail", "detail", "详情"),
        ],
        [
            {
                "provider": "PyTRIO",
                "config": "rtlcodingagent/train/on_policy_distillation.py",
                "model": "same-family student / teacher pair",
                "data": f"artifacts/rl/train.parquet ({rl_train_rows} rows)",
                "status": "credential set" if pytrio_key_set else "login pending",
                "detail": (
                    f"pytrio {_package_version('pytrio')} | "
                    f"swanlab {_package_version('swanlab')} | adapter pending"
                ),
            },
            {
                "provider": "Alibaba Cloud Bailian",
                "config": "rtlcodingagent/train/configs/bailian_opd.yaml",
                "model": f"{student_model} <- {teacher_model}",
                "data": f"artifacts/rl/train.swift.jsonl ({swift_train_rows} rows)",
                "status": "plan ready" if bailian_cfg else "missing",
                "detail": (
                    f"DASHSCOPE_API_KEY {'set' if bailian_key_set else 'not set'} | "
                    "make bailian-opd-plan | pg_opd_lora"
                ),
            },
        ],
    )

    artifact_rows = [
        {
            "artifact": "artifacts/sft/train_set.jsonl",
            "rows": f"{sft_train_rows:,}",
            "note": "SFT training view",
        },
        {
            "artifact": "artifacts/sft/trajectories/train.jsonl",
            "rows": f"{_count_lines(art / 'sft' / 'trajectories' / 'train.jsonl'):,}",
            "note": "rejection-sampled trajectories",
        },
        {
            "artifact": "artifacts/rl/train.parquet",
            "rows": f"{rl_train_rows:,}",
            "note": "RL task pool train",
        },
        {
            "artifact": "artifacts/sft/val.jsonl",
            "rows": f"{sft_val_rows:,}",
            "note": "SFT validation view",
        },
        {
            "artifact": "artifacts/rl/val.parquet",
            "rows": f"{rl_val_rows:,}",
            "note": "RL task pool val",
        },
    ]
    artifacts = _table(
        [
            _col("artifact", "artifact", "产物", "code"),
            _col("rows", "rows", "行数", "num"),
            _col("note", "note", "说明"),
        ],
        artifact_rows,
    )
    rows = [
        {
            "label_en": "Local model",
            "label_zh": "本地模型",
            "value": str(report.get("model", "")),
        },
        {
            "label_en": "OPSD steps",
            "label_zh": "OPSD 步数",
            "value": f"{report.get('steps', 0)} step(s) | {report.get('tasks', 0)} task(s)",
        },
        {
            "label_en": "KL coefficient",
            "label_zh": "KL 系数",
            "value": str(report.get("kl_coef", "")),
        },
        {
            "label_en": "LoRA adapter",
            "label_zh": "LoRA 适配器",
            "value": str(report.get("adapter_path", "")),
        },
    ]
    if not report:
        return {
            "available": False,
            "kpis": [
                {
                    "label_en": "Local OPSD",
                    "label_zh": "本地 OPSD",
                    "value": "not run",
                    "unit": "",
                    "sub_en": "make train-opsd-local | cached 7B 4bit MLX model",
                    "sub_zh": "make train-opsd-local | 缓存 7B 4bit MLX 模型",
                    "status": "warn",
                }
            ],
            "rows": rows,
            "steps": None,
            "artifacts": artifacts,
            "sft": sft,
            "opd_cloud": opd_cloud,
            "rl": rl,
        }

    metrics = report.get("metrics") or []
    step_rows = []
    for index, item in enumerate(metrics, 1):
        step_rows.append(
            {
                "step": str(item.get("step", index)),
                "task": str(item.get("task_id", "")),
                "tokens": str(item.get("completion_tokens", "")),
                "reverse_kl": _fmt_float(item.get("mean_reverse_kl")),
                "advantage": _fmt_float(item.get("advantage_mean")),
                "loss": _fmt_float(item.get("loss")),
                "wall": _fmt_float(item.get("wall_s")),
                "peak": _fmt_float(item.get("peak_memory_gb")),
            }
        )
    steps = _table(
        [
            _col("step", "step", "步"),
            _col("task", "task", "任务"),
            _col("tokens", "completion tokens", "completion tokens"),
            _col("reverse_kl", "mean reverse KL", "平均反向 KL"),
            _col("advantage", "advantage mean", "advantage 均值"),
            _col("loss", "loss", "loss"),
            _col("wall", "wall s", "耗时 s"),
            _col("peak", "peak GB", "峰值 GB"),
        ],
        step_rows,
    )
    ok = bool(report.get("ok"))
    kpis = [
        {
            "label_en": "Local OPSD",
            "label_zh": "本地 OPSD",
            "value": "passed" if ok else "failed",
            "unit": "",
            "sub_en": f"{report.get('steps', 0)} step(s) | {report.get('tasks', 0)} task(s)",
            "sub_zh": f"{report.get('steps', 0)} 步 | {report.get('tasks', 0)} 任务",
            "status": "ok" if ok else "warn",
        },
        {
            "label_en": "Mean reverse KL",
            "label_zh": "平均反向 KL",
            "value": _fmt_float(report.get("mean_reverse_kl")),
            "unit": "",
            "sub_en": "student - privileged teacher",
            "sub_zh": "学生 - 特权教师",
            "status": "info",
        },
        {
            "label_en": "Completion tokens",
            "label_zh": "Completion tokens",
            "value": str(report.get("completion_tokens", 0)),
            "unit": "",
            "sub_en": f"peak memory {_fmt_float(report.get('peak_memory_gb'))} GB",
            "sub_zh": f"峰值显存 {_fmt_float(report.get('peak_memory_gb'))} GB",
            "status": "info",
        },
        {
            "label_en": "Wall time",
            "label_zh": "耗时",
            "value": _fmt_float(report.get("wall_s")),
            "unit": "s",
            "sub_en": "local Apple GPU unified memory",
            "sub_zh": "本地 Apple GPU 统一内存",
            "status": "info",
        },
    ]
    return {
        "available": True,
        "kpis": kpis,
        "rows": rows,
        "steps": steps,
        "artifacts": artifacts,
        "sft": sft,
        "opd_cloud": opd_cloud,
        "rl": rl,
    }


def _fmt_float(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.4f}"
    return "-"


def build_actual_model_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read training configs, local OPSD adapter status and the smoke model stage."""
    base = pathlib.Path(root) if root is not None else ROOT
    config_dir = base / "rtlcodingagent" / "train" / "configs"
    config_rows = []
    for path in sorted(config_dir.glob("*.yaml")):
        try:
            cfg = yaml.safe_load(_read_text(path)) or {}
        except yaml.YAMLError:
            cfg = {}
        if not isinstance(cfg, dict):
            cfg = {}
        model_cfg = cfg.get("model") or {}
        model_name = model_cfg.get("path") or model_cfg.get("name") or "-"
        teacher = cfg.get("teacher_model") or "-"
        data_cfg = cfg.get("data") or {}
        dataset = data_cfg.get("train_files") or "-"
        if dataset == "-" and isinstance(cfg.get("datasets"), list) and cfg["datasets"]:
            first = cfg["datasets"][0] or {}
            dataset = first.get("file_name") or "-"
        train_cfg = cfg.get("train") or {}
        actor_cfg = cfg.get("actor_rollout_ref") or {}
        lr = train_cfg.get("lr")
        if lr is None:
            lr = ((actor_cfg.get("actor") or {}).get("optim") or {}).get("lr")
        if lr is None:
            lr = ((cfg.get("training") or {}).get("hyper_parameters") or {}).get("learning_rate")
        trainer = cfg.get("trainer") or {}
        resources = (cfg.get("training") or {}).get("resources") or {}
        if trainer.get("nnodes") and trainer.get("n_gpus_per_node"):
            scale = f"{trainer['nnodes']} nodes x {trainer['n_gpus_per_node']} GPUs"
        elif resources.get("mtu_spec_code"):
            scale = f"{resources.get('mtu_spec_code')} | capacity {resources.get('mtu_capacity')}"
        else:
            scale = "-"
        config_text = _read_text(path)
        config_rows.append(
            {
                "config": str(path.relative_to(base)),
                "model": str(model_name),
                "teacher": str(teacher),
                "data": str(dataset),
                "lr": str(lr) if lr is not None else "-",
                "scale": scale,
                "Original config": config_text,
            }
        )

    report = _read_json(base / "artifacts" / "opd" / "local" / "opsd_report.json")
    stage = (
        _read_json(base / "artifacts" / "smoke" / "smoke-report.json").get("stage_smokes") or {}
    ).get("model") or {}
    bailian_key_set = bool(os.environ.get("DASHSCOPE_API_KEY"))
    student_model = "-"
    teacher_model = "-"
    for path in sorted(config_dir.glob("bailian*.yaml")):
        try:
            cfg = yaml.safe_load(_read_text(path)) or {}
        except yaml.YAMLError:
            cfg = {}
        if isinstance(cfg, dict):
            student_model = str((cfg.get("model") or {}).get("name") or "-")
            teacher_model = str(cfg.get("teacher_model") or "-")
            break
    adapter_exists = (
        bool(report.get("adapter_path")) and (base / str(report.get("adapter_path"))).exists()
    )
    kpis = [
        {
            "label_en": "Model stage",
            "label_zh": "模型阶段",
            "value": str(stage.get("mode") or "not run"),
            "unit": "",
            "sub_en": str(stage.get("summary") or ""),
            "sub_zh": str(stage.get("summary") or ""),
            "status": "ok" if stage.get("ok") else "warn",
        },
        {
            "label_en": "Training configs",
            "label_zh": "训练配置",
            "value": str(len(config_rows)),
            "unit": "files",
            "sub_en": "training configs",
            "sub_zh": "训练配置",
            "status": "ok" if config_rows else "warn",
        },
        {
            "label_en": "Local OPSD adapter",
            "label_zh": "本地 OPSD 适配器",
            "value": "ready" if adapter_exists else ("missing" if report else "not run"),
            "unit": "",
            "sub_en": str(report.get("adapter_path") or "run make train-opsd-local"),
            "sub_zh": str(report.get("adapter_path") or "运行 make train-opsd-local"),
            "status": "ok" if adapter_exists else "warn",
        },
        {
            "label_en": "Alibaba Cloud Bailian OPD",
            "label_zh": "阿里云百炼 OPD",
            "value": student_model,
            "unit": "",
            "sub_en": (
                f"teacher {teacher_model} | DASHSCOPE_API_KEY "
                f"{'set' if bailian_key_set else 'not set'}"
            ),
            "sub_zh": (
                f"教师 {teacher_model} | DASHSCOPE_API_KEY "
                f"{'已设置' if bailian_key_set else '未设置'}"
            ),
            "status": "info",
        },
    ]
    configs = _table(
        [
            _col("config", "config", "配置"),
            _col("model", "model", "模型"),
            _col("teacher", "teacher", "教师"),
            _col("data", "data", "数据"),
            _col("lr", "lr", "学习率"),
            _col("scale", "scale", "规模"),
        ],
        config_rows,
    )
    run_rows = [
        {
            "run": "Local OPSD",
            "model": str(report.get("model") or "not run"),
            "detail": (
                f"{report.get('steps', 0)} step(s) | adapter {report.get('adapter_path', '-')}"
                if report
                else "artifacts/opd/local/opsd_report.json missing"
            ),
            "Report": json.dumps(report, ensure_ascii=False, indent=2),
        },
        {
            "run": "Alibaba Cloud Bailian OPD",
            "model": student_model,
            "detail": (
                f"teacher {teacher_model} | pg_opd_lora | DASHSCOPE_API_KEY "
                f"{'set' if bailian_key_set else 'not set'}"
            ),
        },
    ]
    for row in config_rows:
        run_rows.append(
            {
                "run": f"Config {row['config']}",
                "model": row["model"],
                "detail": f"data {row['data']} | lr {row['lr']} | {row['scale']}",
                "Original config": row["Original config"],
            }
        )
    runs = _table(
        [
            _col("run", "run", "运行"),
            _col("model", "model", "模型"),
            _col("detail", "detail", "详情"),
        ],
        run_rows,
    )
    return {
        "available": bool(config_rows or report or stage),
        "kpis": kpis,
        "configs": configs,
        "runs": runs,
    }


def build_actual_inference_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read serving script defaults, rollout config and the smoke inference stage."""
    base = pathlib.Path(root) if root is not None else ROOT
    serve = base / "rtlcodingagent" / "serve"
    student_sh = _read_text(serve / "launch_vllm.sh")
    teacher_sh = _read_text(serve / "launch_teacher.sh")
    bench_py = _read_text(serve / "benchmark_throughput.py")
    student_model = _shell_default(student_sh, "MODEL")
    teacher_model = _shell_default(teacher_sh, "MODEL")
    student_port = _shell_default(student_sh, "PORT")
    teacher_port = _shell_default(teacher_sh, "PORT")
    student_max_len = _shell_default(student_sh, "MAX_MODEL_LEN")
    teacher_max_len = _shell_default(teacher_sh, "MAX_MODEL_LEN")
    student_gpu_mem = _shell_default(student_sh, "GPU_MEMORY_UTILIZATION")
    teacher_gpu_mem = _shell_default(teacher_sh, "GPU_MEMORY_UTILIZATION")
    teacher_seqs_match = re.search(r"--max-num-seqs\s+(\d+)", teacher_sh)
    teacher_seqs = teacher_seqs_match.group(1) if teacher_seqs_match else "-"
    bench_base = _py_default(bench_py, "VLLM_BASE_URL")
    bench_model = _py_default(bench_py, "EVAL_MODEL")
    bench_concurrency = _py_default(bench_py, "BENCH_CONCURRENCY")
    bench_requests = _py_default(bench_py, "BENCH_REQUESTS")

    report = _read_json(base / "artifacts" / "smoke" / "smoke-report.json")
    stage = (report.get("stage_smokes") or {}).get("inference") or {}
    endpoint_rows = [
        {
            "service": "student vLLM",
            "model": student_model,
            "port": student_port,
            "max_model_len": student_max_len,
            "gpu_mem": student_gpu_mem,
            "notes": "launch_vllm.sh defaults",
            "Original script": student_sh,
        },
        {
            "service": "teacher vLLM",
            "model": teacher_model,
            "port": teacher_port,
            "max_model_len": teacher_max_len,
            "gpu_mem": teacher_gpu_mem,
            "notes": f"launch_teacher.sh defaults | max-num-seqs {teacher_seqs}",
            "Original script": teacher_sh,
        },
        {
            "service": "throughput client",
            "model": bench_model,
            "port": "-",
            "max_model_len": "-",
            "gpu_mem": "-",
            "notes": f"{bench_base} | concurrency {bench_concurrency} | requests {bench_requests}",
            "Original script": bench_py,
        },
    ]
    endpoints = _table(
        [
            _col("service", "service", "服务"),
            _col("model", "model", "模型"),
            _col("port", "port", "端口"),
            _col("max_model_len", "max model len", "最大长度"),
            _col("gpu_mem", "GPU mem", "GPU 显存"),
            _col("notes", "notes", "说明"),
        ],
        endpoint_rows,
    )

    rollout_rows = []
    opd_cfg_text = _read_text(base / "rtlcodingagent" / "train" / "configs" / "opd.yaml")
    try:
        opd_cfg = yaml.safe_load(opd_cfg_text) or {}
    except yaml.YAMLError:
        opd_cfg = {}
    if isinstance(opd_cfg, dict):
        rollout = (opd_cfg.get("actor_rollout_ref") or {}).get("rollout") or {}
        for key in (
            "name",
            "mode",
            "n",
            "temperature",
            "tensor_model_parallel_size",
            "enable_expert_parallel",
        ):
            if key in rollout:
                rollout_rows.append(
                    {
                        "setting": f"rollout.{key}",
                        "value": str(rollout[key]),
                        "Original config": opd_cfg_text,
                    }
                )
        agent_cfg = rollout.get("agent") or {}
        if "max_turns" in agent_cfg:
            rollout_rows.append(
                {
                    "setting": "rollout.agent.max_turns",
                    "value": str(agent_cfg["max_turns"]),
                    "Original config": opd_cfg_text,
                }
            )
        if "loop" in agent_cfg:
            rollout_rows.append(
                {
                    "setting": "rollout.agent.loop",
                    "value": str(agent_cfg["loop"]),
                    "Original config": opd_cfg_text,
                }
            )
        adv = (opd_cfg.get("algorithm") or {}).get("adv_estimator")
        if adv:
            rollout_rows.append(
                {
                    "setting": "algorithm.adv_estimator",
                    "value": str(adv),
                    "Original config": opd_cfg_text,
                }
            )
    rollout = _table(
        [_col("setting", "setting", "设置"), _col("value", "value", "值")],
        rollout_rows,
    )

    kpis = [
        {
            "label_en": "Inference stage",
            "label_zh": "推理阶段",
            "value": str(stage.get("mode") or "not run"),
            "unit": "",
            "sub_en": str(stage.get("summary") or ""),
            "sub_zh": str(stage.get("summary") or ""),
            "status": "ok" if stage.get("ok") else "warn",
        },
        {
            "label_en": "Student endpoint default",
            "label_zh": "学生端点默认值",
            "value": student_model,
            "unit": "",
            "sub_en": f"port {student_port} | max-model-len {student_max_len} | gpu-mem {student_gpu_mem}",
            "sub_zh": f"端口 {student_port} | 最大长度 {student_max_len} | GPU 显存 {student_gpu_mem}",
            "status": "info",
        },
        {
            "label_en": "Teacher endpoint default",
            "label_zh": "教师端点默认值",
            "value": teacher_model,
            "unit": "",
            "sub_en": f"port {teacher_port} | max-model-len {teacher_max_len} | max-num-seqs {teacher_seqs}",
            "sub_zh": f"端口 {teacher_port} | 最大长度 {teacher_max_len} | 最大序列 {teacher_seqs}",
            "status": "info",
        },
        {
            "label_en": "Throughput benchmark",
            "label_zh": "吞吐基准",
            "value": f"{bench_concurrency} conc / {bench_requests} req",
            "unit": "",
            "sub_en": f"{bench_base} | model {bench_model}",
            "sub_zh": f"{bench_base} | 模型 {bench_model}",
            "status": "info",
        },
    ]
    return {
        "available": bool(student_sh or teacher_sh or stage),
        "kpis": kpis,
        "endpoints": endpoints,
        "rollout": rollout,
    }


def build_actual_harness_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read the smoke episode trace, harness registry and tool schemas."""
    base = pathlib.Path(root) if root is not None else ROOT
    report = _read_json(base / "artifacts" / "smoke" / "smoke-report.json")
    stage = (report.get("stage_smokes") or {}).get("harness") or {}
    trace = _read_json(base / "artifacts" / "smoke" / "episode-trace.json")
    turns = trace.get("turns") or []
    final_rtl = str(trace.get("final_rtl", ""))
    turn_rows = []
    for index, item in enumerate(turns, 1):
        call = item.get("call") or {}
        args = call.get("arguments") or {}
        ret = item.get("return") or {}
        detail_parts = []
        for key in ("top", "simulator", "liberty"):
            if args.get(key):
                detail_parts.append(f"{key}={args[key]}")
        if args.get("files"):
            detail_parts.append("files=" + ",".join(str(f) for f in args["files"]))
        turn_rows.append(
            {
                "turn": str(index),
                "tool": str(call.get("name") or ""),
                "detail": " | ".join(detail_parts) or "-",
                "status": str(ret.get("status") or "-"),
                "Tool call": json.dumps(call, ensure_ascii=False, indent=2),
                "Tool result": json.dumps(ret, ensure_ascii=False, indent=2),
                "Final RTL": final_rtl,
            }
        )
    turns_table = _table(
        [
            _col("turn", "turn", "轮次", "num"),
            _col("tool", "tool", "工具"),
            _col("detail", "detail", "参数"),
            _col("status", "status", "状态"),
        ],
        turn_rows,
    )

    registry_rows = []
    try:
        from rtlcodingagent.harness.harness_registry import REGISTRY

        for spec in REGISTRY.values():
            registry_rows.append(
                {
                    "name": spec.name,
                    "kind": spec.kind,
                    "source": spec.source,
                    "notes": spec.notes,
                }
            )
    except Exception:  # noqa: BLE001 - keep the dashboard renderable without optional deps
        registry_rows = []
    harnesses = _table(
        [
            _col("name", "harness", "Harness"),
            _col("kind", "kind", "类型"),
            _col("source", "source", "来源"),
            _col("notes", "notes", "说明"),
        ],
        registry_rows,
    )

    tool_rows = []
    try:
        from rtlcodingagent.harness.tool_call_schema import TOOL_SCHEMAS

        for item in TOOL_SCHEMAS:
            fn = item.get("function") or {}
            params = fn.get("parameters") or {}
            tool_rows.append(
                {
                    "tool": str(fn.get("name") or ""),
                    "description": str(fn.get("description") or ""),
                    "required": ", ".join(params.get("required") or []) or "-",
                }
            )
    except Exception:  # noqa: BLE001 - keep the dashboard renderable without optional deps
        tool_rows = []
    tools = _table(
        [
            _col("tool", "tool", "工具"),
            _col("description", "description", "说明"),
            _col("required", "required fields", "必填字段"),
        ],
        tool_rows,
    )

    kpis = [
        {
            "label_en": "Harness stage",
            "label_zh": "Harness 阶段",
            "value": str(stage.get("mode") or "not run"),
            "unit": "",
            "sub_en": str(stage.get("summary") or ""),
            "sub_zh": str(stage.get("summary") or ""),
            "status": "ok" if stage.get("ok") else "warn",
        },
        {
            "label_en": "Episode turns",
            "label_zh": "Episode 轮次",
            "value": str(len(turns)),
            "unit": "",
            "sub_en": (
                f"task {trace.get('task_id', '-')} | reward {_fmt_float(trace.get('reward'))} "
                f"| gate {trace.get('gate', '-')}"
            ),
            "sub_zh": (
                f"任务 {trace.get('task_id', '-')} | reward {_fmt_float(trace.get('reward'))} "
                f"| gate {trace.get('gate', '-')}"
            ),
            "status": "ok" if turns else "warn",
        },
        {
            "label_en": "Registered harnesses",
            "label_zh": "已注册 harness",
            "value": str(len(registry_rows)),
            "unit": "",
            "sub_en": "white-box and black-box harnesses",
            "sub_zh": "白盒与黑盒 harness",
            "status": "ok" if registry_rows else "warn",
        },
        {
            "label_en": "Tool schemas",
            "label_zh": "工具 schema",
            "value": str(len(tool_rows)),
            "unit": "",
            "sub_en": ", ".join(row["tool"] for row in tool_rows) or "-",
            "sub_zh": ", ".join(row["tool"] for row in tool_rows) or "-",
            "status": "ok" if tool_rows else "warn",
        },
    ]
    return {
        "available": bool(stage or turns or registry_rows),
        "kpis": kpis,
        "turns": turns_table,
        "harnesses": harnesses,
        "tools": tools,
    }


def build_actual_eval_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read the smoke eval stage, baseline suites and the frozen internal benchmark."""
    base = pathlib.Path(root) if root is not None else ROOT
    art = base / "artifacts"
    report = _read_json(art / "smoke" / "smoke-report.json")
    stage = (report.get("stage_smokes") or {}).get("eval") or {}
    baseline = _read_json(art / "smoke" / "stage_runs" / "eval" / "baseline.json")
    manifest = _read_json(art / "benchmarks" / "internal" / "manifest.json")
    suite_rows = []
    for item in baseline.get("suites") or []:
        suite_name = str(item.get("suite") or "")
        parquet_rows = len(
            _parquet_rows(art / "smoke" / "stage_runs" / "eval" / f"{suite_name}.parquet")
        )
        suite_rows.append(
            {
                "suite": suite_name,
                "tasks": str(item.get("tasks", "")),
                "pass_at_k": _fmt_num(float(item.get("pass_at_k", 0.0)), 3),
                "zero_pass": str(item.get("zero_pass_tasks", "")),
                "parquet_rows": str(parquet_rows),
            }
        )
    suites = _table(
        [
            _col("suite", "suite", "套件"),
            _col("tasks", "tasks", "任务数", "num"),
            _col("pass_at_k", "pass@k", "pass@k", "num"),
            _col("zero_pass", "zero-pass tasks", "零通过任务", "num"),
            _col("parquet_rows", "parquet rows", "parquet 行数", "num"),
        ],
        suite_rows,
    )

    task_rows = []
    tasks = manifest.get("tasks") or {}
    if isinstance(tasks, dict):
        for task in tasks.values():
            if not isinstance(task, dict):
                continue
            digest = str(task.get("digest") or "")
            task_rows.append(
                {
                    "task": str(task.get("task_id") or ""),
                    "group": str(task.get("split_group") or ""),
                    "scope": str(task.get("module_scope") or ""),
                    "checks": ", ".join(task.get("checks") or []),
                    "license": str(task.get("license") or ""),
                    "digest": digest[:24] + ("..." if len(digest) > 24 else ""),
                }
            )
    internal_tasks = _table(
        [
            _col("task", "task", "任务"),
            _col("group", "split group", "切分组"),
            _col("scope", "scope", "范围"),
            _col("checks", "checks", "检查"),
            _col("license", "license", "许可证"),
            _col("digest", "digest", "摘要"),
        ],
        task_rows,
    )
    counts = manifest.get("counts") or {}
    contamination = manifest.get("contamination") or {}
    kpis = [
        {
            "label_en": "Eval stage",
            "label_zh": "评测阶段",
            "value": str(stage.get("mode") or "not run"),
            "unit": "",
            "sub_en": str(stage.get("summary") or ""),
            "sub_zh": str(stage.get("summary") or ""),
            "status": "ok" if stage.get("ok") else "warn",
        },
        {
            "label_en": "Baseline suites",
            "label_zh": "基线套件",
            "value": str(len(suite_rows)),
            "unit": "suites",
            "sub_en": (
                f"mean pass@k {_fmt_num(float(stage.get('mean_pass_at_k', 0.0)), 3)} "
                f"| gate {stage.get('gate', '-')}"
            ),
            "sub_zh": (
                f"平均 pass@k {_fmt_num(float(stage.get('mean_pass_at_k', 0.0)), 3)} "
                f"| 门禁 {stage.get('gate', '-')}"
            ),
            "status": "ok" if suite_rows else "warn",
        },
        {
            "label_en": "Internal benchmark",
            "label_zh": "内部基准",
            "value": str(counts.get("total", len(task_rows))),
            "unit": "tasks",
            "sub_en": (
                f"eval_only {manifest.get('eval_only')} | frozen {manifest.get('frozen')} "
                f"| policy {manifest.get('policy', '-')}"
            ),
            "sub_zh": (
                f"eval_only {manifest.get('eval_only')} | frozen {manifest.get('frozen')} "
                f"| 策略 {manifest.get('policy', '-')}"
            ),
            "status": "ok" if task_rows else "warn",
        },
        {
            "label_en": "Contamination gate",
            "label_zh": "污染门禁",
            "value": f"{contamination.get('ngram', '-')}-gram | max {contamination.get('max_overlap', '-')}",
            "unit": "",
            "sub_en": (
                f"status {contamination.get('status', '-')} | checked against "
                f"{contamination.get('checked_against', '-')}"
            ),
            "sub_zh": (
                f"状态 {contamination.get('status', '-')} | 比对 "
                f"{contamination.get('checked_against', '-')}"
            ),
            "status": "info",
        },
    ]
    return {
        "available": bool(stage or suite_rows or task_rows),
        "kpis": kpis,
        "suites": suites,
        "internal": internal_tasks,
    }


def build_actual_safety_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read the smoke safety stage and the internal benchmark contamination policy."""
    base = pathlib.Path(root) if root is not None else ROOT
    art = base / "artifacts"
    report = _read_json(art / "smoke" / "smoke-report.json")
    stage = (report.get("stage_smokes") or {}).get("safety") or {}
    manifest = _read_json(art / "benchmarks" / "internal" / "manifest.json")
    contamination = manifest.get("contamination") or {}
    overlap = stage.get("overlap_8gram", "-")
    disagree = stage.get("disagree_kl_stripped", "-")
    kpis = [
        {
            "label_en": "Safety stage",
            "label_zh": "安全阶段",
            "value": str(stage.get("mode") or "not run"),
            "unit": "",
            "sub_en": str(stage.get("summary") or ""),
            "sub_zh": str(stage.get("summary") or ""),
            "status": "ok" if stage.get("ok") else "warn",
        },
        {
            "label_en": "8-gram overlap",
            "label_zh": "8-gram 重叠",
            "value": str(overlap),
            "unit": "",
            "sub_en": "train/eval overlap probe",
            "sub_zh": "训练/评测重叠探针",
            "status": "ok" if overlap == 0 else "warn",
        },
        {
            "label_en": "Dual-sim KL stripped",
            "label_zh": "双仿真 KL 剥离",
            "value": str(disagree),
            "unit": "",
            "sub_en": "disagreement KL stripped from reward",
            "sub_zh": "分歧 KL 已从 reward 剥离",
            "status": "ok" if disagree is True else "warn",
        },
        {
            "label_en": "Probe wall time",
            "label_zh": "探针耗时",
            "value": _fmt_num(float(stage.get("wall_ms", 0.0)), 2),
            "unit": "ms",
            "sub_en": "safety probe",
            "sub_zh": "安全探针",
            "status": "info",
        },
    ]
    checks = _table(
        [_col("check", "check", "检查项"), _col("value", "value", "值")],
        [
            {"check": "overlap_8gram", "value": str(overlap)},
            {"check": "disagree_kl_stripped", "value": str(disagree)},
            {"check": "mode", "value": str(stage.get("mode", "-"))},
            {"check": "ok", "value": str(stage.get("ok", "-"))},
            {"check": "wall_ms", "value": str(stage.get("wall_ms", "-"))},
        ],
    )
    policy = _table(
        [_col("field", "field", "字段"), _col("value", "value", "值")],
        [
            {"field": "ngram", "value": str(contamination.get("ngram", "-"))},
            {"field": "max_overlap", "value": str(contamination.get("max_overlap", "-"))},
            {"field": "status", "value": str(contamination.get("status", "-"))},
            {
                "field": "checked_against",
                "value": str(contamination.get("checked_against", "-")),
            },
        ],
    )
    return {
        "available": bool(stage or contamination),
        "kpis": kpis,
        "checks": checks,
        "policy": policy,
    }


def _fmt_ts(value: object) -> str:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    return str(value or "-")


def _load_yaml(path: pathlib.Path) -> dict:
    try:
        data = yaml.safe_load(_read_text(path)) or {}
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def build_actual_ops_snapshot(root: pathlib.Path | None = None) -> dict:
    """Read smoke ops artifacts, telemetry stack configs and stage timings."""
    base = pathlib.Path(root) if root is not None else ROOT
    art = base / "artifacts"
    report = _read_json(art / "smoke" / "smoke-report.json")
    stage = (report.get("stage_smokes") or {}).get("ops") or {}
    traces_raw = _parquet_rows(art / "smoke" / "stage_runs" / "ops" / "traces.parquet")
    trace_rows = []
    for row in traces_raw:
        attrs = row.get("attributes")
        if isinstance(attrs, str):
            try:
                attrs = json.loads(attrs)
            except json.JSONDecodeError:
                attrs = {}
        if not isinstance(attrs, dict):
            attrs = {}
        trace_rows.append(
            {
                "span_id": str(row.get("span_id", "")),
                "name": str(row.get("name", "")),
                "task": str(attrs.get("task_id", "")),
                "reward": _fmt_float(row.get("reward")),
                "gate": str(row.get("gate", "")),
                "ts": _fmt_ts(row.get("ts")),
            }
        )
    traces = _table(
        [
            _col("span_id", "span id", "span id"),
            _col("name", "name", "名称"),
            _col("task", "task", "任务"),
            _col("reward", "reward", "reward", "num"),
            _col("gate", "gate", "gate"),
            _col("ts", "timestamp", "时间"),
        ],
        trace_rows,
    )

    feedback_raw = _read_jsonl(art / "smoke" / "stage_runs" / "ops" / "user-feedback.jsonl")
    augmentation_raw = _read_jsonl(art / "smoke" / "stage_runs" / "ops" / "augmentation.jsonl")
    feedback_rows = []
    for row in feedback_raw:
        feedback_rows.append(
            {
                "id": str(row.get("feedback_id", "")),
                "status": str(row.get("status", "")),
                "category": str(row.get("category", "")),
                "severity": str(row.get("severity", "")),
                "stage": str(row.get("stage", "")),
                "task": str(row.get("task_id", "")),
                "summary": str(row.get("summary", "")),
                "augmentation": "yes" if row.get("augmentation_candidate") else "no",
            }
        )
    feedback = _table(
        [
            _col("id", "feedback id", "反馈 ID"),
            _col("status", "status", "状态"),
            _col("category", "category", "类别"),
            _col("severity", "severity", "级别"),
            _col("stage", "stage", "阶段"),
            _col("task", "task", "任务"),
            _col("summary", "summary", "摘要"),
            _col("augmentation", "augmentation", "增强候选"),
        ],
        feedback_rows,
    )

    stage_ms = report.get("stage_ms") or {}
    timing_rows = [
        {"stage": stage_name, "ms": _fmt_num(float(ms), 2)}
        for stage_name, ms in stage_ms.items()
        if isinstance(ms, (int, float))
    ]
    timings = _table(
        [_col("stage", "stage", "阶段"), _col("ms", "wall ms", "耗时 ms", "num")],
        timing_rows,
    )

    compose = _load_yaml(base / "rtlcodingagent" / "telemetry" / "compose.yml")
    service_rows = []
    for name, cfg in (compose.get("services") or {}).items():
        if not isinstance(cfg, dict):
            continue
        ports = ", ".join(str(p) for p in (cfg.get("ports") or [])) or "-"
        service_rows.append(
            {
                "service": str(name),
                "image": str(cfg.get("image") or "-"),
                "ports": ports,
            }
        )
    services = _table(
        [
            _col("service", "service", "服务"),
            _col("image", "image", "镜像"),
            _col("ports", "ports", "端口"),
        ],
        service_rows,
    )

    alerts_cfg = _load_yaml(base / "rtlcodingagent" / "telemetry" / "alerts.yml")
    alert_rows = []
    for group in alerts_cfg.get("groups") or []:
        if not isinstance(group, dict):
            continue
        for rule in group.get("rules") or []:
            if not isinstance(rule, dict):
                continue
            labels = rule.get("labels") or {}
            annotations = rule.get("annotations") or {}
            alert_rows.append(
                {
                    "alert": str(rule.get("alert") or ""),
                    "severity": str(labels.get("severity") or "-"),
                    "for": str(rule.get("for") or "-"),
                    "summary": str(annotations.get("summary") or "-"),
                }
            )
    alerts = _table(
        [
            _col("alert", "alert", "告警"),
            _col("severity", "severity", "级别"),
            _col("for", "for", "持续"),
            _col("summary", "summary", "摘要"),
        ],
        alert_rows,
    )

    verified_feedback = sum(1 for row in feedback_rows if row["status"] == "verified")
    kpis = [
        {
            "label_en": "Ops stage",
            "label_zh": "运维阶段",
            "value": str(stage.get("mode") or "not run"),
            "unit": "",
            "sub_en": str(stage.get("summary") or ""),
            "sub_zh": str(stage.get("summary") or ""),
            "status": "ok" if stage.get("ok") else "warn",
        },
        {
            "label_en": "Trace spans",
            "label_zh": "Trace span",
            "value": str(len(trace_rows)),
            "unit": "",
            "sub_en": ", ".join(row["name"] for row in trace_rows) or "no spans",
            "sub_zh": ", ".join(row["name"] for row in trace_rows) or "无 span",
            "status": "ok" if trace_rows else "warn",
        },
        {
            "label_en": "Verified feedback",
            "label_zh": "已验证反馈",
            "value": str(verified_feedback),
            "unit": "",
            "sub_en": f"augmentation rows {len(augmentation_raw)}",
            "sub_zh": f"增强行数 {len(augmentation_raw)}",
            "status": "ok" if verified_feedback else "warn",
        },
        {
            "label_en": "Telemetry stack",
            "label_zh": "遥测栈",
            "value": str(len(service_rows)),
            "unit": "services",
            "sub_en": f"alerts configured: {len(alert_rows)}",
            "sub_zh": f"已配置告警：{len(alert_rows)}",
            "status": "info",
        },
    ]
    return {
        "available": bool(stage or trace_rows or feedback_rows or service_rows),
        "kpis": kpis,
        "traces": traces,
        "feedback": feedback,
        "feedback_rows": feedback_rows,
        "timings": timings,
        "services": services,
        "alerts": alerts,
    }


def build_actual_dashboard_telemetry(root: pathlib.Path | None = None) -> dict:
    """Aggregate every actual local-run snapshot for the RTL dashboard."""
    base = pathlib.Path(root) if root is not None else ROOT
    data = build_actual_data_snapshot(base)
    training = build_actual_training_snapshot(base)
    return {
        "meta": {
            "schema_version": 1,
            "kind": "actual_local_run",
            "source": "local artifacts and repository configs",
            "root": str(base),
        },
        "data": data,
        "annotation": data.get("annotation") or {},
        "model": build_actual_model_snapshot(base),
        "training": training,
        "inference": build_actual_inference_snapshot(base),
        "harness": build_actual_harness_snapshot(base),
        "eval": build_actual_eval_snapshot(base),
        "safety": build_actual_safety_snapshot(base),
        "ops": build_actual_ops_snapshot(base),
    }
