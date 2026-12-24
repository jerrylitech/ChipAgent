"""Self-contained bilingual HTML dashboard for a local smoke episode.

Reads `artifacts/smoke/` (`smoke-report.json`, `episode-trace.json`) and writes
`dashboard.html` plus `scale-telemetry.json` next to them. The page follows the
eight-stage lifecycle layout (data / model / training / inference / harness /
eval / safety / ops) plus ANNOTATION, FEEDBACK, PEOPLE and SMOKE tabs. It
switches between English and Chinese through a globe language menu, signs demo
users in and out through an account menu, manages roles in the PEOPLE tab, and
carries action buttons to copy rerun commands, open artifact files, and show /
hide final RTL and raw trace JSON. Each lifecycle stage renders the deterministic
reference-scale telemetry snapshot.
"""

from __future__ import annotations

import json
import pathlib

from .dashboard_telemetry import build_dashboard_telemetry
from .dashboard_visual_components import (
    SCRIPT,
    STYLE,
    account_dialog,
    account_switcher,
    action_bar,
    annotation_platform,
    badge,
    bi,
    button,
    chart_grid,
    dashboard_config,
    dataset_browser,
    doc_link,
    esc,
    feedback_form,
    funnel_table,
    histogram_chart,
    kpi_grid,
    kv_table,
    language_switcher,
    line_chart,
    link,
    no_access_notice,
    personnel_management,
    render_table,
    scalar_grid,
    section,
    signed_out_notice,
    stage_panel,
    stage_tabs,
    subsection,
    theme_switcher,
)

ACCEPTANCE_LABELS = {
    "gate_reached_ppa": ("reward ladder reached the PPA gate", "奖励阶梯到达 PPA 门"),
    "reward_at_or_above_min": ("reward at or above profile minimum", "奖励达到 profile 下限"),
    "tool_top_from_task": ("tool calls use the task top module", "工具调用使用任务 top 模块"),
    "task_id_matches": ("trace task id matches the smoke task", "trace task id 与 smoke 任务一致"),
    "reward_computed": ("reward computed", "奖励已计算"),
    "gate_recorded": ("gate recorded", "gate 已记录"),
    "trace_written": ("episode trace written", "episode trace 已写出"),
    "all_8_stages_passed": ("all 8 stage smokes passed", "全部 8 个阶段 smoke 通过"),
}

STAGE_NAMES = {
    "data": ("DATA", "数据"),
    "annotation": ("ANNOTATION", "标注"),
    "model": ("MODEL", "模型"),
    "training": ("TRAINING", "训练"),
    "inference": ("INFERENCE", "推理"),
    "harness": ("HARNESS", "HARNESS"),
    "eval": ("EVAL", "评测"),
    "safety": ("SAFETY", "安全"),
    "ops": ("OPS", "运维"),
    "feedback": ("FEEDBACK", "反馈"),
    "people": ("PEOPLE", "人员"),
    "smoke": ("SMOKE", "SMOKE"),
}

STAGE_ORDER = (
    "data",
    "annotation",
    "model",
    "training",
    "inference",
    "harness",
    "eval",
    "safety",
    "ops",
    "feedback",
    "people",
    "smoke",
)


def dashboard_link(out_dir: pathlib.Path) -> str:
    """`file://` link to the dashboard page, printed to the terminal by the CLI."""
    return (out_dir / "dashboard.html").resolve().as_uri()


def _tool_call_row(call: dict) -> str:
    files = ", ".join(str(name) for name in call.get("files", []))
    return (
        f"<tr><td>{esc(call.get('tool', ''))}</td>"
        f"<td>{esc(call.get('top', ''))}</td>"
        f"<td>{esc(call.get('simulator', ''))}</td>"
        f"<td>{esc(files)}</td></tr>"
    )


def _turn_row(step: int, turn: dict) -> str:
    call = turn.get("call", {})
    arguments = json.dumps(call.get("arguments", {}), ensure_ascii=False)
    returned = turn.get("return", {})
    return (
        f"<tr><td>{step}</td>"
        f"<td>{esc(call.get('name', ''))}</td>"
        f"<td><code>{esc(arguments)}</code></td>"
        f"<td>{esc(returned.get('status', ''))}</td></tr>"
    )


