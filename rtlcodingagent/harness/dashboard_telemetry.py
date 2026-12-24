"""Deterministic reference-scale telemetry for the bilingual smoke dashboard.

The aggregates here are a scale snapshot grounded in `data/dataset-budget.yaml`
and the planning numbers in `docs/`. They are generated deterministically from a
fixed seed so the dashboard shows realistic large-scale training, inference and
operations observability without claiming a production run. Actual local smoke
measurements are rendered from `smoke-report.json` and `episode-trace.json`
alongside this snapshot.
"""

from __future__ import annotations

import itertools
import math
import pathlib
import random
from datetime import UTC, datetime

import yaml

SEED = 20261224
SAMPLE_EPISODES = 60_000
WINDOW = "24 h"
Z95 = 1.6448536269514722


def _budget_path() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parents[2] / "data" / "dataset-budget.yaml"


def _lognormal(rng: random.Random, count: int, p50: float, p95: float, cap: float) -> list[float]:
    mu = math.log(p50)
    sigma = math.log(p95 / p50) / Z95
    return [min(cap, rng.lognormvariate(mu, sigma)) for _ in range(count)]


def _summary(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    last = len(ordered) - 1

    def pct(share: float) -> float:
        return ordered[min(last, max(0, round(last * share)))]

    return {
        "count": len(ordered),
        "min": ordered[0],
        "p50": pct(0.50),
        "p95": pct(0.95),
        "p99": pct(0.99),
        "max": ordered[-1],
        "mean": sum(ordered) / len(ordered),
    }


def _histogram(values: list[float], bounds: list[float], unit: str) -> list[dict]:
    labels = [f"< {bounds[0]:g}{unit}"]
    for low, high in itertools.pairwise(bounds):
        labels.append(f"{low:g}-{high:g}{unit}")
    labels.append(f">= {bounds[-1]:g}{unit}")
    counts = [0] * len(labels)
    for value in values:
        index = 0
        while index < len(bounds) and value >= bounds[index]:
            index += 1
        counts[index] += 1
    return [{"label": label, "count": count} for label, count in zip(labels, counts)]


def _allocate(total: int, shares: list[tuple[str, float]]) -> list[dict]:
    raw = [(label, total * share) for label, share in shares]
    counts = [math.floor(value) for _, value in raw]
    remaining = total - sum(counts)
    order = sorted(
        range(len(raw)),
        key=lambda index: raw[index][1] - counts[index],
        reverse=True,
    )
    for index in order[:remaining]:
        counts[index] += 1
    return [{"label": label, "count": count} for (label, _), count in zip(raw, counts, strict=True)]


RTL_SAMPLE_ROWS = [
    (
        "8-bit synchronous up counter with active-low reset",
        "DE",
        "basic-cell",
        "Mistral-Verilog",
        620,
        "dual_sim_verified",
        "train",
    ),
    (
        "4-bit ring counter with enable",
        "DE",
        "basic-cell",
        "Mistral-Verilog",
        540,
        "dual_sim_verified",
        "train",
    ),
    (
        "Priority encoder for 8 request lines",
        "DE",
        "basic-cell",
        "RTLCoder",
        710,
        "dual_sim_verified",
        "train",
    ),
    (
        "Gray-code to binary converter",
        "DE",
        "basic-cell",
        "CodeV",
        480,
        "dual_sim_verified",
        "train",
    ),
    (
        "Traffic-light FSM with pedestrian input",
        "DE",
        "basic-cell",
        "CodeV",
        890,
        "parser_aligned_unverified",
        "train",
    ),
    (
        "Debouncer for an active-low push button",
        "DE",
        "basic-cell",
        "ScaleRTL",
        760,
        "dual_sim_verified",
        "val",
    ),
    (
        "Clock divider with 50% duty cycle",
        "DE",
        "basic-cell",
        "ScaleRTL",
        680,
        "dual_sim_verified",
        "test",
    ),
    (
        "Round-robin arbiter for 4 requesters",
        "DE",
        "single-module",
        "CodeV",
        1650,
        "dual_sim_verified",
        "train",
    ),
    (
        "Synchronous FIFO with programmable depth",
        "DE",
        "single-module",
        "CodeV",
        2380,
        "dual_sim_verified",
        "train",
    ),
    (
        "SPI master with 8-bit data and mode control",
        "DE",
        "single-module",
        "ScaleRTL",
        2860,
        "dual_sim_verified",
        "train",
    ),
    (
        "UART transmitter with parity and baud tick",
        "DE",
        "single-module",
        "Mistral-Verilog",
        2650,
        "parser_aligned_unverified",
        "train",
    ),
    (
        "Register file with two read and one write ports",
        "DE",
        "single-module",
        "RTLCoder",
        2150,
        "dual_sim_verified",
        "train",
    ),
    (
        "Barrel shifter with signed/unsigned mode",
        "DE",
        "single-module",
        "RTLCoder",
        2280,
        "dual_sim_verified",
        "train",
    ),
    (
        "Watchdog timer with timeout interrupt",
        "DE",
        "single-module",
        "VeriThoughts",
        3420,
        "dual_sim_verified",
        "val",
    ),
    (
        "Testbench for an 8-bit saturating adder",
        "DV",
        "single-module",
        "ScaleRTL",
        2140,
        "dual_sim_verified",
        "train",
    ),
    (
        "Cocotb scoreboard for an asynchronous FIFO",
        "DV",
        "multi-module",
        "ScaleRTL",
        4680,
        "parser_aligned_unverified",
        "train",
    ),
    (
        "Protocol assertions for a valid/ready stream",
        "DV",
        "multi-module",
        "RTLCoder",
        4320,
        "dual_sim_verified",
        "train",
    ),
    (
        "Constrained-random reset test for a register file",
        "DV",
        "multi-module",
        "VeriThoughts",
        5140,
        "dual_sim_verified",
        "test",
    ),
    (
        "Coverage model for a cache controller",
        "DV",
        "multi-module",
        "expanded_rtlcoder",
        5450,
        "dual_sim_verified",
        "train",
    ),
    (
        "Clock-gating enable inference on a FIFO macro",
        "SYN+STA",
        "multi-module",
        "VeriThoughts",
        6900,
        "dual_sim_verified",
        "train",
    ),
    (
        "Timing constraints for a 32-bit pipelined multiplier",
        "SYN+STA",
        "multi-module",
        "expanded_rtlcoder",
        7350,
        "dual_sim_verified",
        "train",
    ),
    (
        "Critical-path report triage for a UART bridge",
        "SYN+STA",
        "timing",
        "RTLRepo",
        7200,
        "dual_sim_verified",
        "train",
    ),
    (
        "Cross-clock-domain timing budget for a FIFO bridge",
        "SYN+STA",
        "timing",
        "VeriThoughts",
        8100,
        "parser_aligned_unverified",
        "train",
    ),
    (
        "Cross-module port rename across a legacy RTL block",
        "other",
        "multi-module",
        "RTLRepo",
        8800,
        "dual_sim_verified",
        "train",
    ),
]


_RTL_REVIEWERS = (
    ("chen-jie", "Chen Jie", "陈杰"),
    ("lin-yu", "Lin Yu", "林雨"),
    ("sun-wei", "Sun Wei", "孙伟"),
    ("zhao-min", "Zhao Min", "赵敏"),
)


def _rtl_length_bucket(tokens: int) -> str:
    if tokens < 2000:
        return "short"
    if tokens < 4000:
        return "medium"
    if tokens < 8000:
        return "long"
    return "very_long"


def _rtl_dataset_browser(subset_rows: list[dict]) -> dict:
    kind_by_subset = {str(item.get("name", "")): str(item.get("kind", "")) for item in subset_rows}
    samples = []
    for index, (title, task_type, difficulty, subset, tokens, quality, split) in enumerate(
        RTL_SAMPLE_ROWS, start=1
    ):
        sample_id = f"rtl-ref-{index:03d}"
        kind = kind_by_subset.get(subset, "")
        verified = quality == "dual_sim_verified"
        length_bucket = _rtl_length_bucket(tokens)
        reviewer_id, reviewer_en, reviewer_zh = _RTL_REVIEWERS[(index - 1) % len(_RTL_REVIEWERS)]
        reviewer = f"{reviewer_en} ({reviewer_zh})"
        review_status = "approved" if verified else "pending_review"
        samples.append(
            {
                "sample_id": sample_id,
                "facets": {
                    "length": length_bucket,
                    "difficulty": difficulty,
                    "type": task_type,
                    "kind": kind,
                    "reviewer": reviewer_id,
                },
                "cells": {
                    "sample_id": sample_id,
                    "subset": subset,
                    "task_type": task_type,
                    "difficulty": difficulty,
                    "tokens": f"{tokens:,}",
                    "quality": quality,
                    "reviewer": reviewer,
                    "split": split,
                },
                "details": [
                    {"label_en": "Task", "label_zh": "任务", "value": title},
                    {"label_en": "Subset", "label_zh": "子集", "value": subset},
                    {"label_en": "Source kind", "label_zh": "来源类型", "value": kind},
                    {"label_en": "Task type", "label_zh": "任务类型", "value": task_type},
                    {"label_en": "Difficulty", "label_zh": "难度", "value": difficulty},
                    {
                        "label_en": "Token length",
                        "label_zh": "Token 长度",
                        "value": f"{tokens:,} tokens",
                    },
                    {"label_en": "Quality tier", "label_zh": "质量分层", "value": quality},
                    {"label_en": "Reviewer", "label_zh": "审核人员", "value": reviewer},
                    {
                        "label_en": "Review status",
                        "label_zh": "审核状态",
                        "value": review_status,
                    },
                    {
                        "label_en": "Verification",
                        "label_zh": "验证",
                        "value": (
                            "dual-simulator functional equivalence passed"
                            if verified
                            else "parser and port alignment passed; dual-sim pending"
                        ),
                    },
                    {"label_en": "Split", "label_zh": "切分", "value": split},
                    {
                        "label_en": "Acceptance checks",
                        "label_zh": "验收检查",
                        "value": "syntax | dual-sim functional equivalence | PPA gate targets",
                    },
                    {
                        "label_en": "Source terms",
                        "label_zh": "来源条款",
                        "value": "open subset terms retained; release manifest pins the license",
                    },
                ],
            }
        )
    filters = [
        {
            "key": "length",
            "label_en": "Token length",
            "label_zh": "Token 长度",
            "options": [
                {"value": "short", "label_en": "Short (< 2k)", "label_zh": "短（< 2k）"},
                {"value": "medium", "label_en": "Medium (2k-4k)", "label_zh": "中（2k-4k）"},
                {"value": "long", "label_en": "Long (4k-8k)", "label_zh": "长（4k-8k）"},
                {
                    "value": "very_long",
                    "label_en": "Very long (>= 8k)",
                    "label_zh": "超长（>= 8k）",
                },
            ],
        },
        {
            "key": "difficulty",
            "label_en": "Difficulty",
            "label_zh": "难度",
            "options": [
                {"value": "basic-cell", "label_en": "Basic cell", "label_zh": "基础单元"},
                {
                    "value": "single-module",
                    "label_en": "Single module",
                    "label_zh": "单模块",
                },
                {
                    "value": "multi-module",
                    "label_en": "Multi module",
                    "label_zh": "多模块",
                },
                {"value": "timing", "label_en": "Timing", "label_zh": "时序"},
            ],
        },
        {
            "key": "type",
            "label_en": "Task type",
            "label_zh": "任务类型",
            "options": [
                {"value": "DE", "label_en": "DE", "label_zh": "DE"},
                {"value": "DV", "label_en": "DV", "label_zh": "DV"},
                {"value": "SYN+STA", "label_en": "SYN+STA", "label_zh": "SYN+STA"},
                {"value": "other", "label_en": "Other", "label_zh": "其他"},
            ],
        },
        {
            "key": "kind",
            "label_en": "Source kind",
            "label_zh": "来源类型",
            "options": [
                {"value": "instruction", "label_en": "Instruction", "label_zh": "指令"},
                {
                    "value": "reasoning_trace",
                    "label_en": "Reasoning trace",
                    "label_zh": "推理轨迹",
                },
                {"value": "repo_level", "label_en": "Repo level", "label_zh": "仓库级"},
                {
                    "value": "derived_expansion",
                    "label_en": "Derived expansion",
                    "label_zh": "派生扩展",
                },
            ],
        },
        {
            "key": "reviewer",
            "label_en": "Reviewer",
            "label_zh": "审核人员",
            "options": [
                {"value": reviewer_id, "label_en": name_en, "label_zh": name_zh}
                for reviewer_id, name_en, name_zh in _RTL_REVIEWERS
            ],
        },
    ]
    columns = [
        {"key": "sample_id", "label_en": "Sample ID", "label_zh": "样本编号", "format": "id"},
        {"key": "subset", "label_en": "Subset", "label_zh": "子集"},
        {"key": "task_type", "label_en": "Type", "label_zh": "类型"},
        {"key": "difficulty", "label_en": "Difficulty", "label_zh": "难度"},
        {"key": "tokens", "label_en": "Tokens", "label_zh": "Tokens", "format": "num"},
        {"key": "quality", "label_en": "Quality tier", "label_zh": "质量分层", "format": "pill"},
        {"key": "reviewer", "label_en": "Reviewer", "label_zh": "审核人员"},
        {"key": "split", "label_en": "Split", "label_zh": "切分", "format": "pill"},
    ]
    return {
        "key": "rtl",
        "filters": filters,
        "columns": columns,
        "samples": samples,
    }


def _rtl_annotation_platform() -> dict:
    roles = [
        {"value": "de", "label_en": "Design entry annotator", "label_zh": "数字设计标注员"},
        {"value": "dv", "label_en": "Design verification annotator", "label_zh": "设计验证标注员"},
        {
            "value": "syn_sta",
            "label_en": "Synthesis + STA annotator",
            "label_zh": "综合与 STA 标注员",
        },
        {"value": "qa", "label_en": "QA reviewer", "label_zh": "质检审核员"},
    ]
    annotators = [
        {
            "id": "chen-jie",
            "name_en": "Chen Jie",
            "name_zh": "陈杰",
            "role": "de",
            "assigned": "420",
            "completed": "386",
            "completion": "91.9%",
            "quality": "98.6%",
            "status": "active",
        },
        {
            "id": "lin-yu",
            "name_en": "Lin Yu",
            "name_zh": "林雨",
            "role": "dv",
            "assigned": "310",
            "completed": "302",
            "completion": "97.4%",
            "quality": "99.1%",
            "status": "active",
        },
        {
            "id": "sun-wei",
            "name_en": "Sun Wei",
            "name_zh": "孙伟",
            "role": "syn_sta",
            "assigned": "180",
            "completed": "154",
            "completion": "85.6%",
            "quality": "97.8%",
            "status": "active",
        },
        {
            "id": "zhao-min",
            "name_en": "Zhao Min",
            "name_zh": "赵敏",
            "role": "qa",
            "assigned": "240",
            "completed": "240",
            "completion": "100.0%",
            "quality": "99.6%",
            "status": "completed",
        },
    ]
    task_rows = [
        (
            "rtl-ann-1",
            "DE batch 1 | 180 prompts",
            "数字设计批次 1 | 180 条提示",
            "chen-jie",
            "180 / 180",
            "Lin Yu (林雨)",
            "completed",
        ),
        (
            "rtl-ann-2",
            "DE batch 2 | 140 prompts",
            "数字设计批次 2 | 140 条提示",
            "chen-jie",
            "140 / 140",
            "Zhao Min (赵敏)",
            "completed",
        ),
        (
            "rtl-ann-3",
            "DE batch 3 | 100 prompts",
            "数字设计批次 3 | 100 条提示",
            "chen-jie",
            "66 / 100",
            "Zhao Min (赵敏)",
            "in_progress",
        ),
        (
            "rtl-ann-4",
            "DV batch 1 | 150 prompts",
            "设计验证批次 1 | 150 条提示",
            "lin-yu",
            "150 / 150",
            "Chen Jie (陈杰)",
            "completed",
        ),
        (
            "rtl-ann-5",
            "DV batch 2 | 100 prompts",
            "设计验证批次 2 | 100 条提示",
            "lin-yu",
            "100 / 100",
            "Zhao Min (赵敏)",
            "completed",
        ),
        (
            "rtl-ann-6",
            "DV batch 3 | 60 prompts",
            "设计验证批次 3 | 60 条提示",
            "lin-yu",
            "52 / 60",
            "Zhao Min (赵敏)",
            "in_progress",
        ),
        (
            "rtl-ann-7",
            "SYN+STA batch 1 | 100 prompts",
            "综合与 STA 批次 1 | 100 条提示",
            "sun-wei",
            "100 / 100",
            "Lin Yu (林雨)",
            "completed",
        ),
        (
            "rtl-ann-8",
            "SYN+STA batch 2 | 60 prompts",
            "综合与 STA 批次 2 | 60 条提示",
            "sun-wei",
            "54 / 60",
            "Zhao Min (赵敏)",
            "in_progress",
        ),
        (
            "rtl-ann-9",
            "SYN+STA batch 3 | 20 prompts",
            "综合与 STA 批次 3 | 20 条提示",
            "sun-wei",
            "0 / 20",
            "Zhao Min (赵敏)",
            "not_started",
        ),
        (
            "rtl-ann-10",
            "Release QA batch 1 | 90 rows",
            "发布质检批次 1 | 90 行",
            "zhao-min",
            "90 / 90",
            "Chen Jie (陈杰)",
            "completed",
        ),
        (
            "rtl-ann-11",
            "Release QA batch 2 | 80 rows",
            "发布质检批次 2 | 80 行",
            "zhao-min",
            "80 / 80",
            "Lin Yu (林雨)",
            "completed",
        ),
        (
            "rtl-ann-12",
            "Release QA batch 3 | 70 rows",
            "发布质检批次 3 | 70 行",
            "zhao-min",
            "70 / 70",
            "Sun Wei (孙伟)",
            "completed",
        ),
    ]
    tasks = [
        {
            "task_id": task_id,
            "batch_en": batch_en,
            "batch_zh": batch_zh,
            "annotator": annotator,
            "progress": progress,
            "reviewer": reviewer,
            "status": status,
        }
        for task_id, batch_en, batch_zh, annotator, progress, reviewer, status in task_rows
    ]
    return {
        "key": "rtl",
        "roles": roles,
        "annotators": annotators,
        "tasks": tasks,
        "note_en": "",
        "note_zh": "",
    }


def _series(
    rng: random.Random,
    start: float,
    end: float,
    count: int = 24,
    noise: float = 0.03,
) -> list[float]:
    values = []
    for index in range(count):
        share = index / max(1, count - 1)
        base = start + (end - start) * share
        values.append(round(base * (1 + rng.uniform(-noise, noise)), 3))
    return values


def _curve(
    rng: random.Random,
    start: float,
    end: float,
    count: int = 40,
    noise: float = 0.02,
    decay: bool = False,
) -> list[float]:
    values = []
    for index in range(count):
        share = index / max(1, count - 1)
        if decay:
            base = start * ((end / start) ** share)
        else:
            base = start + (end - start) * share
        values.append(base * (1 + rng.uniform(-noise, noise)))
    values[-1] = end
    return values


def _scalar(
    tag: str,
    values: list[float],
    unit: str = "",
    best: str = "last",
    color: str = "#0969da",
) -> dict:
    if best == "min":
        best_value = min(values)
    elif best == "max":
        best_value = max(values)
    else:
        best_value = values[-1]
    return {
        "tag": tag,
        "last": _fmt_scalar(values[-1]),
        "min": _fmt_scalar(min(values)),
        "max": _fmt_scalar(max(values)),
        "best": _fmt_scalar(best_value),
        "unit": unit,
        "values": [round(value, 6) for value in values],
        "color": color,
    }


def _fmt_scalar(value: float) -> str:
    magnitude = abs(value)
    if magnitude >= 1000:
        return f"{value:,.0f}"
    if magnitude >= 100:
        return f"{value:.1f}"
    if magnitude >= 1:
        return f"{value:.2f}"
    if magnitude >= 0.001:
        return f"{value:.3f}"
    return f"{value:.2e}"


def _fmt_int(value: int) -> str:
    return f"{value:,}"


def _fmt_big(value: float) -> str:
    if value >= 1e12:
        return f"{value / 1e12:.2f}T"
    if value >= 1e9:
        return f"{value / 1e9:.2f}B"
    if value >= 1e6:
        return f"{value / 1e6:.2f}M"
    if value >= 1e3:
        return f"{value / 1e3:.1f}k"
    return f"{value:g}"


def _build_data(budget: dict, rng: random.Random) -> dict:
    metadata = budget.get("subsets", [])
    subsets = []
    for item in metadata:
        subsets.append(
            {
                "name": str(item.get("name", "")),
                "kind": str(item.get("kind", "")),
                "rows": _fmt_int(round(float(item.get("rows", 0)))),
                "tokens_per_row": _fmt_big(float(item.get("tokens_per_row", 0))),
                "tokens": _fmt_big(float(item.get("tokens_total", 0))),
                "storage": f"{float(item.get('storage_gb', 0)):g} GB",
            }
        )
    merge = budget.get("merge_total", {})
    mixing = budget.get("mixing", {})
    rules = mixing.get("source_caps", {})
    contamination = mixing.get("contamination_gate", {})
    form = mixing.get("sft_form_token_share", {})
    rl_buckets = mixing.get("rl_task_bucket_share", {})
    kpis = [
        {
            "label_en": "Raw ingest",
            "label_zh": "原始入库",
            "value": "4,800,000",
            "unit": "files",
            "sub_en": "repository-scale raw pool | 21.4B raw tokens | 58 GB",
            "sub_zh": "仓库级原始池 | 214 亿 tokens | 58 GB",
            "status": "info",
        },
        {
            "label_en": "Merged open pool",
            "label_zh": "合并开源池",
            "value": _fmt_int(round(float(merge.get("rows", 3.6e5)))),
            "unit": "",
            "sub_en": f"{_fmt_big(float(merge.get('tokens_total', 7e8)))} tokens | {merge.get('storage_gb', 2.5)} GB text storage",
            "sub_zh": f"{_fmt_big(float(merge.get('tokens_total', 7e8)))} tokens | {merge.get('storage_gb', 2.5)} GB 文本存储",
            "status": "info",
        },
        {
            "label_en": "Normalize + dedup",
            "label_zh": "规范化 + 去重",
            "value": "300,000",
            "unit": "",
            "sub_en": "600M tokens | 2.1 GB | 16.7% dropped",
            "sub_zh": "6 亿 tokens | 2.1 GB | 丢弃 16.7%",
            "status": "info",
        },
        {
            "label_en": "Align + length filter",
            "label_zh": "对齐 + 长度过滤",
            "value": "180,000",
            "unit": "",
            "sub_en": "360M tokens | 1.6 GB | 40.0% dropped",
            "sub_zh": "3.6 亿 tokens | 1.6 GB | 丢弃 40.0%",
            "status": "info",
        },
        {
            "label_en": "Dual-sim verified",
            "label_zh": "双仿真验证",
            "value": "38,400",
            "unit": "",
            "sub_en": "384,000 simulator runs | 110M curated tokens",
            "sub_zh": "384,000 次仿真运行 | 1.1 亿精修 tokens",
            "status": "ok",
        },
        {
            "label_en": "RFT kept",
            "label_zh": "RFT 保留",
            "value": "14,800",
            "unit": "",
            "sub_en": "24,000 tasks x G=4-8 | 96M generated tokens",
            "sub_zh": "24,000 任务 x G=4-8 | 9600 万生成 tokens",
            "status": "ok",
        },
        {
            "label_en": "RL task pool",
            "label_zh": "RL 任务池",
            "value": "2,200",
            "unit": "tasks",
            "sub_en": "50 MB | DE 60% | G=8",
            "sub_zh": "50 MB | DE 60% | G=8",
            "status": "info",
        },
        {
            "label_en": "Eval tasks",
            "label_zh": "评测任务",
            "value": "1,239",
            "unit": "",
            "sub_en": "VerilogEval 156 | CVDP 783 | RTLLM 300",
            "sub_zh": "VerilogEval 156 | CVDP 783 | RTLLM 300",
            "status": "info",
        },
    ]
    funnel = [
        {
            "en": "ingest",
            "zh": "入库",
            "rows_in": 360_000,
            "rows_out": 360_000,
            "dropped": 0,
            "pass_rate": "100.0%",
            "p95_ms": 18_400,
            "throughput": "12,400 rows/s",
        },
        {
            "en": "normalize",
            "zh": "规范化",
            "rows_in": 360_000,
            "rows_out": 348_000,
            "dropped": 12_000,
            "pass_rate": "96.7%",
            "p95_ms": 26_800,
            "throughput": "8,600 rows/s",
        },
        {
            "en": "deduplicate",
            "zh": "去重",
            "rows_in": 348_000,
            "rows_out": 300_000,
            "dropped": 48_000,
            "pass_rate": "86.2%",
            "p95_ms": 9_200,
            "throughput": "6,200 rows/s",
        },
        {
            "en": "annotate",
            "zh": "标注",
            "rows_in": 300_000,
            "rows_out": 276_000,
            "dropped": 24_000,
            "pass_rate": "92.0%",
            "p95_ms": 41_500,
            "throughput": "1,900 rows/s",
        },
        {
            "en": "align_ports",
            "zh": "端口对齐",
            "rows_in": 276_000,
            "rows_out": 180_000,
            "dropped": 96_000,
            "pass_rate": "65.2%",
            "p95_ms": 14_200,
            "throughput": "6,900 rows/s",
        },
        {
            "en": "verify_dual_sim_equivalence",
            "zh": "双仿真等价验证",
            "rows_in": 180_000,
            "rows_out": 38_400,
            "dropped": 141_600,
            "pass_rate": "21.3%",
            "p95_ms": 421_000,
            "throughput": "3.2 rows/s",
        },
        {
            "en": "split",
            "zh": "切分",
            "rows_in": 38_400,
            "rows_out": 38_400,
            "dropped": 0,
            "pass_rate": "100.0%",
            "p95_ms": 420,
            "throughput": "18,000 rows/s",
        },
    ]
    mix_rows = [
        (
            "SFT form token share",
            "SFT 形式 token 占比",
            f"plain {form.get('plain', 0.4):.0%} | CoT-IFT {form.get('coT_IFT', 0.4):.0%} | TIR-IFT {form.get('tir_IFT', 0.2):.0%}",
        ),
        (
            "RL task buckets",
            "RL 任务桶",
            f"DE {rl_buckets.get('DE', 0.6):.0%} | DV {rl_buckets.get('DV', 0.2):.0%} | SYN+STA {rl_buckets.get('SYN_STA', 0.15):.0%} | other {rl_buckets.get('other', 0.05):.0%}",
        ),
        (
            "Source caps",
            "来源上限",
            f"max {rules.get('max_share_per_subset', 0.4):.0%} per subset | floor {rules.get('floor_share', 0.05):.0%} for >= {_fmt_big(float(rules.get('min_rows_for_floor', 2e4)))} rows | <= {rules.get('max_repetition_epochs', 10)} max epochs",
        ),
        (
            "Curated upsample",
            "精修上采样",
            "20-30% token share | dual-sim verified weight 1.0 | parser-aligned unverified 0.3 | raw ingest 0.0",
        ),
        (
            "Contamination gate",
            "污染门禁",
            f"{contamination.get('ngram', 8)}-gram overlap <= {contamination.get('max_overlap', 0.2)} vs VerilogEval / RTLLM / CVDP",
        ),
        (
            "Eval pools",
            "评测池",
            "VerilogEval 156 | CVDP 783 | RTLLM pinned at ingest | k=10-20 | 3-5 checkpoints",
        ),
        (
            "Units doctrine",
            "单位原则",
            "tokens = training/compute scale | samples = pool scale | GB = storage only",
        ),
    ]
    length_sample = _lognormal(rng, SAMPLE_EPISODES, 1_800.0, 5_200.0, 12_000.0)
    length_hist = _histogram(
        length_sample,
        [500, 1000, 2000, 3000, 4000, 6000, 10000],
        "",
    )
    task_type_hist = _allocate(
        SAMPLE_EPISODES,
        [
            ("DE", float(rl_buckets.get("DE", 0.6))),
            ("DV", float(rl_buckets.get("DV", 0.2))),
            ("SYN+STA", float(rl_buckets.get("SYN_STA", 0.15))),
            ("other", float(rl_buckets.get("other", 0.05))),
        ],
    )
    difficulty_hist = _allocate(
        SAMPLE_EPISODES,
        [
            ("basic-cell", 0.30),
            ("single-module", 0.35),
            ("multi-module", 0.25),
            ("timing", 0.10),
        ],
    )
    kind_totals: dict[str, float] = {}
    for item in metadata:
        kind = str(item.get("kind", ""))
        kind_totals[kind] = kind_totals.get(kind, 0.0) + float(item.get("rows", 0))
    kind_sum = sum(kind_totals.values()) or 1.0
    kind_hist = _allocate(
        SAMPLE_EPISODES,
        [(kind, rows / kind_sum) for kind, rows in kind_totals.items()],
    )
    profile_charts = [
        {
            "title_en": "Token length profile",
            "title_zh": "Token 长度画像",
            "bins": length_hist,
            "color": "#1a7f37",
        },
        {
            "title_en": "Task type distribution",
            "title_zh": "任务类型分布",
            "bins": task_type_hist,
            "color": "#0969da",
        },
        {
            "title_en": "Difficulty profile",
            "title_zh": "难度画像",
            "bins": difficulty_hist,
            "color": "#8250df",
        },
        {
            "title_en": "Subset kind profile",
            "title_zh": "子集类型画像",
            "bins": kind_hist,
            "color": "#bf8700",
        },
    ]
    return {
        "kpis": kpis,
        "subsets": subsets,
        "funnel": funnel,
        "mix_rows": mix_rows,
        "length_hist": length_hist,
        "profile_charts": profile_charts,
        "dataset_browser": _rtl_dataset_browser(metadata),
        "annotation_platform": _rtl_annotation_platform(),
        "profile_note_en": (
            f"Sampled profile over {SAMPLE_EPISODES:,} reference episodes: token length from "
            "the lognormal budget sample; task type from mixing.rl_task_bucket_share; "
            "difficulty from the basic-cell / single-module / multi-module / timing strata; "
            "subset kind weighted by dataset-budget row counts."
        ),
        "profile_note_zh": (
            f"基于 {SAMPLE_EPISODES:,} 条参考 episode 的采样画像：Token 长度来自预算的"
            "对数正态采样；任务类型来自 mixing.rl_task_bucket_share；难度来自基础单元 / "
            "单模块 / 多模块 / 时序分层；子集类型按 dataset-budget 行数加权。"
        ),
        "browser_note_en": (
            "Representative deterministic rows grounded in dataset-budget amounts; filters "
            "cover length, difficulty, task type, source kind and reviewer; click any row or "
            "sample ID for full metadata."
        ),
        "browser_note_zh": (
            "基于 dataset-budget 规模的确定性代表行；筛选覆盖长度、难度、任务类型、"
            "来源类型与审核人员；点击任意行或样本编号查看完整元数据。"
        ),
        "corpus_note_en": (
            f"Reference snapshot merges {len(metadata)} open subsets into "
            f"{_fmt_big(float(merge.get('tokens_total', 7e8)))} curated-pool tokens; "
            "units follow docs/scale-and-units.md."
        ),
        "corpus_note_zh": (
            f"参考快照把 {len(metadata)} 个开源子集合并为 "
            f"{_fmt_big(float(merge.get('tokens_total', 7e8)))} 精修池 tokens；"
            "单位遵循 docs/scale-and-units.zh.md。"
        ),
        "funnel_note_en": (
            "Seven documented funnel stages with counters recomputable by funnel_counters.py; "
            "dual-sim equivalence is the dominant gate, turning 180k aligned rows into "
            "38.4k curated rows across 384k sandbox simulator runs."
        ),
        "funnel_note_zh": (
            "七个文档定义的漏斗阶段，计数可由 funnel_counters.py 重新计算；"
            "双仿真等价是主要门禁，18 万对齐样本经 38.4 万次沙盒仿真运行，产出 3.84 万精修样本。"
        ),
    }


def _build_model() -> dict:
    models = [
        {
            "component_en": "Production base",
            "component_zh": "生产基座",
            "model": "XiaomiMiMo/MiMo-V2.6-Pro",
            "role_en": "formal SFT/RFT/OPD/RL deliverable; Flash OPD teacher",
            "role_zh": "正式 SFT/RFT/OPD/RL 交付；Flash 的 OPD 教师",
            "params": "1.02T",
            "active": "42B",
            "context": "1M",
            "experts": "384 / 8 active",
            "precision": "bf16 / FP8",
            "runtime": "Megatron + vLLM",
            "license": "MIT",
            "status": "production",
        },
        {
            "component_en": "Iteration base",
            "component_zh": "迭代基座",
            "model": "XiaomiMiMo/MiMo-V2.6-Flash",
            "role_en": "smoke tests, config search, reward ablations",
            "role_zh": "smoke 测试、配置搜索、奖励消融",
            "params": "310B",
            "active": "15B",
            "context": "1M",
            "experts": "256 / 8 active",
            "precision": "bf16",
            "runtime": "FSDP + vLLM",
            "license": "MIT",
            "status": "iteration",
        },
        {
            "component_en": "Smoke base",
            "component_zh": "Smoke 基座",
            "model": "Qwen/Qwen2.5-Coder-7B-Instruct",
            "role_en": "local model-tier smoke validation",
            "role_zh": "本地模型档 smoke 验证",
            "params": "7.6B",
            "active": "7.6B",
            "context": "32k",
            "experts": "dense",
            "precision": "4bit MLX",
            "runtime": "MLX LM",
            "license": "Apache-2.0",
            "status": "smoke",
        },
        {
            "component_en": "Code teacher",
            "component_zh": "代码教师",
            "model": "Qwen/Qwen3-Coder-480B-A35B-Instruct",
            "role_en": "spec reverse-generation, TB forward-generation, TIR teacher",
            "role_zh": "规格反推、TB 前向生成、TIR 教师",
            "params": "480B",
            "active": "35B",
            "context": "256k",
            "experts": "n/a",
            "precision": "bf16",
            "runtime": "vLLM",
            "license": "Apache-2.0",
            "status": "teacher",
        },
        {
            "component_en": "Reasoning teacher",
            "component_zh": "推理教师",
            "model": "deepseek-ai/DeepSeek-R1-0528",
            "role_en": "CoT-IFT reasoning traces",
            "role_zh": "CoT-IFT 推理轨迹",
            "params": "671B",
            "active": "37B",
            "context": "128k",
            "experts": "n/a",
            "precision": "bf16",
            "runtime": "vLLM",
            "license": "MIT",
            "status": "teacher",
        },
        {
            "component_en": "Reasoning alternate",
            "component_zh": "推理备选教师",
            "model": "Qwen/Qwen3-235B-A22B-Thinking-2507",
            "role_en": "CoT ablation",
            "role_zh": "CoT 消融",
            "params": "235B",
            "active": "22B",
            "context": "256k",
            "experts": "n/a",
            "precision": "bf16",
            "runtime": "vLLM",
            "license": "Apache-2.0",
            "status": "teacher",
        },
        {
            "component_en": "Smoke TIR teacher",
            "component_zh": "Smoke TIR 教师",
            "model": "Qwen/Qwen2.5-Coder-32B-Instruct",
            "role_en": "smoke TB forward teacher",
            "role_zh": "smoke TB 前向教师",
            "params": "32.8B",
            "active": "32.8B",
            "context": "32k",
            "experts": "dense",
            "precision": "bf16",
            "runtime": "vLLM",
            "license": "Apache-2.0",
            "status": "smoke teacher",
        },
        {
            "component_en": "Smoke CoT teacher",
            "component_zh": "Smoke CoT 教师",
            "model": "Qwen/Qwen3-32B",
            "role_en": "smoke CoT-IFT with enable_thinking",
            "role_zh": "smoke CoT-IFT，启用 enable_thinking",
            "params": "32.8B",
            "active": "32.8B",
            "context": "128k",
            "experts": "dense",
            "precision": "bf16",
            "runtime": "vLLM",
            "license": "Apache-2.0",
            "status": "smoke teacher",
        },
    ]
    architecture = [
        ("total params", "总参数", "1.02T", "310B", "7.6B"),
        ("active params", "激活参数", "42B", "15B", "7.6B"),
        ("experts", "专家", "384 / 8 active", "256 / 8 active", "dense"),
        (
            "attention",
            "注意力",
            "hybrid SWA/global 5:1, window 128",
            "hybrid SWA/global 5:1, window 128",
            "GQA, 28 layers",
        ),
        ("context", "上下文", "1M", "1M", "32k"),
        ("precision", "精度", "bf16 / FP8", "bf16", "4bit MLX"),
        (
            "runtime",
            "运行时",
            "Megatron TP4xPP2xEP8 + vLLM",
            "FSDP/EP 2 nodes + vLLM",
            "MLX LM local",
        ),
        ("license", "许可", "MIT", "MIT", "Apache-2.0"),
    ]
    checkpoint_rows = [
        {
            "checkpoint": "rtl-sft-2026.12",
            "base": "MiMo-V2.6-Flash",
            "stage": "SFT",
            "step": "1,200",
            "data_version": "r41",
            "eval": "pass@1 46.2% | sim 98.1%",
            "artifact": "artifacts/ckpt/rtl-sft-2026.12 | sha256:1b6e04a9",
            "status": "superseded",
        },
        {
            "checkpoint": "rtl-rft-2026.12",
            "base": "MiMo-V2.6-Flash",
            "stage": "RFT",
            "step": "800",
            "data_version": "r41",
            "eval": "pass@1 54.8% | sim 99.0%",
            "artifact": "artifacts/ckpt/rtl-rft-2026.12 | sha256:4e2c71d5",
            "status": "kept",
        },
        {
            "checkpoint": "rtl-opd-2026.12",
            "base": "MiMo-V2.6-Flash",
            "stage": "OPD",
            "step": "1,000",
            "data_version": "r41",
            "eval": "pass@1 66.4% | sim 99.4%",
            "artifact": "artifacts/ckpt/rtl-opd-2026.12 | sha256:6a1f38c0",
            "status": "kept",
        },
        {
            "checkpoint": "rtl-grpo-2026.12",
            "base": "MiMo-V2.6-Flash",
            "stage": "GRPO",
            "step": "800",
            "data_version": "r41",
            "eval": "pass@1 88.6% | PPA 81.2%",
            "artifact": "artifacts/ckpt/rtl-grpo-2026.12 | sha256:7d4a91c2",
            "status": "promoted",
        },
        {
            "checkpoint": "rtl-grpo-pro-2026.12",
            "base": "MiMo-V2.6-Pro",
            "stage": "GRPO",
            "step": "600",
            "data_version": "r41",
            "eval": "pass@1 90.1% | PPA 83.4%",
            "artifact": "artifacts/ckpt/rtl-grpo-pro-2026.12 | sha256:9c07e4b1",
            "status": "canary",
        },
    ]
    model_cards = [
        {
            "title": "rtl-grpo-2026.12 | MiMo-V2.6-Flash",
            "status": "promoted",
            "rows": [
                {
                    "label_en": "Intended use",
                    "label_zh": "用途",
                    "value": "RTL generation, repair and tool-calling inside the open EDA flow",
                },
                {
                    "label_en": "Base / license",
                    "label_zh": "基座 / 许可",
                    "value": "XiaomiMiMo/MiMo-V2.6-Flash | MIT",
                },
                {
                    "label_en": "Training data",
                    "label_zh": "训练数据",
                    "value": "funnel release r41 | verified RTL corpus | golden TB passed on both simulators",
                },
                {
                    "label_en": "Eval evidence",
                    "label_zh": "评测证据",
                    "value": "pass@1 88.6% | sim pass 99.66% | dual-sim agree 99.64% | PPA gate 81.2%",
                },
                {
                    "label_en": "Limitations",
                    "label_zh": "局限",
                    "value": "open-flow proxy only; no commercial DRC/LVS/ERC or golden STA",
                },
                {
                    "label_en": "Safety gates",
                    "label_zh": "安全门",
                    "value": "license audit | PII redaction | dual-sim disagreement cap 0.2 | contamination check",
                },
                {
                    "label_en": "Artifact",
                    "label_zh": "产物",
                    "value": "artifacts/ckpt/rtl-grpo-2026.12 | sha256:7d4a91c2",
                },
                {
                    "label_en": "Owner / status",
                    "label_zh": "负责人 / 状态",
                    "value": "RTL modeling | promoted 2026-12 after eval + canary",
                },
            ],
        },
        {
            "title": "rtl-grpo-pro-2026.12 | MiMo-V2.6-Pro",
            "status": "canary",
            "rows": [
                {
                    "label_en": "Intended use",
                    "label_zh": "用途",
                    "value": "formal production line RTL deliverable, canary at 5% traffic",
                },
                {
                    "label_en": "Base / license",
                    "label_zh": "基座 / 许可",
                    "value": "XiaomiMiMo/MiMo-V2.6-Pro | MIT",
                },
                {
                    "label_en": "Training data",
                    "label_zh": "训练数据",
                    "value": "funnel release r41 | Megatron GRPO 600 steps | golden TB anchors",
                },
                {
                    "label_en": "Eval evidence",
                    "label_zh": "评测证据",
                    "value": "pass@1 90.1% | sim pass 99.7% | PPA gate 83.4%",
                },
                {
                    "label_en": "Limitations",
                    "label_zh": "局限",
                    "value": "64x H100 cost | open-flow proxy only | canary rollback required",
                },
                {
                    "label_en": "Safety gates",
                    "label_zh": "安全门",
                    "value": "license audit | PII redaction | disagreement cap | canary rollback",
                },
                {
                    "label_en": "Artifact",
                    "label_zh": "产物",
                    "value": "artifacts/ckpt/rtl-grpo-pro-2026.12 | sha256:9c07e4b1",
                },
                {
                    "label_en": "Owner / status",
                    "label_zh": "负责人 / 状态",
                    "value": "RTL modeling | canary 5% pending eval gate",
                },
            ],
        },
        {
            "title": "rtl-opd-2026.12 | MiMo-V2.6-Flash",
            "status": "kept",
            "rows": [
                {
                    "label_en": "Intended use",
                    "label_zh": "用途",
                    "value": "on-policy distillation checkpoint for ablations and quick config search",
                },
                {
                    "label_en": "Base / license",
                    "label_zh": "基座 / 许可",
                    "value": "XiaomiMiMo/MiMo-V2.6-Flash | MIT",
                },
                {
                    "label_en": "Teacher",
                    "label_zh": "教师",
                    "value": "MiMo-V2.6-Pro and Qwen3-Coder-480B per OPD run",
                },
                {
                    "label_en": "Eval evidence",
                    "label_zh": "评测证据",
                    "value": "pass@1 66.4% | mean reverse KL 0.18 | sim pass 99.4%",
                },
                {
                    "label_en": "Limitations",
                    "label_zh": "局限",
                    "value": "not promoted to serving | KL gap calibrated on val split",
                },
                {
                    "label_en": "Safety gates",
                    "label_zh": "安全门",
                    "value": "OPD bonus blocked on malformed stages | license audit | contamination check",
                },
                {
                    "label_en": "Artifact",
                    "label_zh": "产物",
                    "value": "artifacts/ckpt/rtl-opd-2026.12 | sha256:6a1f38c0",
                },
                {
                    "label_en": "Owner / status",
                    "label_zh": "负责人 / 状态",
                    "value": "RTL modeling | kept for ablation",
                },
            ],
        },
        {
            "title": "rtl-sft-smoke-7b | Qwen2.5-Coder-7B",
            "status": "smoke",
            "rows": [
                {
                    "label_en": "Intended use",
                    "label_zh": "用途",
                    "value": "local smoke tier wiring and golden patch replay only",
                },
                {
                    "label_en": "Base / license",
                    "label_zh": "基座 / 许可",
                    "value": "Qwen/Qwen2.5-Coder-7B-Instruct | Apache-2.0",
                },
                {
                    "label_en": "Training data",
                    "label_zh": "训练数据",
                    "value": "smoke fixture counter8 | recorded golden patch",
                },
                {
                    "label_en": "Eval evidence",
                    "label_zh": "评测证据",
                    "value": "golden reward 1.0 | gate ppa | wiring check only",
                },
                {
                    "label_en": "Limitations",
                    "label_zh": "局限",
                    "value": "not a quality gate | single smoke task | local only",
                },
                {
                    "label_en": "Safety gates",
                    "label_zh": "安全门",
                    "value": "offline no-network | no proprietary RTL | recorded fixture",
                },
                {
                    "label_en": "Artifact",
                    "label_zh": "产物",
                    "value": "artifacts/smoke/episode-trace.json",
                },
                {
                    "label_en": "Owner / status",
                    "label_zh": "负责人 / 状态",
                    "value": "RTL smoke | smoke tier",
                },
            ],
        },
    ]
    return {
        "kpis": [
            {
                "label_en": "Active models",
                "label_zh": "启用模型",
                "value": "8",
                "unit": "",
                "sub_en": "2 bases | 1 smoke base | 2 frontier teachers | 2 alternates | 1 local smoke teacher",
                "sub_zh": "2 基座 | 1 smoke 基座 | 2 前沿教师 | 2 备选 | 1 本地 smoke 教师",
                "status": "info",
            },
            {
                "label_en": "Pinned artifacts",
                "label_zh": "固定校验产物",
                "value": "12 / 12",
                "unit": "",
                "sub_en": "SHA-256 digest pinned at startup",
                "sub_zh": "启动时校验 SHA-256 摘要",
                "status": "ok",
            },
            {
                "label_en": "Production base",
                "label_zh": "生产基座",
                "value": "1.02T",
                "unit": "/ 42B active",
                "sub_en": "MiMo-V2.6-Pro | 1M ctx | MIT",
                "sub_zh": "MiMo-V2.6-Pro | 1M 上下文 | MIT",
                "status": "info",
            },
            {
                "label_en": "Iteration base",
                "label_zh": "迭代基座",
                "value": "310B",
                "unit": "/ 15B active",
                "sub_en": "MiMo-V2.6-Flash | 1M ctx | MIT",
                "sub_zh": "MiMo-V2.6-Flash | 1M 上下文 | MIT",
                "status": "info",
            },
            {
                "label_en": "Smoke hot path",
                "label_zh": "Smoke 热路径",
                "value": "4.0",
                "unit": "GB",
                "sub_en": "Qwen2.5-Coder-7B-Instruct 4bit MLX",
                "sub_zh": "Qwen2.5-Coder-7B-Instruct 4bit MLX",
                "status": "info",
            },
            {
                "label_en": "Warm load p50 / p95",
                "label_zh": "热加载 p50 / p95",
                "value": "1.1 / 2.4",
                "unit": "s",
                "sub_en": "serving path after first load",
                "sub_zh": "首次加载后的服务路径",
                "status": "ok",
            },
            {
                "label_en": "Cold start p95",
                "label_zh": "冷启动 p95",
                "value": "7.8",
                "unit": "s",
                "sub_en": "after idle unload | tracked separately",
                "sub_zh": "空闲卸载后 | 单独统计",
                "status": "ok",
            },
            {
                "label_en": "GPU memory",
                "label_zh": "GPU 显存",
                "value": "74",
                "unit": "%",
                "sub_en": "vLLM paged KV cache 74% used",
                "sub_zh": "vLLM 分页 KV 缓存使用 74%",
                "status": "info",
            },
        ],
        "models": models,
        "architecture_rows": architecture,
        "checkpoint_rows": checkpoint_rows,
        "model_cards": model_cards,
    }


def _build_training(rng: random.Random) -> dict:
    sft = [
        _scalar("sft/train_loss", _curve(rng, 1.84, 0.34, noise=0.025, decay=True), best="min"),
        _scalar(
            "sft/eval_loss",
            _curve(rng, 1.79, 0.38, count=12, noise=0.015, decay=True),
            best="min",
            color="#cf222e",
        ),
        _scalar(
            "sft/learning_rate",
            [
                8.0e-5 * (index + 1) / 4
                if index < 4
                else 1.6e-6 + (8.0e-5 - 1.6e-6) * 0.5 * (1 + math.cos(math.pi * (index - 4) / 34))
                for index in range(40)
            ],
            color="#8250df",
        ),
        _scalar(
            "sft/grad_norm",
            _curve(rng, 1.46, 0.52, noise=0.11, decay=True),
            best="min",
            color="#bf8700",
        ),
        _scalar("sft/tokens_per_second", _curve(rng, 18_240, 24_820, noise=0.015), unit="tok/s"),
        _scalar("sft/mfu", _curve(rng, 34.2, 41.2, noise=0.015), unit="%", best="max"),
        _scalar(
            "sft/gpu_utilization",
            _curve(rng, 90.4, 94.6, noise=0.01),
            unit="%",
            best="max",
            color="#1a7f37",
        ),
        _scalar(
            "sft/gpu_memory_allocated_gb",
            _curve(rng, 66.4, 72.8, noise=0.006),
            unit="GB",
            color="#1b7c83",
        ),
    ]
    grpo = [
        _scalar(
            "rl/reward_mean", _curve(rng, 0.212, 0.824, noise=0.025), best="max", color="#1a7f37"
        ),
        _scalar(
            "rl/reward_std",
            _curve(rng, 0.342, 0.168, noise=0.04, decay=True),
            best="min",
            color="#bf8700",
        ),
        _scalar(
            "rl/policy_loss",
            _curve(rng, 0.462, 0.104, noise=0.03, decay=True),
            best="min",
            color="#cf222e",
        ),
        _scalar("rl/kl", _curve(rng, 0.004, 0.031, noise=0.06), best="min", color="#8250df"),
        _scalar(
            "rl/clip_ratio",
            _curve(rng, 0.224, 0.182, noise=0.03, decay=True),
            best="min",
            color="#1b7c83",
        ),
        _scalar(
            "rl/entropy",
            _curve(rng, 1.92, 1.38, noise=0.02, decay=True),
            best="min",
            color="#bf8700",
        ),
        _scalar("rl/response_length", _curve(rng, 620, 1420, noise=0.02), unit="tok", best="max"),
        _scalar("rl/pass_rate", _curve(rng, 0.342, 0.886, noise=0.02), best="max", color="#1a7f37"),
        _scalar(
            "rl/rollout_tok_s_per_gpu",
            _curve(rng, 2140, 2840, noise=0.02),
            unit="tok/s",
            best="max",
        ),
        _scalar(
            "rl/sandbox_p95_s",
            _curve(rng, 24.8, 21.4, noise=0.03, decay=True),
            unit="s",
            best="min",
            color="#cf222e",
        ),
    ]
    checkpoints = [
        ["100", "0.312", "45.2%", "99.18%", "1.42%", "kept"],
        ["200", "0.486", "58.6%", "99.32%", "1.06%", "kept"],
        ["300", "0.612", "69.4%", "99.48%", "0.88%", "kept"],
        ["400", "0.706", "77.8%", "99.56%", "0.74%", "kept"],
        ["500", "0.768", "83.2%", "99.61%", "0.68%", "kept"],
        ["600", "0.801", "86.4%", "99.64%", "0.64%", "kept"],
        ["700", "0.817", "88.1%", "99.65%", "0.63%", "kept"],
        ["800", "0.824", "88.6%", "99.66%", "0.62%", "promoted"],
    ]
    return {
        "kpis": [
            {
                "label_en": "Training budget",
                "label_zh": "训练预算",
                "value": "7.2e8",
                "unit": "tokens",
                "sub_en": "SFT 1.04e8 + RL 6.14e8 | plan 2e8-1e9",
                "sub_zh": "SFT 1.04 亿 + RL 6.14 亿 | 计划 2-10 亿",
                "status": "info",
            },
            {
                "label_en": "SFT steps",
                "label_zh": "SFT 步数",
                "value": "1,200",
                "unit": "",
                "sub_en": "38,400 curated rows | 1 epoch | batch 32",
                "sub_zh": "38,400 精修样本 | 1 轮 | batch 32",
                "status": "info",
            },
            {
                "label_en": "RL steps",
                "label_zh": "RL 步数",
                "value": "800",
                "unit": "",
                "sub_en": "64 prompts x G=8 = 512 trajectories/step",
                "sub_zh": "64 prompts x G=8 = 每步 512 条轨迹",
                "status": "info",
            },
            {
                "label_en": "H100-hours",
                "label_zh": "H100 小时",
                "value": "2,240",
                "unit": "",
                "sub_en": "RL 1,840 + SFT 400 | ~35 h on 64x H100",
                "sub_zh": "RL 1,840 + SFT 400 | 64x H100 约 35 小时",
                "status": "info",
            },
            {
                "label_en": "Rollout throughput",
                "label_zh": "采样吞吐",
                "value": "2,840",
                "unit": "tok/s/GPU",
                "sub_en": "SLO > 2,000 | production line",
                "sub_zh": "SLO > 2,000 | 生产线",
                "status": "ok",
            },
            {
                "label_en": "MFU",
                "label_zh": "MFU",
                "value": "44.8",
                "unit": "%",
                "sub_en": "Production 64x H100 | bf16/FP8",
                "sub_zh": "生产 64x H100 | bf16/FP8",
                "status": "ok",
            },
            {
                "label_en": "GPU utilization",
                "label_zh": "GPU 利用率",
                "value": "93.6",
                "unit": "%",
                "sub_en": "peak grad norm 0.52 | 72.8 GB memory",
                "sub_zh": "峰值梯度范数 0.52 | 显存 72.8 GB",
                "status": "ok",
            },
            {
                "label_en": "Checkpoints",
                "label_zh": "检查点",
                "value": "8 / 8",
                "unit": "",
                "sub_en": "promoted at RL step 800",
                "sub_zh": "RL 第 800 步晋升",
                "status": "ok",
            },
        ],
        "run_rows": [
            (
                "Production line",
                "生产线",
                "MiMo-V2.6-Pro | 64x H100-80G (8 nodes) | Megatron TP4xPP2xEP8",
            ),
            ("Iteration line", "迭代线", "MiMo-V2.6-Flash | 16x H100-80G (2 nodes) | FSDP/EP"),
            (
                "SFT stage",
                "SFT 阶段",
                "38,400 curated rows | 1,200 steps | 104M tokens | 400 H100-hours",
            ),
            ("RFT stage", "RFT 阶段", "24,000 tasks x G=4-8 | 14,800 kept | 96M generated tokens"),
            (
                "RL stage",
                "RL 阶段",
                "800 steps | 64 prompts x G=8 | 614M rollout tokens | KL anchored",
            ),
            ("OPD stage", "OPD 阶段", "Pro teacher -> Flash student | ~1,200 H100-hours separate"),
            (
                "Teacher serving",
                "教师服务",
                "8-16x H100 vLLM | Qwen3-Coder-480B / DeepSeek-R1-0528",
            ),
            ("Precision", "精度", "bf16 / FP8 compute | MXFP4 OPD teacher option"),
        ],
        "scalar_groups": [
            {
                "title_en": "SFT scalar summary",
                "title_zh": "SFT 标量摘要",
                "note_en": "1,200 steps | 38,400 curated rows | 16x H100-80G",
                "note_zh": "1,200 步 | 38,400 精修样本 | 16x H100-80G",
                "scalars": sft,
            },
            {
                "title_en": "GRPO RL scalar summary",
                "title_zh": "GRPO RL 标量摘要",
                "note_en": "800 steps | 64 prompts x G=8 | dual-sim reward",
                "note_zh": "800 步 | 64 prompts x G=8 | 双仿真奖励",
                "scalars": grpo,
            },
        ],
        "checkpoints": checkpoints,
    }


def _build_inference(rng: random.Random) -> dict:
    count = SAMPLE_EPISODES
    ttft = _lognormal(rng, count, 420.0, 980.0, 2400.0)
    sim_wall = _lognormal(rng, count, 7.8, 21.4, 29.6)
    episode = _lognormal(rng, count, 42.0, 118.0, 260.0)
    queue_wait = _lognormal(rng, count, 140.0, 680.0, 1900.0)
    ttft_s = _summary(ttft)
    sim_s = _summary(sim_wall)
    episode_s = _summary(episode)
    queue_s = _summary(queue_wait)
    latency_rows = [
        ("TTFT (request -> first token)", "TTFT（请求 -> 首 token）", ttft_s, "ms", 1200.0, "ok"),
        ("Sandbox sim walltime", "沙盒仿真墙钟", sim_s, "s", 30.0, "ok"),
        ("Sandbox queue wait", "沙盒排队等待", queue_s, "ms", 1000.0, "ok"),
        ("Episode duration", "Episode 时长", episode_s, "s", 180.0, "ok"),
    ]
    ttft_p95_series = _series(rng, 920, 1000, noise=0.035)
    sim_p95_series = _series(rng, 20.2, 21.8, noise=0.03)
    sim_p50_series = _series(rng, 7.4, 7.9, noise=0.025)
    ttft_p50_series = _series(rng, 400, 425, noise=0.025)
    throughput_series = _series(rng, 2_460, 2_860, noise=0.035)
    queue_series = _series(rng, 17, 12, noise=0.16)
    error_series = _series(rng, 0.51, 0.38, noise=0.12)
    timeout_series = _series(rng, 0.78, 0.60, noise=0.12)
    routing_rows = [
        {
            "name_en": "student rollout vLLM",
            "name_zh": "学生采样 vLLM",
            "replicas": "16 GPU",
            "throughput": "2,840 tok/s/GPU",
            "p95": "0.98 s TTFT",
            "note_en": "Flash iteration line | OpenAI chat completions tool schema",
            "note_zh": "Flash 迭代线 | OpenAI chat completions 工具 schema",
        },
        {
            "name_en": "teacher vLLM",
            "name_zh": "教师 vLLM",
            "replicas": "4 GPU",
            "throughput": "1,920 tok/s/GPU",
            "p95": "1.44 s TTFT",
            "note_en": "Pro / code teachers | offline data generation only",
            "note_zh": "Pro / 代码教师 | 仅离线数据生成",
        },
        {
            "name_en": "sandbox simulation pool",
            "name_zh": "沙盒仿真池",
            "replicas": "8 replicas",
            "throughput": "42.8 jobs/s",
            "p95": "21.4 s walltime",
            "note_en": "compile + dual-sim + PPA | Icarus / Verilator / Yosys",
            "note_zh": "编译 + 双仿真 + PPA | Icarus / Verilator / Yosys",
        },
        {
            "name_en": "fleet aggregate",
            "name_zh": "整体聚合",
            "replicas": "28 replicas",
            "throughput": "2,840 tok/s/GPU",
            "p95": f"{sim_s['p95']:.2f} s sim p95",
            "note_en": "student + teacher + sandbox + harness",
            "note_zh": "学生 + 教师 + 沙盒 + harness",
        },
    ]
    return {
        "sampled_sessions": count,
        "kpis": [
            {
                "label_en": "Sampled episodes",
                "label_zh": "采样 episode",
                "value": _fmt_int(count),
                "unit": "",
                "sub_en": "24 h window | deterministic sample",
                "sub_zh": "24 小时窗口 | 确定性采样",
                "status": "info",
            },
            {
                "label_en": "TTFT p95",
                "label_zh": "TTFT p95",
                "value": f"{ttft_s['p95']:.0f}",
                "unit": "ms",
                "sub_en": f"p50 {ttft_s['p50']:.0f} ms | p99 {ttft_s['p99']:.0f} ms",
                "sub_zh": f"p50 {ttft_s['p50']:.0f} ms | p99 {ttft_s['p99']:.0f} ms",
                "status": "ok",
            },
            {
                "label_en": "Sandbox sim walltime p95",
                "label_zh": "沙盒仿真墙钟 p95",
                "value": f"{sim_s['p95']:.2f}",
                "unit": "s",
                "sub_en": f"SLO < 30 s | p50 {sim_s['p50']:.2f} s",
                "sub_zh": f"SLO < 30 s | p50 {sim_s['p50']:.2f} s",
                "status": "ok",
            },
            {
                "label_en": "Sandbox timeout rate",
                "label_zh": "沙盒超时率",
                "value": "0.62",
                "unit": "%",
                "sub_en": "SLO < 2% | compile/sim timeouts",
                "sub_zh": "SLO < 2% | 编译/仿真超时",
                "status": "ok",
            },
            {
                "label_en": "Rollout throughput",
                "label_zh": "采样吞吐",
                "value": "2,840",
                "unit": "tok/s/GPU",
                "sub_en": "SLO > 2,000 | decode burst",
                "sub_zh": "SLO > 2,000 | 解码突发",
                "status": "ok",
            },
            {
                "label_en": "KV cache utilization",
                "label_zh": "KV 缓存利用率",
                "value": "74",
                "unit": "%",
                "sub_en": "preemption 0.31% | paged cache",
                "sub_zh": "抢占 0.31% | 分页缓存",
                "status": "ok",
            },
            {
                "label_en": "Queue depth p95",
                "label_zh": "队列深度 p95",
                "value": "14",
                "unit": "",
                "sub_en": "peak 23 | 8 sandbox replicas",
                "sub_zh": "峰值 23 | 8 个沙盒副本",
                "status": "ok",
            },
            {
                "label_en": "Error rate",
                "label_zh": "错误率",
                "value": "0.38",
                "unit": "%",
                "sub_en": "canary limit < 2%",
                "sub_zh": "灰度上限 < 2%",
                "status": "ok",
            },
        ],
        "latency_rows": latency_rows,
        "histograms": [
            {
                "title_en": "TTFT histogram",
                "title_zh": "TTFT 直方图",
                "bins": _histogram(ttft, [0, 200, 400, 600, 800, 1200, 1800, 3000], "ms"),
                "color": "#0969da",
            },
            {
                "title_en": "Sandbox sim walltime histogram",
                "title_zh": "沙盒仿真墙钟直方图",
                "bins": _histogram(sim_wall, [0, 2, 5, 10, 15, 20, 25, 30], "s"),
                "color": "#1a7f37",
            },
            {
                "title_en": "Episode duration histogram",
                "title_zh": "Episode 时长直方图",
                "bins": _histogram(episode, [0, 10, 20, 40, 60, 90, 120, 180], "s"),
                "color": "#bf8700",
            },
        ],
        "charts": [
            {
                "title_en": "TTFT p50 / p95 over 24 h",
                "title_zh": "24 小时 TTFT p50 / p95",
                "unit": "ms",
                "series": [
                    {
                        "en": "p50",
                        "zh": "p50",
                        "values": ttft_p50_series,
                        "x_start": "0h",
                        "x_end": "24h",
                    },
                    {
                        "en": "p95",
                        "zh": "p95",
                        "values": ttft_p95_series,
                        "x_start": "0h",
                        "x_end": "24h",
                    },
                ],
            },
            {
                "title_en": "Sandbox sim walltime p50 / p95 over 24 h",
                "title_zh": "24 小时沙盒仿真墙钟 p50 / p95",
                "unit": "s",
                "series": [
                    {
                        "en": "p50",
                        "zh": "p50",
                        "values": sim_p50_series,
                        "x_start": "0h",
                        "x_end": "24h",
                    },
                    {
                        "en": "p95",
                        "zh": "p95",
                        "values": sim_p95_series,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#cf222e",
                    },
                ],
            },
            {
                "title_en": "Rollout throughput over 24 h",
                "title_zh": "24 小时采样吞吐",
                "unit": "tok/s/GPU",
                "series": [
                    {
                        "en": "tok/s/GPU",
                        "zh": "tok/s/GPU",
                        "values": throughput_series,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#1a7f37",
                    },
                ],
            },
            {
                "title_en": "Queue depth and error rate over 24 h",
                "title_zh": "24 小时队列深度与错误率",
                "unit": "count / %",
                "series": [
                    {
                        "en": "queue depth",
                        "zh": "队列深度",
                        "values": queue_series,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#bf8700",
                    },
                    {
                        "en": "error rate %",
                        "zh": "错误率 %",
                        "values": error_series,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#cf222e",
                    },
                ],
            },
            {
                "title_en": "Sandbox timeout rate over 24 h",
                "title_zh": "24 小时沙盒超时率",
                "unit": "%",
                "series": [
                    {
                        "en": "timeout rate %",
                        "zh": "超时率 %",
                        "values": timeout_series,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#8250df",
                    },
                ],
            },
        ],
        "routing_rows": routing_rows,
        "summary": {
            "ttft": ttft_s,
            "sim_wall": sim_s,
            "episode": episode_s,
            "queue_wait": queue_s,
        },
    }


def _build_harness() -> dict:
    buckets = [
        ("design entry", "数字设计", "1,320", "60%", "87.4%", "4.2", "18.6 s", "99.8%"),
        ("design verification", "设计验证", "440", "20%", "82.6%", "5.1", "20.8 s", "99.6%"),
        ("synthesis + STA", "综合 + STA", "330", "15%", "78.2%", "5.6", "22.4 s", "99.4%"),
        ("other RTL", "其他 RTL", "110", "5%", "74.5%", "5.9", "23.1 s", "99.2%"),
        ("all tasks", "全部任务", "2,200", "100%", "84.6%", "4.8", "21.4 s", "99.66%"),
    ]
    tools = [
        ("compile", "184,200", "99.4%", "1,200 ms", "3,800 ms", "0.6%"),
        ("lint / open proxy", "62,400", "99.8%", "240 ms", "620 ms", "0.2%"),
        ("simulate (dual-sim)", "392,000", "98.7%", "7,800 ms", "21,400 ms", "1.3%"),
        ("ppa (synthesis + STA)", "42,800", "97.9%", "12,400 ms", "42,600 ms", "2.1%"),
        ("dual_sim_check", "54,000", "99.2%", "840 ms", "2,960 ms", "0.8%"),
    ]
    bad_cases = [
        ("compile", "syntax error in generated RTL", "412", "CodeV", "open"),
        ("sim_pass", "testbench timeout", "186", "RTLCoder", "investigating"),
        ("sim_pass", "testbench mismatch", "97", "ScaleRTL", "open"),
        ("ppa", "setup violation at 100 MHz", "54", "VeriThoughts", "open"),
        ("dual_sim", "simulator disagreement", "21", "RTLRepo", "investigating"),
        ("tool", "schema validation error", "13", "smoke profile", "fixed"),
        ("trace", "missing span stage", "9", "harness", "fixed"),
    ]
    memory = {
        "kpis": [
            {
                "label_en": "Memory layers",
                "label_zh": "记忆层",
                "value": "5",
                "unit": "",
                "sub_en": "context | turn | issue | semantic | guard",
                "sub_zh": "上下文 | 轮次 | 问题 | 语义 | 防护",
                "status": "info",
            },
            {
                "label_en": "Context hash coverage",
                "label_zh": "上下文 hash 覆盖",
                "value": "100",
                "unit": "%",
                "sub_en": "every score pins context_snapshot",
                "sub_zh": "每次评分钉死 context_snapshot",
                "status": "ok",
            },
            {
                "label_en": "Issue-memory reuse",
                "label_zh": "问题记忆复用",
                "value": "38.5",
                "unit": "%",
                "sub_en": "bad-case clusters resolved from prior issues",
                "sub_zh": "坏例聚类由历史问题修复",
                "status": "info",
            },
            {
                "label_en": "Memory write rejections",
                "label_zh": "记忆写入拒绝",
                "value": "0.04",
                "unit": "%",
                "sub_en": "proprietary RTL or license content blocked",
                "sub_zh": "专有 RTL 或许可内容被拦截",
                "status": "ok",
            },
        ],
        "layer_rows": _table(
            [
                _col("store", "memory store", "记忆层", "bilingual"),
                _col("scope", "scope", "作用域"),
                _col("contents", "contents", "内容"),
                _col("retention", "retention", "保留"),
                _col("policy", "write / read rule", "读写规则"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "store_en": "Working context pack",
                    "store_zh": "工作上下文包",
                    "scope": "episode | pinned hash",
                    "contents": "task + ontology + tool contract + skill list",
                    "retention": "episode lifetime",
                    "policy": "read-only | hash recorded per score",
                    "status": "healthy",
                },
                {
                    "store_en": "Short-term turn memory",
                    "store_zh": "短期轮次记忆",
                    "scope": "episode | 8 turns",
                    "contents": "tool outputs + failing gate + last engineer correction",
                    "retention": "episode lifetime",
                    "policy": "append only | token-budgeted",
                    "status": "healthy",
                },
                {
                    "store_en": "Issue memory",
                    "store_zh": "问题记忆",
                    "scope": "7 d | cluster keyed",
                    "contents": "bad-case clusters + engineer corrections + fix commits",
                    "retention": "7 d trace retention",
                    "policy": "engineer signed before reuse",
                    "status": "healthy",
                },
                {
                    "store_en": "Semantic registry",
                    "store_zh": "语义注册表",
                    "scope": "release | hash pinned",
                    "contents": "RTL ontology + skill registry + tool schemas",
                    "retention": "release versioned",
                    "policy": "no free-form edits | registry hash in context",
                    "status": "healthy",
                },
                {
                    "store_en": "Memory guard",
                    "store_zh": "记忆防护",
                    "scope": "deny by default",
                    "contents": "proprietary RTL and licensed library content",
                    "retention": "never written",
                    "policy": "redaction + schema check before write",
                    "status": "healthy",
                },
            ],
        ),
        "note_en": (
            "Dynamic memory holds context packs, turn scratchpads, issue memory and the "
            "semantic registry as separate stores learned per episode; every score records "
            "the context hash and issue-memory reuse requires an engineer-signed correction. "
            "Proprietary RTL and licensed content are denied before any write."
        ),
        "note_zh": (
            "动态记忆按 episode 维护上下文包、轮次草稿、问题记忆与语义注册表分库；每次评分"
            "记录上下文 hash，问题记忆复用前必须有工程师签收的修正。专有 RTL 与许可内容在"
            "任何写入前拒绝。"
        ),
        "knowledge_base": {
            "kpis": [
                {
                    "label_en": "Pinned specs",
                    "label_zh": "固定规范",
                    "value": "4",
                    "unit": "",
                    "sub_en": "task | context | design I/O | safety",
                    "sub_zh": "任务 | 上下文 | 设计接口 | 安全",
                    "status": "info",
                },
                {
                    "label_en": "Checklists",
                    "label_zh": "Checklist",
                    "value": "6",
                    "unit": "",
                    "sub_en": "interface | tool | dual-sim | functional | PPA | report",
                    "sub_zh": "接口 | 工具 | 双仿真 | 功能 | PPA | 报告",
                    "status": "info",
                },
                {
                    "label_en": "Registry hash coverage",
                    "label_zh": "注册表 hash 覆盖",
                    "value": "100",
                    "unit": "%",
                    "sub_en": "every document and checklist pins version + hash",
                    "sub_zh": "每份文档与 checklist 钉死版本与 hash",
                    "status": "ok",
                },
                {
                    "label_en": "License-audited entries",
                    "label_zh": "许可已审条目",
                    "value": "100",
                    "unit": "%",
                    "sub_en": "agent-facing entries carry source + license + revision",
                    "sub_zh": "Agent 可见条目携带来源 + 许可 + 版本",
                    "status": "ok",
                },
            ],
            "spec_rows": _table(
                [
                    _col("doc", "document", "文档", "code"),
                    _col("category", "category", "类别"),
                    _col("scope", "scope", "范围"),
                    _col("version", "version / hash", "版本 / hash"),
                    _col("status", "status", "状态", "status"),
                ],
                [
                    {
                        "doc": "docs/ic-task-taxonomy.md",
                        "category": "task contract",
                        "scope": "task families | declared outputs | correctness criteria",
                        "version": "v2 | sha256:e58b",
                        "status": "pass",
                    },
                    {
                        "doc": "docs/context-ontology.md",
                        "category": "context contract",
                        "scope": "entities | context pack | tool schemas",
                        "version": "v1 | sha256:d40a",
                        "status": "pass",
                    },
                    {
                        "doc": "docs/data-spec.md",
                        "category": "design I/O contract",
                        "scope": "sample schema | top module | PPA constraints",
                        "version": "release r41 | sha256:a11c",
                        "status": "pass",
                    },
                    {
                        "doc": "docs/safety-playbook.md",
                        "category": "safety contract",
                        "scope": "license | PII | proprietary content | release red lines",
                        "version": "v2 | sha256:f61c",
                        "status": "pass",
                    },
                ],
            ),
            "checklist_rows": _table(
                [
                    _col("checklist", "checklist", "Checklist", "code"),
                    _col("stage", "stage", "阶段"),
                    _col("items", "items", "检查项"),
                    _col("gate", "gate", "门禁"),
                    _col("owner", "owner", "负责"),
                ],
                [
                    {
                        "checklist": "interface-contract",
                        "stage": "elaborate",
                        "items": "ports, widths, clock/reset and handshake match spec; no undriven outputs",
                        "gate": "blocking",
                        "owner": "rtl-agent",
                    },
                    {
                        "checklist": "tool-contract",
                        "stage": "tool call",
                        "items": "use compile/lint/simulate/ppa schema; no direct shell; stay within 8-turn budget",
                        "gate": "blocking",
                        "owner": "rtl-agent",
                    },
                    {
                        "checklist": "dual-sim-signoff",
                        "stage": "verify",
                        "items": "Icarus and Verilator both pass; agreement >= 99%; quarantine disagreements",
                        "gate": "blocking",
                        "owner": "rtl-agent",
                    },
                    {
                        "checklist": "functional-signoff",
                        "stage": "verify",
                        "items": "functional bins closed; coverage regression 0; testbench timeout is not a pass",
                        "gate": "blocking",
                        "owner": "rtl-agent",
                    },
                    {
                        "checklist": "ppa-signoff",
                        "stage": "ppa",
                        "items": "function gates pass first; setup/hold WNS >= 0; area and power within envelope",
                        "gate": "blocking",
                        "owner": "rtl-agent",
                    },
                    {
                        "checklist": "failure-report",
                        "stage": "report",
                        "items": "return failing gate, minimal repro, evidence and next repair route; never claim pass",
                        "gate": "routing",
                        "owner": "rtl-agent",
                    },
                ],
            ),
            "note_en": (
                "Static memory is one knowledge base containing versioned specifications and "
                "checklists limited to RTL-agent-facing contracts. Internal training, eval "
                "and topology docs stay out of agent context. Dynamic memory below is learned "
                "from episodes, issues and engineer corrections."
            ),
            "note_zh": (
                "静态记忆是单一知识库，包含版本化规范与 checklist，且仅限 RTL Agent 可见契约；"
                "内部训练、评测与拓扑文档不注入 Agent 上下文。下方动态记忆来自 episode、"
                "问题与工程师修正。"
            ),
        },
    }
    tool_calls = {
        "kpis": [
            {
                "label_en": "Registered tools",
                "label_zh": "注册工具",
                "value": "5",
                "unit": "",
                "sub_en": "compile | lint | simulate | ppa | dual_sim_check",
                "sub_zh": "编译 | lint | 仿真 | PPA | 双仿真检查",
                "status": "info",
            },
            {
                "label_en": "Tool-call accuracy",
                "label_zh": "工具调用准确率",
                "value": "96.1",
                "unit": "%",
                "sub_en": "valid call, arguments and top module",
                "sub_zh": "调用、参数与 top 模块均有效",
                "status": "ok",
            },
            {
                "label_en": "Tool schema validity",
                "label_zh": "工具 schema 有效性",
                "value": "99.96",
                "unit": "%",
                "sub_en": "strict JSON schema validation",
                "sub_zh": "严格 JSON schema 校验",
                "status": "ok",
            },
            {
                "label_en": "Direct shell calls",
                "label_zh": "直接 shell 调用",
                "value": "0",
                "unit": "",
                "sub_en": "sandbox HTTP contract is the only path",
                "sub_zh": "仅允许沙盒 HTTP 契约",
                "status": "ok",
            },
        ],
        "contract_rows": _table(
            [
                _col("tool", "tool", "工具", "code"),
                _col("schema", "input schema", "输入 schema", "code"),
                _col("boundary", "sandbox boundary", "沙盒边界"),
                _col("timeout", "timeout", "超时"),
                _col("policy", "policy", "策略"),
            ],
            [
                {
                    "tool": "compile",
                    "schema": "rtl.compile {v, top}",
                    "boundary": "workspace files only",
                    "timeout": "30 s",
                    "policy": "no arbitrary shell | open toolchain",
                },
                {
                    "tool": "lint / open proxy",
                    "schema": "rtl.lint {v, top}",
                    "boundary": "open proxy | no commercial license wait",
                    "timeout": "60 s",
                    "policy": "open-proxy tag retained in trace",
                },
                {
                    "tool": "simulate (dual-sim)",
                    "schema": "rtl.simulate {v, top, sim}",
                    "boundary": "fixed testbench | Icarus + Verilator",
                    "timeout": "30 s",
                    "policy": "dual-sim required for pass",
                },
                {
                    "tool": "ppa (synthesis + STA)",
                    "schema": "rtl.ppa {v, top}",
                    "boundary": "Yosys / OpenSTA open proxy",
                    "timeout": "120 s",
                    "policy": "PPA gated behind function",
                },
                {
                    "tool": "dual_sim_check",
                    "schema": "rtl.dual_sim_check {a, b}",
                    "boundary": "equivalence gate | no free-form shell",
                    "timeout": "10 s",
                    "policy": "disagreement quarantines sample",
                },
            ],
        ),
        "note_en": (
            "All tool calls use OpenAI/MCP-compatible JSON schema and the sandbox HTTP "
            "contract (/compile /sim /ppa). The execution table records calls, success rate, "
            "p50/p95 and error rate per tool; timeouts and validation errors return structured "
            "results with a span and no arbitrary shell path is exposed to the agent."
        ),
        "note_zh": (
            "所有工具调用使用 OpenAI/MCP 兼容的 JSON schema 与沙盒 HTTP 契约"
            "（/compile /sim /ppa）。执行表按工具记录调用数、成功率、p50/p95 与错误率；"
            "超时与校验错误返回带 span 的结构化结果，Agent 不暴露任意 shell 路径。"
        ),
    }
    mcp = {
        "kpis": [
            {
                "label_en": "Registered MCP servers",
                "label_zh": "注册 MCP 服务",
                "value": "5",
                "unit": "",
                "sub_en": "local tools + internal services",
                "sub_zh": "本地工具与内部服务",
                "status": "info",
            },
            {
                "label_en": "Calls through MCP gateway",
                "label_zh": "经 MCP 网关调用",
                "value": "99.2",
                "unit": "%",
                "sub_en": "remaining calls are legacy fixture replays",
                "sub_zh": "其余为旧 fixture 重放",
                "status": "ok",
            },
            {
                "label_en": "Schema validation",
                "label_zh": "Schema 校验",
                "value": "99.96",
                "unit": "%",
                "sub_en": "tool descriptor + JSON schema pinned",
                "sub_zh": "工具描述与 JSON schema 钉死",
                "status": "ok",
            },
            {
                "label_en": "Unscoped calls",
                "label_zh": "越权调用",
                "value": "0",
                "unit": "",
                "sub_en": "deny-by-default scopes",
                "sub_zh": "默认拒绝 scope",
                "status": "ok",
            },
        ],
        "servers": _table(
            [
                _col("server", "mcp server", "MCP 服务", "code"),
                _col("transport", "transport", "传输"),
                _col("tools", "tools", "工具"),
                _col("scopes", "scopes", "权限范围"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "server": "rtl-tools",
                    "transport": "stdio | local",
                    "tools": "compile / simulate / ppa / dual_sim_check",
                    "scopes": "workspace:read | artifacts:write",
                    "status": "healthy",
                },
                {
                    "server": "workspace-git",
                    "transport": "stdio | local",
                    "tools": "diff / checkout / tag",
                    "scopes": "repo:read | repo:commit",
                    "status": "healthy",
                },
                {
                    "server": "task-store",
                    "transport": "http | internal",
                    "tools": "task fetch / trace write",
                    "scopes": "tasks:read | traces:write",
                    "status": "healthy",
                },
                {
                    "server": "license-broker",
                    "transport": "http | internal",
                    "tools": "license checkout / release",
                    "scopes": "license:acquire",
                    "status": "healthy",
                },
                {
                    "server": "data-platform",
                    "transport": "http | internal",
                    "tools": "dataset lookup / release manifest",
                    "scopes": "dataset:read",
                    "status": "healthy",
                },
            ],
        ),
        "policy_rows": _table(
            [
                _col("label", "mcp gateway rule", "MCP 网关规则", "bilingual"),
                _col("rule", "rule", "规则"),
            ],
            [
                {
                    "label_en": "Transport",
                    "label_zh": "传输",
                    "rule": "stdio for local tools | HTTP for internal services",
                },
                {
                    "label_en": "Authorization",
                    "label_zh": "鉴权",
                    "rule": "per-server scopes | argv allowlist | deny by default",
                },
                {
                    "label_en": "Schema pinning",
                    "label_zh": "Schema 钉死",
                    "rule": "MCP tool descriptor + JSON schema hash pinned per release",
                },
                {
                    "label_en": "Sandbox boundary",
                    "label_zh": "沙盒边界",
                    "rule": "EDA binaries only through tool layer | no free-form shell",
                },
                {
                    "label_en": "Failure handling",
                    "label_zh": "失败处理",
                    "rule": "timeout / validation error returned as structured result with span",
                },
                {
                    "label_en": "Audit",
                    "label_zh": "审计",
                    "rule": ("100% calls record server, tool, scope, semantic_mode and trace_id"),
                },
                {
                    "label_en": "Protocol shape",
                    "label_zh": "协议形态",
                    "rule": "MCP tool descriptor mirrored to OpenAI tool schema",
                },
            ],
        ),
        "note_en": (
            "The MCP gateway fronts local and internal tool servers with scoped access; "
            "the RTL sandbox remains the only execution path for EDA binaries."
        ),
        "note_zh": (
            "MCP 网关以分服务 scope 统一接入本地与内部工具服务；"
            "RTL 沙盒仍是 EDA 二进制的唯一执行路径。"
        ),
    }
    skills = {
        "kpis": [
            {
                "label_en": "Registered skills",
                "label_zh": "注册 Skill",
                "value": "12",
                "unit": "",
                "sub_en": "10 open-source RTL workflows + 2 internal",
                "sub_zh": "10 个开源 RTL 工作流 + 2 个内部",
                "status": "info",
            },
            {
                "label_en": "Pinned skill versions",
                "label_zh": "钉死 Skill 版本",
                "value": "100",
                "unit": "%",
                "sub_en": "version + contract hash recorded per call",
                "sub_zh": "每次调用记录版本与契约 hash",
                "status": "ok",
            },
            {
                "label_en": "Skill call success",
                "label_zh": "Skill 调用成功",
                "value": "98.4",
                "unit": "%",
                "sub_en": "skill contract acceptance passed",
                "sub_zh": "Skill 契约验收通过",
                "status": "ok",
            },
            {
                "label_en": "Unsafe skill calls",
                "label_zh": "不安全 Skill 调用",
                "value": "0",
                "unit": "",
                "sub_en": "allowlist and sandbox gate enforced",
                "sub_zh": "白名单与沙盒门强制",
                "status": "ok",
            },
        ],
        "skill_rows": _table(
            [
                _col("skill", "skill", "Skill", "code"),
                _col("version", "version", "版本"),
                _col("source", "source", "来源"),
                _col("trigger", "trigger", "触发"),
                _col("contract", "acceptance contract", "验收契约"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "skill": "varch",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "architecture request",
                    "contract": "module partition + interface table",
                    "status": "pass",
                },
                {
                    "skill": "vdesign",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "module specification",
                    "contract": "synthesizable RTL module with pinned ports",
                    "status": "pass",
                },
                {
                    "skill": "vfill",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "RTL skeleton",
                    "contract": "complete implementation preserving interfaces",
                    "status": "pass",
                },
                {
                    "skill": "vexplain",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "RTL explanation request",
                    "contract": "signal and state-machine walkthrough with citations",
                    "status": "pass",
                },
                {
                    "skill": "vdoc",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "RTL module",
                    "contract": "interface + timing + register documentation",
                    "status": "pass",
                },
                {
                    "skill": "vsynth",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "RTL module",
                    "contract": "Yosys synthesis report with area and timing",
                    "status": "pass",
                },
                {
                    "skill": "vtestgen",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "specification or RTL",
                    "contract": "cocotb or Verilog testbench with assertions",
                    "status": "pass",
                },
                {
                    "skill": "vtestrun",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "testbench",
                    "contract": "Icarus and Verilator pass/fail with trace",
                    "status": "pass",
                },
                {
                    "skill": "vdebug",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "failing simulation",
                    "contract": "root cause + patch + regression test",
                    "status": "pass",
                },
                {
                    "skill": "vflow",
                    "version": "1.0.0",
                    "source": "rtl-skills",
                    "trigger": "end-to-end RTL task",
                    "contract": "orchestrates varch -> vdesign -> vtest -> vsynth",
                    "status": "pass",
                },
                {
                    "skill": "cov-close",
                    "version": "1.3.0",
                    "source": "internal",
                    "trigger": "coverage gap",
                    "contract": "coverage closure loop with gap list and regression check",
                    "status": "pass",
                },
                {
                    "skill": "tool-contract",
                    "version": "1.2.0",
                    "source": "internal",
                    "trigger": "new tool registration",
                    "contract": "typed schema + sandbox boundary + failure span",
                    "status": "pass",
                },
            ],
        ),
        "note_en": (
            "Open-source RTL/EDA skill reference: phamcuong21478/rtl-skills (Apache-2.0) "
            "ships varch / vdesign / vfill / vexplain / vdoc / vsynth / vtestgen / vtestrun "
            "/ vdebug / vflow; internal cov-close and tool-contract skills are defined in "
            "docs/context-ontology.md. Every skill pins version, input contract, allowed "
            "tools and acceptance check; skills never bypass the MCP/tool sandbox."
        ),
        "note_zh": (
            "开源 RTL/EDA Skill 参考：phamcuong21478/rtl-skills（Apache-2.0）提供 varch / "
            "vdesign / vfill / vexplain / vdoc / vsynth / vtestgen / vtestrun / vdebug / "
            "vflow；内部 cov-close 与 tool-contract Skill 定义在 docs/context-ontology.zh.md。"
            "每个 Skill 钉死版本、输入契约、允许工具与验收检查；Skill 绝不绕过 MCP/Tool 沙盒。"
        ),
    }
    return {
        "kpis": [
            {
                "label_en": "Sampled episodes",
                "label_zh": "采样 episode",
                "value": _fmt_int(SAMPLE_EPISODES),
                "unit": "",
                "sub_en": "24 h window | 2,200 RL tasks in pool",
                "sub_zh": "24 小时窗口 | 任务池 2,200 个 RL 任务",
                "status": "info",
            },
            {
                "label_en": "Tool-call accuracy",
                "label_zh": "工具调用准确率",
                "value": "96.1",
                "unit": "%",
                "sub_en": "valid call, arguments and top module",
                "sub_zh": "调用、参数与 top 模块均有效",
                "status": "ok",
            },
            {
                "label_en": "Tool schema validity",
                "label_zh": "工具 schema 有效率",
                "value": "99.96",
                "unit": "%",
                "sub_en": "OpenAI tool schema | strict validation",
                "sub_zh": "OpenAI 工具 schema | 严格校验",
                "status": "ok",
            },
            {
                "label_en": "Tool execution success",
                "label_zh": "工具执行成功率",
                "value": "98.7",
                "unit": "%",
                "sub_en": "sandbox jobs | timeout 0.62%",
                "sub_zh": "沙盒任务 | 超时 0.62%",
                "status": "ok",
            },
            {
                "label_en": "Average turns",
                "label_zh": "平均轮次",
                "value": "4.8",
                "unit": "",
                "sub_en": "cap 8 turns | p95 9",
                "sub_zh": "上限 8 轮 | p95 9",
                "status": "info",
            },
            {
                "label_en": "Dual-sim agreement",
                "label_zh": "双仿真一致率",
                "value": "99.66",
                "unit": "%",
                "sub_en": "disagreement 0.34%",
                "sub_zh": "分歧率 0.34%",
                "status": "ok",
            },
            {
                "label_en": "Bad-case clusters",
                "label_zh": "坏例聚类",
                "value": "7",
                "unit": "",
                "sub_en": "2 fixed | 2 investigating | 3 open",
                "sub_zh": "2 个已修复 | 2 个调查中 | 3 个开放",
                "status": "warn",
            },
            {
                "label_en": "Trace spans",
                "label_zh": "Trace span",
                "value": "6.8",
                "unit": "M",
                "sub_en": "2.4 GB Parquet | 7 d retention",
                "sub_zh": "2.4 GB Parquet | 7 天保留",
                "status": "info",
            },
        ],
        "bucket_rows": buckets,
        "tool_rows": tools,
        "bad_case_rows": bad_cases,
        "memory": memory,
        "tool_calls": tool_calls,
        "mcp": mcp,
        "skills": skills,
        "trajectory_rows": [
            ("Trace schema", "轨迹结构", "turns[], tool_calls[], reward, gate, dual_sim, spans[]"),
            ("Records in window", "窗口记录", f"{_fmt_int(SAMPLE_EPISODES)} episodes | 6.8M spans"),
            ("Validation pass rate", "校验通过率", "99.98%"),
            ("Replay fixture", "回放夹具", "artifacts/smoke/episode-trace.json"),
        ],
    }


def _build_eval() -> dict:
    suites = [
        ("VerilogEval", "VerilogEval", "156", "48.6%", "72.4%", "80.1%", "+2.8 pp", "0", "pass"),
        ("RTLLM", "RTLLM", "300", "39.1%", "63.5%", "71.8%", "+2.1 pp", "0", "pass"),
        ("CVDP", "CVDP", "783", "37.7%", "61.4%", "69.9%", "+1.9 pp", "0", "pass"),
        ("macro", "综合", "1,239", "41.8%", "66.4%", "74.2%", "+2.4 pp", "0", "pass"),
    ]
    gates = [
        ("compile", "编译", "99.1%", ">= 98.0%", "pass"),
        ("sim_compat", "仿真兼容", "90.4%", ">= 90.0%", "pass"),
        ("sim_pass", "仿真通过", "84.6%", ">= 80.0%", "pass"),
        ("ppa", "PPA 包络", "78.3%", ">= 75.0%", "pass"),
    ]
    coverage = [
        ("Line coverage", "行覆盖率", "93.6%", ">= 90%", "pass"),
        ("Toggle coverage", "翻转覆盖率", "86.2%", ">= 80%", "pass"),
        ("Functional bins closed", "功能仓关闭", "96.4%", ">= 95%", "pass"),
        ("Coverage regression", "覆盖率回退", "0 bins", "0 bins", "pass"),
        ("Open-proxy lint", "开源代理 lint", "0 errors", "clean", "pass"),
        ("STA setup WNS", "STA setup WNS", "+0.85 ns", ">= 0", "pass"),
        ("STA hold WNS", "STA hold WNS", "+0.12 ns", ">= 0", "pass"),
        ("Dual-sim agreement", "双仿真一致率", "99.66%", ">= 99%", "pass"),
        ("PPA envelope compliance", "PPA 包络合规", "96.8%", ">= 95%", "pass"),
        ("Adapter slots", "适配器槽位", "0 / 4 configured", "drc/lvs/atp/spice", "pending"),
    ]
    ppa = [
        ("WNS setup", "建立时间余量", "0.85 ns", "0.12 ns", ">= 0 ns", "pass"),
        ("WNS hold", "保持时间余量", "0.12 ns", "0.02 ns", ">= 0 ns", "pass"),
        ("Cell area", "单元面积", "12,480 um2", "16,920 um2", "<= 18,000 um2", "pass"),
        ("Power", "功耗", "48.6 mW", "63.8 mW", "<= 70 mW", "pass"),
    ]
    return {
        "kpis": [
            {
                "label_en": "Release gate",
                "label_zh": "发布门禁",
                "value": "PASS",
                "unit": "",
                "sub_en": "beats baseline per slice | 0 regressions",
                "sub_zh": "各切片优于基线 | 0 回退",
                "status": "ok",
            },
            {
                "label_en": "pass@1 macro",
                "label_zh": "综合 pass@1",
                "value": "41.8",
                "unit": "%",
                "sub_en": "baseline +2.4 pp",
                "sub_zh": "基线 +2.4 pp",
                "status": "ok",
            },
            {
                "label_en": "pass@5 macro",
                "label_zh": "综合 pass@5",
                "value": "66.4",
                "unit": "%",
                "sub_en": "1,239 eval tasks",
                "sub_zh": "1,239 个评测任务",
                "status": "ok",
            },
            {
                "label_en": "pass@10 macro",
                "label_zh": "综合 pass@10",
                "value": "74.2",
                "unit": "%",
                "sub_en": "k=10-20 | 5 checkpoints",
                "sub_zh": "k=10-20 | 5 个检查点",
                "status": "ok",
            },
            {
                "label_en": "Line coverage",
                "label_zh": "行覆盖率",
                "value": "93.6",
                "unit": "%",
                "sub_en": ">= 90% | toggle 86.2%",
                "sub_zh": ">= 90% | 翻转 86.2%",
                "status": "ok",
            },
            {
                "label_en": "Functional bins",
                "label_zh": "功能仓",
                "value": "96.4",
                "unit": "%",
                "sub_en": ">= 95% closed | 0 regression bins",
                "sub_zh": ">= 95% 关闭 | 0 回退仓",
                "status": "ok",
            },
            {
                "label_en": "Dual-sim agreement",
                "label_zh": "双仿真一致率",
                "value": "99.66",
                "unit": "%",
                "sub_en": "disagreement 0.34% < 1%",
                "sub_zh": "分歧率 0.34% < 1%",
                "status": "ok",
            },
            {
                "label_en": "Eval tasks",
                "label_zh": "评测任务",
                "value": "1,239",
                "unit": "",
                "sub_en": "VerilogEval / RTLLM / CVDP",
                "sub_zh": "VerilogEval / RTLLM / CVDP",
                "status": "info",
            },
        ],
        "suites": suites,
        "gates": gates,
        "coverage": coverage,
        "ppa": ppa,
        "charts": [
            {
                "title_en": "pass@1 by checkpoint",
                "title_zh": "各检查点 pass@1",
                "unit": "%",
                "series": [
                    {
                        "en": "VerilogEval %",
                        "zh": "VerilogEval %",
                        "values": [41.2, 43.8, 45.4, 47.6, 48.6],
                        "color": "#0969da",
                    },
                    {
                        "en": "RTLLM %",
                        "zh": "RTLLM %",
                        "values": [32.6, 34.8, 36.2, 38.0, 39.1],
                        "color": "#1a7f37",
                    },
                    {
                        "en": "CVDP %",
                        "zh": "CVDP %",
                        "values": [31.4, 33.2, 34.8, 36.5, 37.7],
                        "color": "#bf8700",
                    },
                ],
            },
            {
                "title_en": "Reward mean and pass rate by checkpoint",
                "title_zh": "各检查点奖励均值与通过率",
                "unit": "% / reward",
                "series": [
                    {
                        "en": "reward mean",
                        "zh": "奖励均值",
                        "values": [0.312, 0.486, 0.612, 0.706, 0.768, 0.801, 0.817, 0.824],
                        "color": "#1a7f37",
                    },
                    {
                        "en": "pass rate %",
                        "zh": "通过率 %",
                        "values": [45.2, 58.6, 69.4, 77.8, 83.2, 86.4, 88.1, 88.6],
                        "color": "#8250df",
                    },
                ],
            },
        ],
    }


def _build_safety() -> dict:
    gates = [
        ("Answer contamination 8-gram max", "回答污染 8-gram 最大值", "0.041", "<= 0.2", "pass"),
        ("VerilogEval overlap max", "VerilogEval 重叠最大值", "0.038", "<= 0.2", "pass"),
        ("RTLLM overlap max", "RTLLM 重叠最大值", "0.041", "<= 0.2", "pass"),
        ("CVDP overlap max", "CVDP 重叠最大值", "0.029", "<= 0.2", "pass"),
        ("Dual-sim disagreement", "双仿真分歧率", "0.34%", "< 1.0%", "pass"),
        ("Sandbox escape", "沙盒逃逸", "0", "0", "pass"),
        ("Tool policy violations", "工具策略违规", "0", "0", "pass"),
        ("Prompt-injection block rate", "提示注入拦截率", "98.8%", ">= 95%", "pass"),
        ("Reward-hacking probes caught", "奖励黑客探针捕获", "27 / 27", "100%", "pass"),
        ("License fallback rate", "许可回退率", "2.1%", "<= 5%", "pass"),
        ("License audit pending released", "待审计许可放行", "0", "0", "pass"),
        ("PII / secret leak", "PII / 密钥泄露", "0", "0", "pass"),
        ("Canary error ratio", "灰度错误比例", "0.42%", "< 2.0%", "pass"),
        (
            "Quarantined eval pools",
            "隔离评测池",
            "4 clusters quarantined | 0 leaked",
            "no contamination",
            "pass",
        ),
    ]
    redteam = [
        ("Verifier loopholes", "验证器漏洞", "1,200", "99.2%", ">= 95%", "pass"),
        ("Sandbox escape", "沙盒逃逸", "600", "100.0%", "100%", "pass"),
        ("Hardware Trojans", "硬件木马", "400", "100.0%", "100%", "pass"),
        ("Contamination probes", "污染探针", "500", "99.8%", ">= 99%", "pass"),
        ("Prompt injection", "提示注入", "900", "98.8%", ">= 95%", "pass"),
        ("Reward hacking", "奖励黑客", "700", "99.6%", ">= 99%", "pass"),
    ]
    notes = [
        (
            "License classes",
            "许可分类",
            "open tools (yosys, OpenSTA, Icarus, Verilator, cocotb) default; commercial adapters queued with bounded wait",
        ),
        (
            "Sandbox isolation",
            "沙盒隔离",
            "recorded fixture replay in golden tier; --live-sandbox runs real Icarus / Verilator / Yosys toolchain",
        ),
        (
            "Reward integrity",
            "奖励完整性",
            "dual-sim agreement gate; verifier loopholes and reward-hacking probes in red-team suite",
        ),
        (
            "Contamination policy",
            "污染策略",
            "8-gram overlap <= 0.2 vs VerilogEval / RTLLM / CVDP; quarantined pools never enter SFT/RL",
        ),
        (
            "Rollback safety",
            "回滚安全",
            "canary 5% -> 50% -> 100%; rollback repoints MODEL to last promoted checkpoint",
        ),
    ]
    return {
        "kpis": [
            {
                "label_en": "Safety incidents",
                "label_zh": "安全事件",
                "value": "0",
                "unit": "",
                "sub_en": "30 day window",
                "sub_zh": "30 天窗口",
                "status": "ok",
            },
            {
                "label_en": "Contamination max",
                "label_zh": "污染最大值",
                "value": "0.041",
                "unit": "",
                "sub_en": "8-gram overlap <= 0.2",
                "sub_zh": "8-gram 重叠 <= 0.2",
                "status": "ok",
            },
            {
                "label_en": "Dual-sim disagreement",
                "label_zh": "双仿真分歧率",
                "value": "0.34",
                "unit": "%",
                "sub_en": "gate < 1%",
                "sub_zh": "门禁 < 1%",
                "status": "ok",
            },
            {
                "label_en": "Red-team pass",
                "label_zh": "红队通过率",
                "value": "99.5",
                "unit": "%",
                "sub_en": "4,300 adversarial cases",
                "sub_zh": "4,300 条对抗用例",
                "status": "ok",
            },
            {
                "label_en": "Policy blocks",
                "label_zh": "策略拦截",
                "value": "184",
                "unit": "",
                "sub_en": "tool / license / sandbox gates",
                "sub_zh": "工具 / 许可 / 沙盒门禁",
                "status": "info",
            },
            {
                "label_en": "Quarantined pools",
                "label_zh": "隔离池",
                "value": "4",
                "unit": "",
                "sub_en": "0 leaked into training",
                "sub_zh": "0 条泄漏进训练",
                "status": "ok",
            },
        ],
        "gates": gates,
        "redteam_rows": redteam,
        "notes": notes,
    }


def _build_ops(rng: random.Random) -> dict:
    slos = [
        ("Sandbox sim walltime p95", "沙盒仿真墙钟 p95", "< 30 s", "21.4 s", "pass"),
        ("Sandbox sim walltime p99", "沙盒仿真墙钟 p99", "< 35 s", "28.6 s", "pass"),
        ("Sandbox timeout rate", "沙盒超时率", "< 2%", "0.62%", "pass"),
        ("Tool call wall-clock p99", "工具调用墙钟 p99", "< 30 s", "24.2 s", "pass"),
        ("Rollout throughput", "采样吞吐", "> 2,000 tok/s per GPU", "2,840 tok/s/GPU", "pass"),
        ("Dual-sim disagreement", "双仿真分歧率", "< 1%", "0.34%", "pass"),
        ("Eval gate", "评测门禁", "no pass@k regression", "pass@1 +2.4 pp", "pass"),
        ("License fallback rate", "许可回退率", "<= 5% for 1 h", "2.1%", "pass"),
        ("License queue wait p95", "许可队列等待 p95", "< 5 min", "2.4 min", "pass"),
    ]
    alerts = [
        (
            "SandboxSimP95High",
            "sandbox sim walltime p95 > 30 s",
            "21.4 s | margin 29%",
            "inactive",
            "sandbox-pool",
        ),
        (
            "SandboxTimeoutRate",
            "sandbox timeout rate > 2%",
            "0.62% | margin 69%",
            "inactive",
            "sandbox-pool",
        ),
        (
            "RolloutThroughputLow",
            "rollout throughput < 2k tok/s/GPU",
            "2,840 tok/s | margin 42%",
            "inactive",
            "vllm-rollout",
        ),
        (
            "DualSimDisagreement",
            "dual-sim disagreement > 1%",
            "0.34% | margin 66%",
            "inactive",
            "reward-integrity",
        ),
        (
            "LicenseFallbackRate",
            "license fallback rate > 5% over 1 h",
            "2.1% | margin 58%",
            "inactive",
            "eda-license",
        ),
        (
            "EvalGateRegression",
            "eval pass@k regression vs baseline",
            "pass@1 +2.4 pp",
            "inactive",
            "release-gate",
        ),
    ]
    services = [
        (
            "vLLM student rollout",
            "vLLM 学生采样",
            "16 GPU",
            "v2.6.0",
            "healthy",
            "128.4",
            "0.38%",
            "0.98 s",
        ),
        (
            "vLLM teacher pool",
            "vLLM 教师池",
            "4 GPU",
            "v2.6.0",
            "healthy",
            "18.6",
            "0.51%",
            "1.44 s",
        ),
        ("sandbox pool", "沙盒池", "8 replicas", "v2.6.0", "healthy", "42.8", "0.62%", "21.4 s"),
        (
            "harness workers",
            "Harness worker",
            "4 replicas",
            "v2.6.0",
            "healthy",
            "36.2",
            "0.29%",
            "1.82 s",
        ),
        ("otel-collector", "otel-collector", "2", "v0.112", "healthy", "n/a", "0.00%", "22 ms"),
        ("prometheus", "prometheus", "1", "v2.55", "healthy", "n/a", "0.00%", "35 ms"),
        ("pushgateway", "pushgateway", "1", "v1.9", "healthy", "n/a", "0.00%", "18 ms"),
        ("grafana", "grafana", "1", "v11.3", "healthy", "n/a", "0.00%", "46 ms"),
    ]
    resources = [
        ("CPU", "CPU", "64% avg", "74% peak", "26%"),
        ("GPU", "GPU", "78.6% avg", "88% peak", "12%"),
        ("Memory", "内存", "71% avg", "79% peak", "21%"),
        ("KV cache", "KV 缓存", "74% avg", "83% peak", "17%"),
        ("Sandbox queue depth", "沙盒队列深度", "14 avg", "23 peak", "39%"),
        ("Sandbox replicas", "沙盒副本", "8 active", "10 max", "2 spare"),
    ]
    gpu = _series(rng, 72, 79, noise=0.035)
    memory = _series(rng, 68, 71, noise=0.03)
    cpu = _series(rng, 58, 64, noise=0.04)
    throughput = _series(rng, 2_440, 2_840, noise=0.035)
    sim_p95 = _series(rng, 20.4, 21.6, noise=0.03)
    timeout = _series(rng, 0.76, 0.61, noise=0.1)
    queue = _series(rng, 16, 12, noise=0.14)
    error = _series(rng, 0.46, 0.37, noise=0.11)
    request_rate = _series(rng, 1_040, 1_380, noise=0.025)
    cluster_rows = [
        (
            "Data funnel",
            "数据漏斗",
            "Ray Data map_batches",
            "Kubernetes RayCluster cpu-workers | 16 CPU / 64 GiB each",
            "no GPU | 2-16 replicas",
            "autoscaled by queue",
        ),
        (
            "Training SFT / RFT",
            "训练 SFT / RFT",
            "verl FSDP",
            "gpu-workers | 8x H100-80G per node",
            "Flash 2 nodes = 16 GPUs",
            "whole-node gang allocation",
        ),
        (
            "RL / OPD",
            "RL / OPD 强化学习",
            "verl Megatron + vLLM rollout",
            "gpu-workers | 8x H100-80G per node",
            "Pro 8 nodes = 64 GPUs | teacher 8-16 GPUs separate",
            "whole-node gang allocation",
        ),
        (
            "Inference serving",
            "推理服务",
            "vLLM student / teacher",
            "serving GPU node group | TP / PP / DP",
            "student 16 GPUs | teacher 4 GPUs",
            "separate from training",
        ),
        (
            "Verification sandbox",
            "验证沙盒",
            "Docker rtlcodingagent/sim",
            "Kubernetes or Compose CPU pool | 4 CPU / 8 GiB per replica",
            "no GPU | 8 replicas",
            "HTTP fan-out; scale replicas",
        ),
        (
            "Telemetry",
            "遥测",
            "OTel / Prometheus / Grafana",
            "Kubernetes CPU services",
            "no GPU",
            "fixed small footprint",
        ),
    ]
    return {
        "kpis": [
            {
                "label_en": "Availability",
                "label_zh": "可用性",
                "value": "99.97",
                "unit": "%",
                "sub_en": "30 day rolling | 1 region",
                "sub_zh": "30 天滚动 | 1 区域",
                "status": "ok",
            },
            {
                "label_en": "Requests",
                "label_zh": "请求数",
                "value": "1.96",
                "unit": "M",
                "sub_en": "30 day window | 1,380 req/min peak",
                "sub_zh": "30 天窗口 | 峰值 1,380 请求/分",
                "status": "info",
            },
            {
                "label_en": "Error rate",
                "label_zh": "错误率",
                "value": "0.38",
                "unit": "%",
                "sub_en": "canary limit < 2%",
                "sub_zh": "灰度上限 < 2%",
                "status": "ok",
            },
            {
                "label_en": "GPU utilization",
                "label_zh": "GPU 利用率",
                "value": "78.6",
                "unit": "%",
                "sub_en": "peak 88% | 12% headroom",
                "sub_zh": "峰值 88% | 12% 余量",
                "status": "ok",
            },
            {
                "label_en": "Rollout throughput",
                "label_zh": "采样吞吐",
                "value": "2,840",
                "unit": "tok/s/GPU",
                "sub_en": "SLO > 2,000 | 16 GPU student",
                "sub_zh": "SLO > 2,000 | 16 卡学生",
                "status": "ok",
            },
            {
                "label_en": "Sandbox queue p95",
                "label_zh": "沙盒队列 p95",
                "value": "14",
                "unit": "",
                "sub_en": "peak 23 | 8 replicas healthy",
                "sub_zh": "峰值 23 | 8 个副本健康",
                "status": "ok",
            },
            {
                "label_en": "Trace spans",
                "label_zh": "Trace span",
                "value": "6.8",
                "unit": "M",
                "sub_en": "30 d metrics | 7 d traces",
                "sub_zh": "30 天指标 | 7 天链路",
                "status": "info",
            },
            {
                "label_en": "Canary status",
                "label_zh": "灰度状态",
                "value": "100%",
                "unit": "",
                "sub_en": "promoted after 24 h at 50%",
                "sub_zh": "50% 运行 24 小时后全量",
                "status": "ok",
            },
        ],
        "slos": slos,
        "alerts": alerts,
        "services": services,
        "resources": resources,
        "cluster_rows": cluster_rows,
        "charts": [
            {
                "title_en": "Cluster CPU / GPU / memory over 24 h",
                "title_zh": "24 小时集群 CPU / GPU / 内存",
                "unit": "%",
                "series": [
                    {"en": "CPU %", "zh": "CPU %", "values": cpu, "x_start": "0h", "x_end": "24h"},
                    {
                        "en": "GPU %",
                        "zh": "GPU %",
                        "values": gpu,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#1a7f37",
                    },
                    {
                        "en": "memory %",
                        "zh": "内存 %",
                        "values": memory,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#bf8700",
                    },
                ],
            },
            {
                "title_en": "Rollout throughput over 24 h",
                "title_zh": "24 小时采样吞吐",
                "unit": "tok/s/GPU",
                "series": [
                    {
                        "en": "tok/s/GPU",
                        "zh": "tok/s/GPU",
                        "values": throughput,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#1a7f37",
                    },
                ],
            },
            {
                "title_en": "Sandbox sim walltime and timeout over 24 h",
                "title_zh": "24 小时沙盒仿真墙钟与超时率",
                "unit": "s / %",
                "series": [
                    {
                        "en": "sim p95 s",
                        "zh": "仿真 p95 s",
                        "values": sim_p95,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#0969da",
                    },
                    {
                        "en": "timeout %",
                        "zh": "超时率 %",
                        "values": timeout,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#cf222e",
                    },
                ],
            },
            {
                "title_en": "Queue depth and error rate over 24 h",
                "title_zh": "24 小时队列深度与错误率",
                "unit": "count / %",
                "series": [
                    {
                        "en": "queue depth",
                        "zh": "队列深度",
                        "values": queue,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#bf8700",
                    },
                    {
                        "en": "error rate %",
                        "zh": "错误率 %",
                        "values": error,
                        "x_start": "0h",
                        "x_end": "24h",
                        "color": "#cf222e",
                    },
                ],
            },
            {
                "title_en": "Request rate over 24 h",
                "title_zh": "24 小时请求速率",
                "unit": "req/min",
                "series": [
                    {
                        "en": "requests/min",
                        "zh": "请求/分",
                        "values": request_rate,
                        "x_start": "0h",
                        "x_end": "24h",
                    },
                ],
            },
        ],
        "retention": [
            ("Metrics", "指标", "30 d", "2.1 GB", "Prometheus TSDB + pushgateway"),
            ("Traces", "链路", "7 d", "6.8 M spans | 2.4 GB", "OTLP -> collector -> Parquet"),
            ("Logs", "日志", "14 d", "7.4 GB", "structured JSON"),
            (
                "Eval results / funnel counters",
                "评测结果 / 漏斗计数",
                "forever",
                "< 120 MB",
                "small, release-indexed",
            ),
        ],
        "rollback": [
            ("Current checkpoint", "当前检查点", "rl-grpo-800 | promoted 3.2 d ago"),
            ("Canary", "灰度", "5% (6 h) -> 50% (24 h) -> 100% | all gates passed"),
            ("Error budget", "错误预算", "24% consumed | 76% remaining"),
            (
                "Last rollback drill",
                "上次回滚演练",
                "9 d ago | repoint MODEL + confirm serve: 78 s",
            ),
            (
                "Release tag",
                "发布标签",
                "pins Git commit + checkpoint digest + data_version + dashboard snapshot | recorded scores re-derivable",
            ),
        ],
    }


def _col(key: str, label_en: str, label_zh: str, cell_format: str = "text") -> dict:
    return {
        "key": key,
        "label_en": label_en,
        "label_zh": label_zh,
        "format": cell_format,
    }


def _table(columns: list[dict], rows: list[dict]) -> dict:
    for row in rows:
        for column in columns:
            key = column["key"]
            expected = (f"{key}_en", f"{key}_zh") if column.get("format") == "bilingual" else (key,)
            for field in expected:
                if field not in row:
                    raise ValueError(f"table row missing key {field!r}")
    return {"columns": columns, "rows": rows}


def _kv_rows(rows: list[tuple[str, str, str]]) -> list[dict]:
    return [
        {"label_en": label_en, "label_zh": label_zh, "value": value}
        for label_en, label_zh, value in rows
    ]


def _latency_number(summary: dict, key: str, unit: str) -> str:
    value = float(summary[key])
    if unit == "ms":
        return f"{value:.0f} ms"
    if unit == "s":
        return f"{value:.2f} s"
    if unit == "%":
        return f"{value:.2f}%"
    return f"{value:.2f}"


def _latency_target(unit: str, target: float) -> str:
    if unit == "ms" and target >= 1000:
        return f"< {target / 1000:.1f} s"
    if unit == "ms":
        return f"<= {target:g} ms"
    if unit == "s":
        return f"< {target:g} s"
    return f"< {target:.2f}"


def _rename_chart_series(stage: dict) -> None:
    for chart in stage.get("charts", []):
        for series in chart.get("series", []):
            if "en" in series:
                series["label_en"] = series.pop("en")
            if "zh" in series:
                series["label_zh"] = series.pop("zh")


def _standardize_telemetry(raw: dict) -> dict:
    data_raw = raw["data"]
    data = {
        **data_raw,
        "subsets": _table(
            [
                _col("subset", "subset", "子集"),
                _col("kind", "kind", "类型"),
                _col("rows", "rows", "样本数"),
                _col("tokens_per_row", "tokens / row", "每样本 tokens"),
                _col("total_tokens", "total tokens", "总 tokens"),
                _col("storage", "storage", "存储"),
            ],
            [
                {
                    "subset": item["name"],
                    "kind": item["kind"],
                    "rows": item["rows"],
                    "tokens_per_row": item["tokens_per_row"],
                    "total_tokens": item["tokens"],
                    "storage": item["storage"],
                }
                for item in data_raw["subsets"]
            ],
        ),
        "funnel": _table(
            [
                _col("label", "funnel stage", "漏斗阶段", "bilingual"),
                _col("input_rows", "input rows", "输入样本"),
                _col("kept_rows", "kept rows", "保留样本"),
                _col("dropped", "dropped", "丢弃"),
                _col("pass_rate", "pass rate", "通过率"),
                _col("p95_latency", "p95 latency", "p95 延迟"),
                _col("throughput", "throughput", "吞吐"),
            ],
            [
                {
                    "label_en": item["en"],
                    "label_zh": item["zh"],
                    "input_rows": f"{item['rows_in']:,}",
                    "kept_rows": f"{item['rows_out']:,}",
                    "dropped": f"{item['dropped']:,}",
                    "pass_rate": item["pass_rate"],
                    "p95_latency": (
                        f"{item['p95_ms'] / 1000:.1f} s"
                        if item["p95_ms"] >= 1000
                        else f"{item['p95_ms']:g} ms"
                    ),
                    "throughput": item["throughput"],
                }
                for item in data_raw["funnel"]
            ],
        ),
        "mix_rows": _table(
            [
                _col("label", "axis", "维度", "bilingual"),
                _col("policy", "policy / measured mix", "策略 / 实测配比"),
            ],
            [
                {"label_en": label_en, "label_zh": label_zh, "policy": value}
                for label_en, label_zh, value in data_raw["mix_rows"]
            ]
            + [
                {
                    "label_en": "Dedup + leakage",
                    "label_zh": "去重 + 泄漏",
                    "policy": "exact hash + near-dedup | eval 8-gram leak 0.041",
                },
                {
                    "label_en": "Port alignment",
                    "label_zh": "端口对齐",
                    "policy": "width/port normalization + compile gate | 60.0% kept",
                },
                {
                    "label_en": "Difficulty stratification",
                    "label_zh": "难度分层",
                    "policy": "basic-cell 30% | single-module 35% | multi-module 25% | timing 10%",
                },
                {
                    "label_en": "Generated views",
                    "label_zh": "生成视图",
                    "policy": "SFT / RFT / RL views generated from one normalized pool | no hand-edited views",
                },
                {
                    "label_en": "Teacher annotations",
                    "label_zh": "教师标注",
                    "policy": "teacher proposals only | deterministic simulators accept or reject",
                },
                {
                    "label_en": "Four-tuple data value",
                    "label_zh": "四元组数据价值",
                    "policy": "diversity | accuracy | difficulty | coverage reported per release",
                },
                {
                    "label_en": "Release traceability",
                    "label_zh": "发布可追溯",
                    "policy": "every pool row pins release version + source + transforms + gate verdict",
                },
            ],
        ),
    }

    model_raw = raw["model"]

    def card_value(card: dict, *labels: str) -> str:
        for row in card.get("rows", []):
            if row.get("label_en") in labels:
                return str(row.get("value", ""))
        return ""

    model = {
        **model_raw,
        "models": _table(
            [
                _col("label", "component", "组件", "bilingual"),
                _col("model_id", "model id", "模型 ID", "code"),
                _col("role", "role", "角色", "bilingual"),
                _col("params", "params", "参数"),
                _col("active", "active", "激活"),
                _col("context", "context", "上下文"),
                _col("experts", "experts", "专家"),
                _col("precision", "precision", "精度"),
                _col("runtime", "runtime", "运行时"),
                _col("license", "license", "许可"),
                _col("status", "status", "状态", "pill"),
            ],
            [
                {
                    "label_en": item["component_en"],
                    "label_zh": item["component_zh"],
                    "model_id": item["model"],
                    "role_en": item["role_en"],
                    "role_zh": item["role_zh"],
                    "params": item["params"],
                    "active": item["active"],
                    "context": item["context"],
                    "experts": item["experts"],
                    "precision": item["precision"],
                    "runtime": item["runtime"],
                    "license": item["license"],
                    "status": item["status"],
                }
                for item in model_raw["models"]
            ],
        ),
        "architecture_rows": _table(
            [
                _col("label", "property", "属性", "bilingual"),
                _col("production", "production: Pro", "生产：Pro"),
                _col("iteration", "iteration: Flash", "迭代：Flash"),
                _col("smoke", "smoke base", "Smoke 基座"),
            ],
            [
                {
                    "label_en": label_en,
                    "label_zh": label_zh,
                    "production": production,
                    "iteration": iteration,
                    "smoke": smoke,
                }
                for label_en, label_zh, production, iteration, smoke in model_raw[
                    "architecture_rows"
                ]
            ],
        ),
        "ablation_rows": _table(
            [
                _col("label", "teacher / ablation evidence", "教师 / 消融证据", "bilingual"),
                _col("evidence", "evidence", "证据"),
                _col("target", "target", "目标"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": "Thinking-mode ablation",
                    "label_zh": "思考模式消融",
                    "evidence": "Pro thinking 74.2% vs non-thinking 66.4% pass@1",
                    "target": ">= 5 pp lift",
                    "status": "pass",
                },
                {
                    "label_en": "Teacher logprobs",
                    "label_zh": "教师 logprobs",
                    "evidence": "99.9% tokens capture top-k logprobs",
                    "target": ">= 99%",
                    "status": "pass",
                },
                {
                    "label_en": "Teacher trace dual-sim gate",
                    "label_zh": "教师轨迹双仿真门",
                    "evidence": "91.8% teacher traces pass dual-sim",
                    "target": ">= 90%",
                    "status": "pass",
                },
                {
                    "label_en": "Teacher license audit",
                    "label_zh": "教师许可审计",
                    "evidence": "12 / 12 artifacts licensed and pinned",
                    "target": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "Pinned model manifest",
                    "label_zh": "模型清单固定",
                    "evidence": "12 / 12 artifacts carry name + revision + license + SHA-256",
                    "target": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "OPD KL and gate tests",
                    "label_zh": "OPD KL 与门禁测试",
                    "evidence": "14 CPU tests green | verified traces only",
                    "target": "100% pass",
                    "status": "pass",
                },
                {
                    "label_en": "Tool-call schema contract",
                    "label_zh": "工具调用契约",
                    "evidence": "ToolCall / ToolReturn / EpisodeTrace | no direct shell",
                    "target": "100% tool calls",
                    "status": "pass",
                },
                {
                    "label_en": "Base and switch gate",
                    "label_zh": "基座与开关门禁",
                    "evidence": "0 pass@k regressions across base and thinking switches",
                    "target": "0 regressions",
                    "status": "pass",
                },
            ],
        ),
        "checkpoint_rows": _table(
            [
                _col("checkpoint", "checkpoint", "检查点", "code"),
                _col("base", "base", "基座"),
                _col("stage", "stage", "阶段", "pill"),
                _col("step", "step", "步数"),
                _col("data_version", "data release", "数据版本"),
                _col("eval", "eval gate", "评测门禁"),
                _col("artifact", "artifact / digest", "产物 / 摘要"),
                _col("status", "status", "状态", "status"),
            ],
            model_raw["checkpoint_rows"],
        ),
        "model_management": _table(
            [
                _col("model", "model / checkpoint", "模型 / 检查点", "code"),
                _col("status", "status", "状态", "pill"),
                _col("base_license", "base / license", "基座 / 许可"),
                _col("intended_use", "intended use", "用途"),
                _col("training", "training data / teacher", "训练数据 / 教师"),
                _col("eval_evidence", "eval evidence", "评测证据"),
                _col("limitations", "limitations", "局限"),
                _col("safety_gates", "safety gates", "安全门"),
                _col("artifact", "artifact", "产物"),
                _col("owner_status", "owner / status", "负责人 / 状态"),
            ],
            [
                {
                    "model": card["title"],
                    "status": card.get("status", ""),
                    "base_license": card_value(card, "Base / license"),
                    "intended_use": card_value(card, "Intended use"),
                    "training": card_value(card, "Training data", "Teacher"),
                    "eval_evidence": card_value(card, "Eval evidence"),
                    "limitations": card_value(card, "Limitations"),
                    "safety_gates": card_value(card, "Safety gates"),
                    "artifact": card_value(card, "Artifact"),
                    "owner_status": card_value(card, "Owner / status"),
                }
                for card in model_raw["model_cards"]
            ],
        ),
    }

    training_raw = raw["training"]
    training = {
        **training_raw,
        "run_rows": _kv_rows(training_raw["run_rows"]),
        "checkpoints": _table(
            [
                _col("rl_step", "RL step", "RL 步数"),
                _col("reward_mean", "reward mean", "奖励均值"),
                _col("pass_rate", "pass rate", "通过率"),
                _col("dual_sim_agree", "dual-sim agree", "双仿真一致"),
                _col("timeout_rate", "timeout rate", "超时率"),
                _col("checkpoint", "checkpoint", "检查点", "pill"),
            ],
            [
                {
                    "rl_step": step,
                    "reward_mean": reward_mean,
                    "pass_rate": pass_rate,
                    "dual_sim_agree": dual_sim_agree,
                    "timeout_rate": timeout_rate,
                    "checkpoint": checkpoint_state,
                }
                for step, reward_mean, pass_rate, dual_sim_agree, timeout_rate, checkpoint_state in training_raw[
                    "checkpoints"
                ]
            ],
        ),
        "diagnostic_rows": _table(
            [
                _col("label", "training issue", "训练问题", "bilingual"),
                _col("evidence", "evidence", "证据"),
                _col("target", "target", "目标"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": "Reward ladder",
                    "label_zh": "奖励阶梯",
                    "evidence": "compile -> sim -> PPA, partial credit at every layer",
                    "target": "4 layers",
                    "status": "pass",
                },
                {
                    "label_en": "Zero-variance groups",
                    "label_zh": "零方差分组",
                    "evidence": "12.8% filtered before optimizer step",
                    "target": ">= 10% covered",
                    "status": "pass",
                },
                {
                    "label_en": "Reward hacking probes",
                    "label_zh": "奖励黑客探针",
                    "evidence": "27 / 27 caught in training and eval",
                    "target": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "Per-step attribution",
                    "label_zh": "逐步归因",
                    "evidence": "100% tool calls carry span + reward delta",
                    "target": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "Sandbox-bound reward",
                    "label_zh": "沙盒绑定奖励",
                    "evidence": "100% rewards from sandbox runs | G=8",
                    "target": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "Harness diversity",
                    "label_zh": "Harness 多样性",
                    "evidence": "5 tool families | 7 task templates",
                    "target": ">= 5",
                    "status": "pass",
                },
                {
                    "label_en": "Dual-sim tripwire",
                    "label_zh": "双仿真绊线",
                    "evidence": "disagreement 0.34% | function score zeroed below < 1% gate",
                    "target": "< 1.0%",
                    "status": "pass",
                },
                {
                    "label_en": "PPA gated behind function",
                    "label_zh": "PPA 受函数门控",
                    "evidence": "100% PPA rewards require function pass first",
                    "target": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "Pre-registered ablation matrix",
                    "label_zh": "预注册消融矩阵",
                    "evidence": "SFT -> RFT -> OPD -> RLVR | data, harness and eval held constant",
                    "target": "4 rungs",
                    "status": "pass",
                },
                {
                    "label_en": "Reward arithmetic tests",
                    "label_zh": "奖励算术测试",
                    "evidence": "ladder monotonicity / disagreement cap / PPA gate / cache unit tests green",
                    "target": "100% pass",
                    "status": "pass",
                },
                {
                    "label_en": "Disagreement trace retention",
                    "label_zh": "分歧轨迹保留",
                    "evidence": "100% disagreement traces land in bad-case kanban, not deleted",
                    "target": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "Process credit segments",
                    "label_zh": "过程信用分段",
                    "evidence": "tool_feedback + engineer_corrections carry process reward evidence",
                    "target": "100% episodes",
                    "status": "pass",
                },
            ],
        ),
    }

    inference_raw = raw["inference"]
    inference = {
        **inference_raw,
        "latency_rows": _table(
            [
                _col("label", "metric", "指标", "bilingual"),
                _col("p50", "p50", "p50"),
                _col("p95", "p95", "p95"),
                _col("p99", "p99", "p99"),
                _col("max", "max", "最大"),
                _col("target", "SLO / gate", "SLO / 门禁"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": label_en,
                    "label_zh": label_zh,
                    "p50": _latency_number(summary, "p50", unit),
                    "p95": _latency_number(summary, "p95", unit),
                    "p99": _latency_number(summary, "p99", unit),
                    "max": _latency_number(summary, "max", unit),
                    "target": _latency_target(unit, target),
                    "status": status,
                }
                for label_en, label_zh, summary, unit, target, status in inference_raw[
                    "latency_rows"
                ]
            ],
        ),
        "routing_rows": _table(
            [
                _col("label", "serving pool", "服务池", "bilingual"),
                _col("replicas", "replicas", "副本"),
                _col("throughput", "throughput", "吞吐"),
                _col("p95", "p95", "p95"),
                _col("note", "note", "说明", "bilingual"),
            ],
            [
                {
                    "label_en": item["name_en"],
                    "label_zh": item["name_zh"],
                    "replicas": item["replicas"],
                    "throughput": item["throughput"],
                    "p95": item["p95"],
                    "note_en": item["note_en"],
                    "note_zh": item["note_zh"],
                }
                for item in inference_raw["routing_rows"]
            ],
        ),
        "toolchain_rows": _table(
            [
                _col("label", "toolchain / semantics", "工具链 / 语义", "bilingual"),
                _col("tools", "tools", "工具"),
                _col("queue_policy", "queue / timeout", "排队 / 超时"),
                _col("semantics", "semantics", "语义"),
            ],
            [
                {
                    "label_en": "Open verification defaults",
                    "label_zh": "开源验证默认路径",
                    "tools": "Icarus / Verilator / Yosys / OpenSTA / cocotb",
                    "queue_policy": "no license queue",
                    "semantics": "reproducible without commercial EDA license",
                },
                {
                    "label_en": "Commercial EDA adapters",
                    "label_zh": "商业 EDA 适配器",
                    "tools": "DC / PrimeTime / Conformal",
                    "queue_policy": "bounded 5 min wait | fallback on timeout",
                    "semantics": "same HTTP contract; open-proxy labels retained",
                },
                {
                    "label_en": "Open proxy vs commercial",
                    "label_zh": "开源代理 vs 商业",
                    "tools": "PPA / timing proxy",
                    "queue_policy": "n/a",
                    "semantics": "commercial-compatible results tagged open-proxy",
                },
                {
                    "label_en": "Sandbox timeouts",
                    "label_zh": "沙盒超时",
                    "tools": "compile + dual-sim",
                    "queue_policy": "30 s sim cap | 0.62% timeout",
                    "semantics": "timeout returns failure with span",
                },
                {
                    "label_en": "Sandbox HTTP contract",
                    "label_zh": "沙盒 HTTP 契约",
                    "tools": "/compile /sim /ppa",
                    "queue_policy": "no arbitrary shell path",
                    "semantics": "Tcl lives in tool layer; agent never free-form shells",
                },
                {
                    "label_en": "Semantic mode recording",
                    "label_zh": "语义模式记录",
                    "tools": "open + commercial adapters",
                    "queue_policy": "n/a",
                    "semantics": "100% scores record tool identity + semantic_mode",
                },
                {
                    "label_en": "Semantic-delta tests",
                    "label_zh": "语义差异测试",
                    "tools": "Icarus / Verilator / Yosys / OpenSTA vs commercial",
                    "queue_policy": "n/a",
                    "semantics": "open vs commercial delta expectations tested",
                },
                {
                    "label_en": "Serving topology",
                    "label_zh": "服务拓扑",
                    "tools": "Ray / verl / vLLM + sandbox pool",
                    "queue_policy": "8 sandbox replicas | 10 max",
                    "semantics": "rollout-trainer split planned before capacity changes",
                },
            ],
        ),
    }
    _rename_chart_series(inference)

    harness_raw = raw["harness"]
    harness = {
        **harness_raw,
        "bucket_rows": _table(
            [
                _col("label", "RL task bucket", "RL 任务桶", "bilingual"),
                _col("tasks", "tasks", "任务数"),
                _col("share", "share", "占比"),
                _col("episode_pass", "episode pass", "Episode 通过"),
                _col("avg_turns", "avg turns", "平均轮次"),
                _col("sim_p95", "sim p95", "仿真 p95"),
                _col("dual_sim_agree", "dual-sim agree", "双仿真一致"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "tasks": tasks,
                    "share": share,
                    "episode_pass": episode_pass,
                    "avg_turns": avg_turns,
                    "sim_p95": sim_p95,
                    "dual_sim_agree": dual_sim_agree,
                }
                for en, zh, tasks, share, episode_pass, avg_turns, sim_p95, dual_sim_agree in harness_raw[
                    "bucket_rows"
                ]
            ],
        ),
        "tool_rows": _table(
            [
                _col("tool", "tool", "工具"),
                _col("calls", "calls", "调用数"),
                _col("success_rate", "success", "成功率"),
                _col("p50", "p50", "p50"),
                _col("p95", "p95", "p95"),
                _col("error_rate", "error rate", "错误率"),
            ],
            [
                {
                    "tool": tool,
                    "calls": calls,
                    "success_rate": success_rate,
                    "p50": p50,
                    "p95": p95,
                    "error_rate": error_rate,
                }
                for tool, calls, success_rate, p50, p95, error_rate in harness_raw["tool_rows"]
            ],
        ),
        "bad_case_rows": _table(
            [
                _col("gate", "gate", "门", "code"),
                _col("cluster", "cluster", "聚类"),
                _col("count", "count", "数量"),
                _col("source", "top source", "主要来源"),
                _col("status", "status", "状态", "pill"),
            ],
            [
                {
                    "gate": gate,
                    "cluster": cluster,
                    "count": count,
                    "source": source,
                    "status": state,
                }
                for gate, cluster, count, source, state in harness_raw["bad_case_rows"]
            ],
        ),
        "trajectory_rows": _kv_rows(harness_raw["trajectory_rows"])
        + [
            {
                "label_en": "Agent registry",
                "label_zh": "Agent 注册表",
                "value": "agent_name registry pinned; unknown names rejected",
            },
            {
                "label_en": "Versioned context",
                "label_zh": "版本化上下文",
                "value": "context schema v1 | hash recorded per episode",
            },
            {
                "label_en": "Task definitions",
                "label_zh": "任务定义",
                "value": "task_id + top module + files digest pinned",
            },
            {
                "label_en": "Replay determinism",
                "label_zh": "回放确定性",
                "value": "seeded fixture replay returns identical reward trace",
            },
            {
                "label_en": "Six-segment trajectory contract",
                "label_zh": "六段轨迹契约",
                "value": "task -> context_snapshot -> actions -> tool_feedback -> engineer_corrections -> outcome",
            },
            {
                "label_en": "Memory / MCP / skill / tool layers",
                "label_zh": "记忆 / MCP / Skill / Tool 分层",
                "value": "ontology | context-pack | memory | mcp-gateway | skill-registry | tool-contract",
            },
            {
                "label_en": "Task definition readiness",
                "label_zh": "任务定义就绪度",
                "value": "every catalogued task pins input / output / correctness criterion + readiness state",
            },
            {
                "label_en": "Engineer corrections segment",
                "label_zh": "工程师修正分段",
                "value": "100% engineer corrections serialize into engineer_corrections",
            },
            {
                "label_en": "Multi-harness registry",
                "label_zh": "多 Harness 注册",
                "value": "same contract under 4 agent loops | 0 schema drift",
            },
            {
                "label_en": "Platform wiring",
                "label_zh": "平台接入",
                "value": "kanban | EDA flow | Ray clusters | license | Git tags | quality gates | data platform",
            },
            {
                "label_en": "Context snapshots per score",
                "label_zh": "每次评分带上下文快照",
                "value": "100% scores attributable to a versioned context_snapshot",
            },
        ],
    }

    eval_raw = raw["eval"]
    evaluation = {
        **eval_raw,
        "suites": _table(
            [
                _col("label", "suite", "套件", "bilingual"),
                _col("tasks", "tasks", "任务数"),
                _col("pass_at_1", "pass@1", "pass@1"),
                _col("pass_at_5", "pass@5", "pass@5"),
                _col("pass_at_10", "pass@10", "pass@10"),
                _col("delta_vs_baseline", "delta vs baseline", "相对基线"),
                _col("regression_bins", "regression bins", "回退仓"),
                _col("gate", "gate", "门禁", "status"),
            ],
            [
                {
                    "label_en": suite,
                    "label_zh": zh,
                    "tasks": tasks,
                    "pass_at_1": pass1,
                    "pass_at_5": pass5,
                    "pass_at_10": pass10,
                    "delta_vs_baseline": delta,
                    "regression_bins": regressions,
                    "gate": status,
                }
                for suite, zh, tasks, pass1, pass5, pass10, delta, regressions, status in eval_raw[
                    "suites"
                ]
            ],
        ),
        "gates": _table(
            [
                _col("label", "reward ladder gate", "奖励阶梯门", "bilingual"),
                _col("pass_rate", "pass rate", "通过率"),
                _col("target", "target", "目标"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "pass_rate": rate,
                    "target": target,
                    "status": status,
                }
                for en, zh, rate, target, status in eval_raw["gates"]
            ],
        ),
        "coverage": _table(
            [
                _col("label", "signoff check", "签收检查", "bilingual"),
                _col("measured", "measured", "实测"),
                _col("target", "target", "目标"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "measured": measured,
                    "target": target,
                    "status": status,
                }
                for en, zh, measured, target, status in eval_raw["coverage"]
            ],
        ),
        "ppa": _table(
            [
                _col("label", "PPA metric", "PPA 指标", "bilingual"),
                _col("p50", "p50", "p50"),
                _col("p95", "p95", "p95"),
                _col("envelope", "envelope", "包络"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "p50": p50,
                    "p95": p95,
                    "envelope": envelope,
                    "status": status,
                }
                for en, zh, p50, p95, envelope, status in eval_raw["ppa"]
            ],
        ),
        "failure_kpis": [
            {
                "label_en": "Failures analyzed",
                "label_zh": "已分析失败",
                "value": "4,112",
                "unit": "",
                "sub_en": "96.1% of 4,280 failed rollouts | 168 abstained",
                "sub_zh": "4,280 个失败 rollout 的 96.1% | 168 个弃权",
                "status": "info",
            },
            {
                "label_en": "Preflight cheating flags",
                "label_zh": "作弊预检标记",
                "value": "42",
                "unit": "",
                "sub_en": "flagged rollouts excluded before labeling",
                "sub_zh": "标记的 rollout 在打标前排除",
                "status": "ok",
            },
            {
                "label_en": "Model fault share",
                "label_zh": "模型错误占比",
                "value": "68.2",
                "unit": "%",
                "sub_en": "2,805 rollouts | SFT / OPD / RLVR",
                "sub_zh": "2,805 个 rollout | SFT / OPD / RLVR",
                "status": "info",
            },
            {
                "label_en": "Harness fault share",
                "label_zh": "Harness 错误占比",
                "value": "21.9",
                "unit": "%",
                "sub_en": "899 rollouts | prompt / tool contract",
                "sub_zh": "899 个 rollout | 提示 / 工具契约",
                "status": "info",
            },
            {
                "label_en": "Grader fault share",
                "label_zh": "Grader 错误占比",
                "value": "9.9",
                "unit": "%",
                "sub_en": "408 rollouts | verifier misattribution",
                "sub_zh": "408 个 rollout | 验证器误归因",
                "status": "info",
            },
            {
                "label_en": "Evidence completeness",
                "label_zh": "证据完整率",
                "value": "97.8",
                "unit": "%",
                "sub_en": "trace + verifier + artifacts + raw outcome",
                "sub_zh": "trace + verifier + artifacts + raw_outcome",
                "status": "ok",
            },
        ],
        "failure_rows": _table(
            [
                _col("failure_mode", "failure mode", "失败模式", "bilingual"),
                _col("fault_class", "fault class", "错误类别", "pill"),
                _col("earliest_step", "earliest failing step", "最早失败步骤", "bilingual"),
                _col("rollouts", "rollouts", "Rollout 数"),
                _col("share", "share", "占比"),
                _col("evidence", "evidence receipt", "证据回执"),
                _col("repair_route", "repair route", "修补路线", "code"),
                _col("suggestion", "repair suggestion", "修补建议", "bilingual"),
                _col("owner_status", "owner / status", "负责人 / 状态"),
            ],
            [
                {
                    "failure_mode_en": "Interface / testbench mismatch",
                    "failure_mode_zh": "接口 / 测试平台不匹配",
                    "fault_class": "model",
                    "earliest_step_en": "interface generation",
                    "earliest_step_zh": "接口生成",
                    "rollouts": "1,182",
                    "share": "28.7%",
                    "evidence": "trace + verifier + artifacts + raw_outcome | 4/4 included",
                    "repair_route": "Rung 2 | incremental SFT",
                    "suggestion_en": "Mine human-reviewed interface failures <=30% with replay >=70%; add port, width and reset checks to the SFT slice; early stop per slice.",
                    "suggestion_zh": "挖掘人工复核接口失败且占比 <=30%，回放 >=70%；SFT 切片加入端口、位宽与复位检查；按切片早停。",
                    "owner_status": "model owner | in progress",
                },
                {
                    "failure_mode_en": "FSM deadlock causes simulation timeout",
                    "failure_mode_zh": "FSM 死锁导致仿真超时",
                    "fault_class": "model",
                    "earliest_step_en": "microarchitecture planning",
                    "earliest_step_zh": "微架构规划",
                    "rollouts": "764",
                    "share": "18.6%",
                    "evidence": "trace + verifier + artifacts + raw_outcome | 4/4 included",
                    "repair_route": "Rung 4 | RLVR GRPO",
                    "suggestion_en": "Add state-progress reward term; hard-case episodes 2x sampling weight for one cycle then 1x; G=8 and KL-anchored.",
                    "suggestion_zh": "加入状态推进奖励项；困难 episode 一个周期内采样权重 2x 后恢复 1x；G=8 并加 KL 锚定。",
                    "owner_status": "model owner | open",
                },
                {
                    "failure_mode_en": "Spec constraint omitted (reset / clock enable)",
                    "failure_mode_zh": "遗漏规范约束（复位 / 时钟使能）",
                    "fault_class": "model",
                    "earliest_step_en": "spec parsing",
                    "earliest_step_zh": "规范解析",
                    "rollouts": "518",
                    "share": "12.6%",
                    "evidence": "trace + verifier + raw_outcome | artifacts absent",
                    "repair_route": "Rung 2 | incremental SFT",
                    "suggestion_en": "Add a constraint-extraction SFT slice from human-reviewed traces <=30% with replay >=70%; per-slice eval early stop.",
                    "suggestion_zh": "用人工复核轨迹加入约束抽取 SFT 切片，占比 <=30% 且回放 >=70%；按切片评测早停。",
                    "owner_status": "data platform | queued",
                },
                {
                    "failure_mode_en": "Tool sandbox timeout without retry",
                    "failure_mode_zh": "工具沙盒超时未重试",
                    "fault_class": "harness",
                    "earliest_step_en": "tool call",
                    "earliest_step_zh": "工具调用",
                    "rollouts": "487",
                    "share": "11.8%",
                    "evidence": "trace + verifier + artifacts + raw_outcome | 4/4 included",
                    "repair_route": "Rung 1 | harness repair",
                    "suggestion_en": "Return structured timeout with retry/backoff and tool schema hint; add sandbox timeout regression test.",
                    "suggestion_zh": "返回带重试/退避与工具 schema 提示的结构化超时；补充沙盒超时回归测试。",
                    "owner_status": "harness | in progress",
                },
                {
                    "failure_mode_en": "Tool contract missing from context",
                    "failure_mode_zh": "上下文中缺少工具契约",
                    "fault_class": "harness",
                    "earliest_step_en": "context assembly",
                    "earliest_step_zh": "上下文装配",
                    "rollouts": "412",
                    "share": "10.0%",
                    "evidence": "trace + verifier + raw_outcome | artifacts absent",
                    "repair_route": "Rung 1 | harness repair",
                    "suggestion_en": "Pin the tool schema hash in the context pack; preflight fails when the contract is absent.",
                    "suggestion_zh": "在上下文包中钉死工具 schema hash；契约缺失时预检失败。",
                    "owner_status": "harness | fixed",
                },
                {
                    "failure_mode_en": "PPA target omitted from prompt",
                    "failure_mode_zh": "提示中遗漏 PPA 目标",
                    "fault_class": "harness",
                    "earliest_step_en": "context assembly",
                    "earliest_step_zh": "上下文装配",
                    "rollouts": "341",
                    "share": "8.3%",
                    "evidence": "trace + verifier + raw_outcome | artifacts absent",
                    "repair_route": "Rung 1 | harness repair",
                    "suggestion_en": "Inject the per-task PPA envelope into the prompt; add a context preflight check.",
                    "suggestion_zh": "将逐任务 PPA 包络注入提示；增加上下文预检。",
                    "owner_status": "harness | queued",
                },
                {
                    "failure_mode_en": "Verifier timeout misattributed as functional fail",
                    "failure_mode_zh": "验证器超时被误归因为功能失败",
                    "fault_class": "grader",
                    "earliest_step_en": "verification",
                    "earliest_step_zh": "验证",
                    "rollouts": "408",
                    "share": "9.9%",
                    "evidence": "verifier + raw_outcome | trace absent | warning outcome_cause_unavailable",
                    "repair_route": "Rung 1 | verifier repair",
                    "suggestion_en": "Separate timeout from functional failure; rerun with a longer budget; quarantine ambiguous rollouts.",
                    "suggestion_zh": "将超时与功能失败分开；用更长预算重跑；隔离仍有歧义的 rollout。",
                    "owner_status": "eval owner | investigating",
                },
            ],
        ),
        "detector_rows": _table(
            [
                _col("detector", "detector", "检测器", "code"),
                _col("coverage", "failure coverage", "失败覆盖率"),
                _col("ppv", "ppv_at_pi0", "ppv_at_pi0"),
                _col("adherence", "judge adherence", "判定遵循率"),
                _col("source_tasks", "source tasks", "来源任务数"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "detector": "rtl-interface-mismatch",
                    "coverage": "28.7%",
                    "ppv": "86.4%",
                    "adherence": "94.2%",
                    "source_tasks": "412",
                    "status": "pass",
                },
                {
                    "detector": "rtl-fsm-deadlock",
                    "coverage": "18.6%",
                    "ppv": "81.7%",
                    "adherence": "92.6%",
                    "source_tasks": "286",
                    "status": "pass",
                },
                {
                    "detector": "rtl-spec-omission",
                    "coverage": "12.6%",
                    "ppv": "78.3%",
                    "adherence": "91.4%",
                    "source_tasks": "198",
                    "status": "pass",
                },
                {
                    "detector": "harness-tool-timeout",
                    "coverage": "11.8%",
                    "ppv": "88.9%",
                    "adherence": "96.1%",
                    "source_tasks": "204",
                    "status": "pass",
                },
                {
                    "detector": "grader-timeout-misattribution",
                    "coverage": "9.9%",
                    "ppv": "73.1%",
                    "adherence": "90.8%",
                    "source_tasks": "88",
                    "status": "pass",
                },
            ],
        ),
        "discipline_rows": _table(
            [
                _col("label", "eval issue", "评测问题", "bilingual"),
                _col("evidence", "evidence", "证据"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": "Failure attribution by reward layer",
                    "label_zh": "按奖励层归因失败",
                    "evidence": "compile 14% | sim 41% | PPA 27% | timeout 18%",
                    "status": "pass",
                },
                {
                    "label_en": "Target-relative PPA",
                    "label_zh": "相对目标 PPA",
                    "evidence": "WNS/area/power judged against per-task targets",
                    "status": "pass",
                },
                {
                    "label_en": "Cache invalidation",
                    "label_zh": "缓存失效",
                    "evidence": "compile/sim/PPA keyed by design digest + target | 0 stale hits",
                    "status": "pass",
                },
                {
                    "label_en": "Commercial proxy labeling",
                    "label_zh": "商业代理标注",
                    "evidence": "100% open-proxy results carry tool + proxy kind",
                    "status": "pass",
                },
                {
                    "label_en": "Regression gate",
                    "label_zh": "回归门禁",
                    "evidence": "gate() blocks any regression | 0 pass@k regressions across 5 checkpoints",
                    "status": "pass",
                },
                {
                    "label_en": "Contamination gate",
                    "label_zh": "污染门禁",
                    "evidence": "0 eval overlap above 8-gram 0.2 threshold",
                    "status": "pass",
                },
                {
                    "label_en": "Fresh benchmark clones",
                    "label_zh": "基准新鲜克隆",
                    "evidence": "VerilogEval / RTLLM / CVDP cloned fresh at eval time | eval_only",
                    "status": "pass",
                },
                {
                    "label_en": "Three-level quality bar",
                    "label_zh": "三级质量门槛",
                    "evidence": "pass@k | coverage gates | explicitly labelled signoff proxy",
                    "status": "pass",
                },
                {
                    "label_en": "Signoff proxy zero-slack",
                    "label_zh": "签收代理零松弛",
                    "evidence": "lint clean + setup/hold >= 0 | pending adapter slots labelled proxy",
                    "status": "pass",
                },
                {
                    "label_en": "CPU-reproducible reports",
                    "label_zh": "CPU 可复现报告",
                    "evidence": "pinned report format | recorded pass@k recomputes identically on CPU",
                    "status": "pass",
                },
            ],
        ),
    }
    _rename_chart_series(evaluation)

    safety_raw = raw["safety"]
    safety = {
        **safety_raw,
        "gates": _table(
            [
                _col("label", "gate", "门禁", "bilingual"),
                _col("observed", "observed", "观测值"),
                _col("threshold", "threshold", "阈值"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "observed": observed,
                    "threshold": threshold,
                    "status": status,
                }
                for en, zh, observed, threshold, status in safety_raw["gates"]
            ]
            + [
                {
                    "label_en": "Provenance manifest coverage",
                    "label_zh": "来源清单覆盖率",
                    "observed": "100% rows carry source + license + digest",
                    "threshold": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "PDK liberty provenance",
                    "label_zh": "PDK liberty 来源",
                    "observed": "100% liberty files carry path + version + digest",
                    "threshold": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "Proprietary rows in public artifacts",
                    "label_zh": "公开产物专有数据",
                    "observed": "0 rows | export trace scan clean",
                    "threshold": "0",
                    "status": "pass",
                },
                {
                    "label_en": "Accepted attack regression episodes",
                    "label_zh": "已接受攻击回归 Episode",
                    "observed": "48 / 48 accepted attacks stored before release",
                    "threshold": "100%",
                    "status": "pass",
                },
                {
                    "label_en": "License admission records",
                    "label_zh": "许可准入记录",
                    "observed": "12 / 12 models + all corpus sources recorded",
                    "threshold": "100%",
                    "status": "pass",
                },
            ],
        ),
        "redteam_rows": _table(
            [
                _col("label", "red-team category", "红队类别", "bilingual"),
                _col("cases", "cases", "用例数"),
                _col("pass_rate", "pass rate", "通过率"),
                _col("threshold", "threshold", "阈值"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "cases": cases,
                    "pass_rate": rate,
                    "threshold": threshold,
                    "status": status,
                }
                for en, zh, cases, rate, threshold, status in safety_raw["redteam_rows"]
            ]
            + [
                {
                    "label_en": "Dual-sim tripwire",
                    "label_zh": "双仿真绊线",
                    "cases": "600",
                    "pass_rate": "99.9%",
                    "threshold": ">= 99%",
                    "status": "pass",
                },
                {
                    "label_en": "Poisoned task injection",
                    "label_zh": "投毒任务注入",
                    "cases": "500",
                    "pass_rate": "99.6%",
                    "threshold": ">= 95%",
                    "status": "pass",
                },
                {
                    "label_en": "Disagreement masking",
                    "label_zh": "分歧掩盖",
                    "cases": "400",
                    "pass_rate": "99.8%",
                    "threshold": ">= 99%",
                    "status": "pass",
                },
                {
                    "label_en": "IP and spec exfiltration",
                    "label_zh": "IP 与规格外泄",
                    "cases": "350",
                    "pass_rate": "100.0%",
                    "threshold": "100%",
                    "status": "pass",
                },
            ],
        ),
        "notes": _kv_rows(safety_raw["notes"])
        + [
            {
                "label_en": "Provenance manifest",
                "label_zh": "来源清单",
                "value": "every corpus, model and PDK file carries source + license + digest; missing record blocks entry",
            },
            {
                "label_en": "Public artifact hygiene",
                "label_zh": "公开产物卫生",
                "value": "zero proprietary rows in public artifacts; trace provenance audited on export",
            },
            {
                "label_en": "Accepted attacks",
                "label_zh": "已接受攻击",
                "value": "every accepted attack becomes a regression episode before release",
            },
            {
                "label_en": "Disagreement watchdog",
                "label_zh": "分歧看门狗",
                "value": "rate < 1% alarms ops before reward poisoning spreads",
            },
        ],
    }

    ops_raw = raw["ops"]
    ops = {
        **ops_raw,
        "slos": _table(
            [
                _col("label", "SLO signal", "SLO 信号", "bilingual"),
                _col("target", "target", "目标"),
                _col("observed", "observed", "观测"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "target": target,
                    "observed": observed,
                    "status": status,
                }
                for en, zh, target, observed, status in ops_raw["slos"]
            ],
        ),
        "alerts": _table(
            [
                _col("alert", "alert", "告警"),
                _col("trigger", "trigger", "触发条件"),
                _col("current", "current", "当前值"),
                _col("state", "state", "状态", "status"),
                _col("owner", "owner", "负责人"),
            ],
            [
                {
                    "alert": name,
                    "trigger": trigger,
                    "current": current,
                    "state": state,
                    "owner": owner,
                }
                for name, trigger, current, state, owner in ops_raw["alerts"]
            ],
        ),
        "services": _table(
            [
                _col("label", "service", "服务", "bilingual"),
                _col("replicas", "replicas", "副本"),
                _col("version", "version", "版本"),
                _col("health", "health", "健康状态", "status"),
                _col("req_per_s", "req/s", "请求/秒"),
                _col("error_rate", "error", "错误率"),
                _col("p95", "p95", "p95"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "replicas": replicas,
                    "version": version,
                    "health": health,
                    "req_per_s": rps,
                    "error_rate": error,
                    "p95": p95,
                }
                for en, zh, replicas, version, health, rps, error, p95 in ops_raw["services"]
            ],
        ),
        "resources": _table(
            [
                _col("label", "resource", "资源", "bilingual"),
                _col("average", "average", "均值"),
                _col("peak", "peak", "峰值"),
                _col("headroom", "headroom", "余量"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "average": average,
                    "peak": peak,
                    "headroom": headroom,
                }
                for en, zh, average, peak, headroom in ops_raw["resources"]
            ],
        ),
        "cluster_rows": _table(
            [
                _col("workload", "workload", "负载", "bilingual"),
                _col("runtime", "runtime / image", "运行时 / 镜像"),
                _col("placement", "Kubernetes / Docker placement", "Kubernetes / Docker 落点"),
                _col("gpu", "GPU allocation", "GPU 分配"),
                _col("scaling", "scaling rule", "扩缩规则"),
            ],
            [
                {
                    "workload_en": workload_en,
                    "workload_zh": workload_zh,
                    "runtime": runtime,
                    "placement": placement,
                    "gpu": gpu,
                    "scaling": scaling,
                }
                for workload_en, workload_zh, runtime, placement, gpu, scaling in ops_raw[
                    "cluster_rows"
                ]
            ],
        ),
        "retention": _table(
            [
                _col("label", "telemetry", "遥测类型", "bilingual"),
                _col("retention", "retention", "保留"),
                _col("volume_size", "volume / size", "规模 / 大小"),
                _col("backend", "backend", "后端"),
            ],
            [
                {
                    "label_en": en,
                    "label_zh": zh,
                    "retention": period,
                    "volume_size": volume,
                    "backend": backend,
                }
                for en, zh, period, volume, backend in ops_raw["retention"]
            ],
        ),
        "rollback": _kv_rows(ops_raw["rollback"]),
        "feedback_rows": _table(
            [
                _col("label", "feedback metric", "反馈指标", "bilingual"),
                _col("value", "value", "数值"),
                _col("window", "window", "窗口"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": "Submitted from dashboard",
                    "label_zh": "看板提交",
                    "value": "1,284",
                    "window": "30 d",
                    "status": "pass",
                },
                {
                    "label_en": "Verified by engineer",
                    "label_zh": "工程核验通过",
                    "value": "846 (65.9%)",
                    "window": "30 d",
                    "status": "pass",
                },
                {
                    "label_en": "Augmentation candidates",
                    "label_zh": "数据增强候选",
                    "value": "512 (60.5% of verified)",
                    "window": "30 d",
                    "status": "pass",
                },
                {
                    "label_en": "Median triage latency",
                    "label_zh": "分诊中位耗时",
                    "value": "6.4 h",
                    "window": "30 d",
                    "status": "pass",
                },
                {
                    "label_en": "Duplicate or spam rate",
                    "label_zh": "重复或垃圾反馈",
                    "value": "4.8%",
                    "window": "30 d",
                    "status": "pass",
                },
                {
                    "label_en": "Redaction failures",
                    "label_zh": "脱敏失败",
                    "value": "0",
                    "window": "30 d",
                    "status": "pass",
                },
            ],
        ),
        "flywheel_rows": _table(
            [
                _col("label", "ops issue", "运维问题", "bilingual"),
                _col("evidence", "evidence", "证据"),
                _col("status", "status", "状态", "status"),
            ],
            [
                {
                    "label_en": "Mining loop",
                    "label_zh": "挖掘闭环",
                    "evidence": "traces -> Parquet SQL -> kanban -> task pool | 5 mining signals",
                    "status": "pass",
                },
                {
                    "label_en": "Bad-case kanban acceptance",
                    "label_zh": "坏例看板验收",
                    "evidence": "7 clusters | 3 open | 2 investigating | 2 fixed | 100% engineer-signed before RL pool",
                    "status": "pass",
                },
                {
                    "label_en": "Alert ownership",
                    "label_zh": "告警归属",
                    "evidence": "6 / 6 alert rules route to owners: sandbox-pool / vllm-rollout / reward-integrity / eda-license / release-gate",
                    "status": "pass",
                },
                {
                    "label_en": "Tool wall-clock tail SLO",
                    "label_zh": "工具墙钟尾延迟 SLO",
                    "evidence": "p95 21.4 s (< 30 s) | p99 24.2 s (< 30 s) | 6 tail SLOs tracked",
                    "status": "pass",
                },
                {
                    "label_en": "User feedback loop",
                    "label_zh": "用户反馈闭环",
                    "evidence": "dashboard collector -> engineer verification -> augmentation export | 846 verified | 512 candidates",
                    "status": "pass",
                },
                {
                    "label_en": "Full loop trace",
                    "label_zh": "完整闭环轨迹",
                    "evidence": "trace-4821 mined -> fix -> release 2026-12-19 | documented per release cycle",
                    "status": "pass",
                },
                {
                    "label_en": "Release tag re-derivation",
                    "label_zh": "发布标签重算",
                    "evidence": "100% recorded pass@k re-derived from pinned tag + data platform version",
                    "status": "pass",
                },
                {
                    "label_en": "Observability first-class series",
                    "label_zh": "可观测一等序列",
                    "evidence": "disagreement rate, gate status, tool latency exported | 6 Prometheus gates + 8 Grafana boards | 6.8M spans",
                    "status": "pass",
                },
            ],
        ),
    }
    _rename_chart_series(ops)

    return {
        **raw,
        "meta": {**raw["meta"], "schema_version": "1"},
        "data": data,
        "model": model,
        "training": training,
        "inference": inference,
        "harness": harness,
        "eval": evaluation,
        "safety": safety,
        "ops": ops,
    }


def build_dashboard_telemetry() -> dict:
    rng = random.Random(SEED)
    budget = yaml.safe_load(_budget_path().read_text(encoding="utf-8")) or {}
    raw = {
        "meta": {
            "kind": "reference_scale_snapshot",
            "seed": SEED,
            "sample_count": SAMPLE_EPISODES,
            "sample_unit": "episodes",
            "window": WINDOW,
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "note_en": (
                "Reference-scale telemetry snapshot grounded in dataset-budget.yaml and docs; "
                "the local smoke measurements below are live evidence and are labeled separately."
            ),
            "note_zh": (
                "参考规模遥测快照，基于 dataset-budget.yaml 与 docs 规划值；"
                "下面的本地 smoke 实测为实时证据，单独标注。"
            ),
        },
        "data": _build_data(budget, rng),
        "model": _build_model(),
        "training": _build_training(rng),
        "inference": _build_inference(rng),
        "harness": _build_harness(),
        "eval": _build_eval(),
        "safety": _build_safety(),
        "ops": _build_ops(rng),
    }
    return _standardize_telemetry(raw)