def _data_body(tel: dict) -> str:
    data = tel["data"]
    subsets = render_table(data["subsets"])
    funnel = funnel_table(data["funnel"], "kept_rows", "dropped")
    mixing = render_table(data["mix_rows"])
    profile = chart_grid(
        [
            histogram_chart(
                chart["title_en"],
                chart["title_zh"],
                chart["bins"],
                chart["color"],
            )
            for chart in data["profile_charts"]
        ]
    )
    browser = dataset_browser(data["dataset_browser"])
    return "\n".join(
        [
            section(
                "Corpus scale",
                "语料规模",
                kpi_grid(data["kpis"]) + subsets,
            ),
            section(
                "Dataset profile and distributions",
                "数据分布",
                profile,
            ),
            section(
                "Dataset sample browser",
                "样本浏览器",
                browser,
            ),
            section(
                "Dataset funnel",
                "数据漏斗",
                funnel,
            ),
            section(
                "Mixing & gates",
                "配比与门禁",
                mixing,
            ),
            action_bar(
                [
                    link(
                        "open task",
                        "打开 task",
                        "../../data/smoke/counter8/task.json",
                    ),
                    link(
                        "open golden patch",
                        "打开 golden patch",
                        "../../data/smoke/counter8/golden_counter8.v",
                    ),
                    link(
                        "open recorded results",
                        "打开 recorded results",
                        "../../data/smoke/counter8/recorded_tool_results.json",
                    ),
                    link(
                        "open reference telemetry",
                        "打开参考遥测",
                        "scale-telemetry.json",
                    ),
                    doc_link(
                        "open dataset budget doc",
                        "打开数据预算文档",
                        "dataset-budget",
                    ),
                    doc_link(
                        "open scale and units doc",
                        "打开规模与单位文档",
                        "scale-and-units",
                    ),
                ]
            ),
        ]
    )


def _annotation_body(tel: dict) -> str:
    annotation = tel["data"]["annotation_platform"]
    return section(
        "Data annotation platform",
        "数据标注平台",
        annotation_platform(annotation),
        annotation["note_en"],
        annotation["note_zh"],
    )


def _model_body(tel: dict) -> str:
    model = tel["model"]
    models = render_table(model["models"])
    architecture = render_table(model["architecture_rows"])
    ablation = render_table(model["ablation_rows"])
    checkpoints = render_table(model["checkpoint_rows"])
    management = render_table(model["model_management"])
    return "\n".join(
        [
            section(
                "Models",
                "模型列表",
                kpi_grid(model["kpis"]) + models,
            ),
            section(
                "Architecture",
                "架构对比",
                architecture,
            ),
            section(
                "Ablations",
                "消融实验",
                ablation,
            ),
            section(
                "Checkpoint registry",
                "检查点管理",
                checkpoints,
            ),
            section(
                "Model management",
                "模型管理",
                management,
            ),
            action_bar(
                [
                    link(
                        "open profile",
                        "打开 profile",
                        "../../data/smoke/smoke_profile.yaml",
                    ),
                    button(
                        "copy model-tier command",
                        "复制模型档命令",
                        'data-copy="SMOKE_WITH_MODEL=1 make smoke"',
                    ),
                    doc_link(
                        "open model selection doc",
                        "打开模型选型文档",
                        "model-selection",
                    ),
                ]
            ),
        ]
    )


def _training_body(tel: dict) -> str:
    training = tel["training"]
    groups = []
    for group in training["scalar_groups"]:
        groups.append(
            section(
                group["title_en"],
                group["title_zh"],
                scalar_grid(group["scalars"]),
            )
        )
    checkpoints = render_table(training["checkpoints"])
    diagnostics = render_table(training["diagnostic_rows"])
    return "\n".join(
        [
            section(
                "Training overview",
                "训练概览",
                kpi_grid(training["kpis"]),
            ),
            section(
                "Run config",
                "训练配置",
                kv_table(training["run_rows"]),
            ),
            section(
                "Reward diagnostics",
                "奖励诊断",
                diagnostics,
            ),
            *groups,
            section("RL checkpoints", "RL 检查点", checkpoints),
            action_bar(
                [
                    button(
                        "copy tensorboard command",
                        "复制 TensorBoard 命令",
                        'data-copy="tensorboard --logdir artifacts/train --port 6006"',
                    ),
                    doc_link(
                        "open training doc",
                        "打开训练文档",
                        "training-objectives",
                    ),
                    doc_link(
                        "open distributed doc",
                        "打开分布式文档",
                        "distributed",
                    ),
                ]
            ),
        ]
    )


def _inference_body(tel: dict) -> str:
    inference = tel["inference"]
    histograms = (
        '<div class="chart-grid">\n'
        + "\n".join(
            histogram_chart(
                item["title_en"],
                item["title_zh"],
                item["bins"],
                str(item.get("color", "#0969da")),
            )
            for item in inference["histograms"]
        )
        + "\n</div>"
    )
    charts = (
        '<div class="chart-grid">\n'
        + "\n".join(
            line_chart(
                item["title_en"],
                item["title_zh"],
                item["series"],
                unit=str(item.get("unit", "")),
            )
            for item in inference["charts"]
        )
        + "\n</div>"
    )
    routing = render_table(inference["routing_rows"])
    toolchain = render_table(inference["toolchain_rows"])
    return "\n".join(
        [
            section(
                "Serving overview",
                "推理概览",
                kpi_grid(inference["kpis"]),
            ),
            section(
                "Latency percentiles",
                "延迟分位",
                render_table(inference["latency_rows"]),
            ),
            section("Latency distributions", "延迟分布", histograms),
            section(
                "24h trends",
                "24 小时趋势",
                charts,
            ),
            section(
                "Serving pools",
                "服务池",
                routing,
            ),
            section(
                "Toolchain & licenses",
                "工具链与许可",
                toolchain,
            ),
            action_bar(
                [
                    doc_link(
                        "open distributed doc",
                        "打开分布式文档",
                        "distributed",
                    ),
                    doc_link(
                        "open model selection doc",
                        "打开模型选型文档",
                        "model-selection",
                    ),
                    link(
                        "open reference telemetry",
                        "打开参考遥测",
                        "scale-telemetry.json",
                    ),
                ]
            ),
        ]
    )


def _harness_body(tel: dict) -> str:
    harness = tel["harness"]
    memory = harness["memory"]
    tool_calls = harness["tool_calls"]
    mcp = harness["mcp"]
    skills = harness["skills"]
    buckets = render_table(harness["bucket_rows"])
    tools = render_table(harness["tool_rows"])
    bad_cases = render_table(harness["bad_case_rows"])
    static_memory = subsection(
        "Static memory",
        "静态记忆",
        kpi_grid(memory["knowledge_base"]["kpis"])
        + render_table(memory["knowledge_base"]["spec_rows"])
        + render_table(memory["knowledge_base"]["checklist_rows"]),
    )
    dynamic_memory = subsection(
        "Dynamic memory",
        "动态记忆",
        kpi_grid(memory["kpis"]) + render_table(memory["layer_rows"]),
    )
    return "\n".join(
        [
            section(
                "Orchestration",
                "编排",
                kpi_grid(harness["kpis"]) + buckets,
            ),
            section(
                "Tools",
                "工具",
                kpi_grid(tool_calls["kpis"]) + tools + render_table(tool_calls["contract_rows"]),
            ),
            section("Memory", "记忆", static_memory + dynamic_memory),
            section(
                "MCP",
                "MCP",
                kpi_grid(mcp["kpis"])
                + render_table(mcp["servers"])
                + render_table(mcp["policy_rows"]),
            ),
            section(
                "Skill",
                "Skill",
                kpi_grid(skills["kpis"]) + render_table(skills["skill_rows"]),
                skills["note_en"],
                skills["note_zh"],
            ),
            section("Bad-case clusters", "坏例聚类", bad_cases),
            action_bar(
                [
                    doc_link(
                        "open eval signoff doc",
                        "打开评测签收文档",
                        "eval-signoff",
                    ),
                    doc_link(
                        "open smoke test doc",
                        "打开 smoke 测试文档",
                        "smoke-test",
                    ),
                ]
            ),
        ]
    )


def _eval_body(tel: dict) -> str:
    evaluation = tel["eval"]
    suites = render_table(evaluation["suites"])
    gates = render_table(evaluation["gates"])
    coverage = render_table(evaluation["coverage"])
    ppa = render_table(evaluation["ppa"])
    discipline = render_table(evaluation["discipline_rows"])
    charts = (
        '<div class="chart-grid">\n'
        + "\n".join(
            line_chart(
                item["title_en"],
                item["title_zh"],
                item["series"],
                unit=str(item.get("unit", "")),
            )
            for item in evaluation["charts"]
        )
        + "\n</div>"
    )
    return "\n".join(
        [
            section(
                "Eval summary",
                "评测摘要",
                kpi_grid(evaluation["kpis"]) + charts,
            ),
            section("Benchmark suites", "基准套件", suites),
            section("Reward ladder gates", "奖励阶梯门", gates),
            section("Signoff coverage", "签收覆盖", coverage),
            section("PPA envelope", "PPA 包络", ppa),
            section(
                "Automated failure analysis",
                "自动失败分析",
                kpi_grid(evaluation["failure_kpis"]) + render_table(evaluation["failure_rows"]),
            ),
            section(
                "Failure detector quality",
                "失败检测器质量",
                render_table(evaluation["detector_rows"]),
            ),
            section(
                "Eval hygiene",
                "评测规范",
                discipline,
            ),
            action_bar(
                [
                    doc_link(
                        "open eval signoff doc",
                        "打开评测签收文档",
                        "eval-signoff",
                    ),
                    link(
                        "open smoke report",
                        "打开 smoke report",
                        "smoke-report.json",
                    ),
                ]
            ),
        ]
    )


def _safety_body(tel: dict) -> str:
    safety = tel["safety"]
    gates = render_table(safety["gates"])
    redteam = render_table(safety["redteam_rows"])
    notes = kv_table(safety["notes"], ("Policy", "策略"))
    return "\n".join(
        [
            section(
                "Safety gates",
                "安全门禁",
                kpi_grid(safety["kpis"]) + gates,
            ),
            section("Red-team suite", "红队套件", redteam),
            section(
                "Compliance & sandbox", "合规与沙盒", notes
            ),
            action_bar(
                [
                    doc_link(
                        "open safety playbook",
                        "打开安全手册",
                        "safety-playbook",
                    ),
                    doc_link(
                        "open ops runbook",
                        "打开运维手册",
                        "ops-runbook",
                    ),
                ]
            ),
        ]
    )


def _ops_body(tel: dict) -> str:
    ops = tel["ops"]
    slos = render_table(ops["slos"])
    alerts = render_table(ops["alerts"])
    flywheel = render_table(ops["flywheel_rows"])
    services = render_table(ops["services"])
    resources = render_table(ops["resources"])
    charts = (
        '<div class="chart-grid">\n'
        + "\n".join(
            line_chart(
                item["title_en"],
                item["title_zh"],
                item["series"],
                unit=str(item.get("unit", "")),
            )
            for item in ops["charts"]
        )
        + "\n</div>"
    )
    retention = render_table(ops["retention"])
    rollback = kv_table(ops["rollback"], ("State", "状态"))
    feedback = render_table(ops["feedback_rows"])
    return "\n".join(
        [
            section(
                "SLOs",
                "SLO 指标",
                kpi_grid(ops["kpis"]) + slos,
            ),
            section("Alerts", "告警状态", alerts),
            section(
                "Flywheel & release", "飞轮与发布", flywheel
            ),
            section("Feedback dashboard", "反馈看板", feedback),
            section("Service health", "服务健康", services),
            section(
                "Cluster placement and Docker/Kubernetes allocation",
                "集群与容器分配",
                render_table(ops["cluster_rows"]),
            ),
            section("Resource utilization", "资源利用率", resources),
            section("24h ops trends", "24 小时趋势", charts),
            section("Retention & rollback", "保留与回滚", retention + rollback),
            action_bar(
                [
                    link(
                        "open smoke report",
                        "打开 smoke report",
                        "smoke-report.json",
                    ),
                    link(
                        "open reference telemetry",
                        "打开参考遥测",
                        "scale-telemetry.json",
                    ),
                    link(
                        "open Grafana dashboard",
                        "打开 Grafana 仪表板",
                        "../../rtlcodingagent/telemetry/grafana/rtlcodingagent.json",
                    ),
                    link(
                        "open Prometheus config",
                        "打开 Prometheus 配置",
                        "../../rtlcodingagent/telemetry/prometheus.yml",
                    ),
                    link(
                        "open alert rules",
                        "打开告警规则",
                        "../../rtlcodingagent/telemetry/alerts.yml",
                    ),
                    button(
                        "copy golden-tier command",
                        "复制 golden 档命令",
                        'data-copy="make smoke"',
                    ),
                    button(
                        "copy model-tier command",
                        "复制模型档命令",
                        'data-copy="SMOKE_WITH_MODEL=1 make smoke"',
                    ),
                    button(
                        "copy metrics scrape command",
                        "复制指标抓取命令",
                        'data-copy="curl -fsS http://127.0.0.1:9100/metrics | head -n 40"',
                    ),
                    button(
                        "copy PromQL check command",
                        "复制 PromQL 检查命令",
                        'data-copy="promtool check config rtlcodingagent/telemetry/prometheus.yml"',
                    ),
                    doc_link("open ops runbook", "打开运维手册", "ops-runbook"),
                ]
            ),
        ]
    )


def _feedback_body() -> str:
    feedback_extra = (
        '<div class="feedback-field">'
        f'<label for="fb-task">{bi("span", "Task ID (optional)", "任务编号（可选）")}</label>'
        '<input id="fb-task" name="task_id" maxlength="160" '
        'data-en-placeholder="smoke-counter8" data-zh-placeholder="smoke-counter8"></div>'
        '<div class="feedback-field">'
        f'<label for="fb-gate">{bi("span", "Gate (optional)", "门禁（可选）")}</label>'
        '<input id="fb-gate" name="gate" maxlength="160" '
        'data-en-placeholder="compile / sim / ppa" data-zh-placeholder="compile / sim / ppa"></div>'
        '<div class="feedback-field">'
        f'<label for="fb-flow">{bi("span", "Flow (optional)", "流程（可选）")}</label>'
        '<input id="fb-flow" name="flow" maxlength="160" '
        'data-en-placeholder="data -> model -> training" data-zh-placeholder="data -> model -> training"></div>'
        '<div class="feedback-field">'
        f'<label for="fb-trace">{bi("span", "Trace reference (optional)", "trace 引用（可选）")}</label>'
        '<input id="fb-trace" name="trace_ref" maxlength="240" '
        'data-en-placeholder="trace-4821" data-zh-placeholder="trace-4821"></div>'
    )
    note_en = (
        "Dashboard submissions POST to the local collector automatically, retry from "
        "browser storage when offline, and are verified or rejected by an engineer "
        "before export as augmentation candidates. Repository credentials are never "
        "requested."
    )
    note_zh = (
        "看板提交会自动 POST 到本地采集服务，离线时保存在浏览器存储中重试，经工程师核验或拒绝后再导出为数据增强候选。"
        "不收集仓库凭据。"
    )
    return "\n".join(
        [
            section(
                "Feedback submission",
                "反馈提交",
                feedback_form(
                    "http://127.0.0.1:8787/feedback",
                    extra_fields=feedback_extra,
                    queue_key="rtl-feedback-queue",
                    include_audio_note=False,
                ),
                note_en,
                note_zh,
            ),
            action_bar(
                [
                    button(
                        "copy feedback collector command",
                        "复制反馈采集命令",
                        'data-copy="python -m rtlcodingagent.harness.user_feedback_collector serve --store artifacts/smoke/user-feedback.jsonl --port 8787"',
                    ),
                    button(
                        "copy feedback export command",
                        "复制反馈导出命令",
                        'data-copy="python -m rtlcodingagent.harness.user_feedback_collector export --store artifacts/smoke/user-feedback.jsonl --out artifacts/smoke/feedback-augmentation.jsonl"',
                    ),
                ]
            ),
        ]
    )


def _people_body() -> str:
    return personnel_management(STAGE_NAMES)


def _smoke_run_button(stage_en: str, stage_zh: str, command: str) -> str:
    return action_bar(
        [
            button(
                f"run {stage_en} smoke",
                f"运行{stage_zh} smoke",
                f'data-copy="{esc(command)}"',
            )
        ]
    )


def _smoke_body(report: dict, trace: dict) -> str:
    tier = str(report.get("tier", ""))
    model_id = str(report.get("model_id", "")) or "recorded golden patch"
    quantization = str(report.get("quantization", "")) or "-"
    task_id = str(report.get("task_id", ""))
    top = str(report.get("top", ""))
    profile = str(report.get("profile", ""))
    wall_s = report.get("wall_s", "?")
    reward = report.get("reward", "")
    gate = report.get("gate", "")
    turns = trace.get("turns", [])
    final_rtl = str(trace.get("final_rtl", ""))
    tool_calls = report.get("tool_calls", [])
    files = sorted({str(name) for call in tool_calls for name in call.get("files", [])})
    files_text = ", ".join(files) if files else "-"
    acceptance = report.get("acceptance", {})
    acceptance_rows = "\n".join(
        f"<tr><td>{bi('span', *ACCEPTANCE_LABELS.get(name, (str(name), str(name))))}</td>"
        f"<td>{badge(bool(passed))}</td></tr>"
        for name, passed in acceptance.items()
    )
    tool_rows = "\n".join(_tool_call_row(call) for call in tool_calls)
    turn_rows = "\n".join(_turn_row(step, turn) for step, turn in enumerate(turns))
    stage_smokes = report.get("stage_smokes", {})
    counters = report.get("funnel_counters", {})
    funnel_labels = {
        "ingest": ("ingest", "入库"),
        "normalize": ("normalize", "规范化"),
        "dedup": ("deduplicate", "去重"),
        "split": ("split", "切分"),
    }
    funnel_rows = [
        {
            "stage_en": funnel_labels.get(stage, (stage, stage))[0],
            "stage_zh": funnel_labels.get(stage, (stage, stage))[1],
            "kept": f"{int(entry.get('kept', 0)):,}",
            "dropped": f"{int(entry.get('dropped', 0)):,}",
        }
        for stage, entry in counters.items()
    ]
    smoke_funnel = (
        funnel_table(
            {
                "columns": [
                    {"key": "stage", "label_en": "stage", "label_zh": "阶段", "format": "bilingual"},
                    {"key": "kept", "label_en": "kept", "label_zh": "保留"},
                    {"key": "dropped", "label_en": "dropped", "label_zh": "丢弃"},
                ],
                "rows": funnel_rows,
            },
            "kept",
            "dropped",
        )
        if funnel_rows
        else ""
    )

    smoke_data = f"""{smoke_funnel}<table>
<tr>{bi("th", "task", "任务")}<td><code>{esc(task_id)}</code></td></tr>
<tr>{bi("th", "top module", "top 模块")}<td><code>{esc(top)}</code></td></tr>
<tr>{bi("th", "design files", "设计文件")}<td>{esc(files_text)}</td></tr>
</table>"""
    model_smoke = stage_smokes.get("model", {})
    smoke_model = f"""<table>
<tr>{bi("th", "tier", "档位")}<td><code>{esc(tier)}</code></td></tr>
<tr>{bi("th", "model", "模型")}<td><code>{esc(model_id)}</code></td></tr>
<tr>{bi("th", "quantization", "量化")}<td><code>{esc(quantization)}</code></td></tr>
<tr>{bi("th", "config check", "配置校验")}<td><code>{esc(model_smoke.get("summary", "-"))}</code></td></tr>
</table>"""
    train_smoke = stage_smokes.get("training", {})
    smoke_training = f"""<table>
<tr>{bi("th", "mode", "模式")}<td><code>{esc(train_smoke.get("mode", "-"))}</code></td></tr>
<tr>{bi("th", "SFT rows", "SFT 样本数")}<td>{esc(train_smoke.get("sft_rows", "-"))}</td></tr>
<tr>{bi("th", "outcome reward", "结果奖励")}<td>{esc(train_smoke.get("outcome_reward", "-"))}</td></tr>
<tr>{bi("th", "OPD combined", "OPD 组合奖励")}<td>{esc(train_smoke.get("opd_combined", "-"))}</td></tr>
<tr>{bi("th", "status", "状态")}<td>{badge(bool(train_smoke.get("ok")))}</td></tr>
</table>"""
    infer_smoke = stage_smokes.get("inference", {})
    smoke_inference = f"""<table>
<tr>{bi("th", "total wall", "总墙钟")}<td>{esc(wall_s)} s</td></tr>
<tr>{bi("th", "model", "模型")}<td><code>{esc(model_id)}</code></td></tr>
<tr>{bi("th", "quantization", "量化")}<td><code>{esc(quantization)}</code></td></tr>
<tr>{bi("th", "reward", "奖励")}<td>{esc(reward)}</td></tr>
<tr>{bi("th", "gate", "门")}<td><code>{esc(gate)}</code></td></tr>
<tr>{bi("th", "TTFT p50", "TTFT p50")}<td>{esc(infer_smoke.get("ttft_p50_ms", "-"))} ms</td></tr>
<tr>{bi("th", "throughput", "吞吐")}<td>{esc(infer_smoke.get("mock_tok_s", "-"))} tok/s</td></tr>
</table>
<div class="actions">
{button("show / hide final RTL", "展开 / 收起最终 RTL", 'data-toggle="final-rtl"')}
{button("copy final RTL", "复制最终 RTL", 'data-copy-target="final-rtl"')}
</div>
<pre id="final-rtl">{esc(final_rtl)}</pre>"""
    trace_json = json.dumps(trace, ensure_ascii=False, indent=2)
    smoke_harness = f"""<table>
<tr>{bi("th", "tool", "工具")}{bi("th", "top", "top")}{bi("th", "simulator", "仿真器")}{bi("th", "files", "文件")}</tr>
{tool_rows}
</table>
<table>
<tr>{bi("th", "step", "步骤")}{bi("th", "call", "调用")}{bi("th", "arguments", "参数")}{bi("th", "return", "返回")}</tr>
{turn_rows}
</table>
<div class="actions">
{link("open episode trace", "打开 episode trace", "episode-trace.json")}
{button("show / hide trace JSON", "展开 / 收起 trace JSON", 'data-toggle="trace-json"')}
</div>
<pre id="trace-json" hidden>{esc(trace_json)}</pre>"""
    eval_smoke = stage_smokes.get("eval", {})
    smoke_acceptance = f"""<table>
<tr>{bi("th", "check", "检查项")}{bi("th", "result", "结果")}</tr>
{acceptance_rows}
</table>
<table>
<tr>{bi("th", "suites", "评测套件")}<td>{esc(eval_smoke.get("suites", "-"))}</td></tr>
<tr>{bi("th", "mean pass@k", "平均 pass@k")}<td>{esc(eval_smoke.get("mean_pass_at_k", "-"))}</td></tr>
<tr>{bi("th", "eval gate", "评测门禁")}<td><code>{esc(eval_smoke.get("gate", "-"))}</code></td></tr>
</table>"""
    safety_smoke = stage_smokes.get("safety", {})
    smoke_safety = f"""<table>
<tr>{bi("th", "8-gram overlap", "8-gram 重叠")}<td>{esc(safety_smoke.get("overlap_8gram", "-"))}</td></tr>
<tr>{bi("th", "disagree KL stripped", "分歧剥离 KL")}<td><code>{esc(safety_smoke.get("disagree_kl_stripped", "-"))}</code></td></tr>
<tr>{bi("th", "status", "状态")}<td>{badge(bool(safety_smoke.get("ok")))}</td></tr>
</table>"""
    stage_ms = report.get("stage_ms", {})
    peak_ms = max((float(v) for v in stage_ms.values()), default=0.0)
    stage_rows = "\n".join(
        f'<tr><td>{esc(name)}</td><td class="num">'
        f'<span class="bar" style="width:{(120.0 * float(ms) / peak_ms) if peak_ms else 0:.1f}px"></span>'
        f"{float(ms):g} ms</td></tr>"
        for name, ms in stage_ms.items()
    )
    ops_smoke = stage_smokes.get("ops", {})
    smoke_ops = f"""<table>
<tr>{bi("th", "stage", "阶段")}{bi("th", "ms", "毫秒", 'class="num"')}</tr>
{stage_rows}
<tr>{bi("th", "trace spans", "Trace span 数")}<td>{esc(ops_smoke.get("spans", "-"))}</td></tr>
<tr>{bi("th", "feedback verified", "已核验反馈")}<td>{esc(ops_smoke.get("feedback_verified", "-"))}</td></tr>
<tr>{bi("th", "aug exported", "导出增强数")}<td>{esc(ops_smoke.get("aug_exported", "-"))}</td></tr>
<tr>{bi("th", "total wall", "总墙钟")}<td>{esc(wall_s)} s</td></tr>
<tr>{bi("th", "profile", "profile")}<td><code>{esc(profile)}</code></td></tr>
</table>"""
    return "\n".join(
        [
            section(
                "Data funnel",
                "数据漏斗",
                smoke_data + _smoke_run_button("data", "数据", "make smoke"),
            ),
            section(
                "Model configuration",
                "模型配置",
                smoke_model + _smoke_run_button("model", "模型", "SMOKE_WITH_MODEL=1 make smoke"),
            ),
            section(
                "Training",
                "训练",
                smoke_training + _smoke_run_button("training", "训练", "make smoke"),
            ),
            section(
                "Inference",
                "推理",
                smoke_inference + _smoke_run_button("inference", "推理", "make smoke"),
            ),
            section(
                "Harness",
                "Harness",
                smoke_harness + _smoke_run_button("harness", "harness", "make smoke"),
            ),
            section(
                "Eval acceptance",
                "评测验收",
                smoke_acceptance + _smoke_run_button("eval", "评测", "make smoke"),
            ),
            section(
                "Safety gates",
                "安全门禁",
                smoke_safety
                + _smoke_run_button(
                    "safety",
                    "安全",
                    "python -m rtlcodingagent.harness.smoke_episode_runner "
                    "--profile data/smoke/smoke_profile.yaml --live-sandbox",
                ),
            ),
            section(
                "Ops timing",
                "运维耗时",
                smoke_ops + _smoke_run_button("ops", "运维", "make smoke"),
            ),
        ]
    )


def render_smoke_dashboard(report: dict, trace: dict, telemetry: dict | None = None) -> str:
    tel = telemetry if telemetry is not None else build_dashboard_telemetry()
    bodies = {
        "data": _data_body(tel),
        "annotation": _annotation_body(tel),
        "model": _model_body(tel),
        "training": _training_body(tel),
        "inference": _inference_body(tel),
        "harness": _harness_body(tel),
        "eval": _eval_body(tel),
        "safety": _safety_body(tel),
        "ops": _ops_body(tel),
        "feedback": _feedback_body(),
        "people": _people_body(),
        "smoke": _smoke_body(report, trace),
    }
    sections = "\n".join(
        stage_panel(key, bodies[key], active=key == STAGE_ORDER[0]) for key in STAGE_ORDER
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RTL Coding Agent Dashboard</title>
<style>{STYLE}</style>
</head>
<body>
<header class="top">
<h1 data-en="RTL Coding Agent Dashboard" data-zh="RTL Coding Agent Dashboard">RTL Coding Agent Dashboard</h1>
<div class="header-controls">
{theme_switcher()}
{language_switcher()}
{account_switcher()}
</div>
</header>
{signed_out_notice()}
{no_access_notice()}
{stage_tabs(STAGE_ORDER, STAGE_NAMES)}
{sections}
{account_dialog()}
{dashboard_config("rtl-dashboard-session")}
<script>{SCRIPT}</script>
</body>
</html>
"""


def write_smoke_dashboard(out_dir: pathlib.Path) -> pathlib.Path:
    """Write `dashboard.html` and `scale-telemetry.json`; return dashboard path."""
    report = json.loads((out_dir / "smoke-report.json").read_text(encoding="utf-8"))
    trace = json.loads((out_dir / "episode-trace.json").read_text(encoding="utf-8"))
    telemetry = build_dashboard_telemetry()
    out_path = out_dir / "dashboard.html"
    out_path.write_text(
        render_smoke_dashboard(report, trace, telemetry=telemetry),
        encoding="utf-8",
    )
    (out_dir / "scale-telemetry.json").write_text(
        json.dumps(telemetry, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return out_path
