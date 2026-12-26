"""Self-contained bilingual HTML dashboard for a local smoke episode.

Reads `artifacts/smoke/` (`smoke-report.json`, `episode-trace.json`), local
pipeline artifacts and repository configs, then writes `dashboard.html` plus
`scale-telemetry.json` next to them. Every lifecycle tab renders this run's
actual local artifacts and configs. The DOCS tab renders the bilingual Markdown
documentation from `README.md` and `docs/*.md` as grouped sub-documents.
"""

from __future__ import annotations

import json
import pathlib

from .dashboard_actuals import build_actual_dashboard_telemetry
from .dashboard_visual_components import (
    SCRIPT,
    STYLE,
    account_dialog,
    account_switcher,
    action_bar,
    bi,
    button,
    chart_grid,
    dashboard_config,
    dashboard_header,
    dataset_browser,
    docs_browser,
    esc,
    feedback_form,
    funnel_table,
    histogram_chart,
    kpi_grid,
    language_switcher,
    load_docs_sections,
    no_access_notice,
    personnel_management,
    render_table,
    section,
    signed_out_notice,
    stage_panel,
    stage_tabs,
    subsection,
    task_panel,
    task_switcher,
    theme_switcher,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
REPO_URL = "https://github.com/jerrylitech/RTLCodingAgent"
DOC_GROUPS = [
    {
        "title_en": "System Design",
        "title_zh": "系统设计",
        "slugs": ["readme", "architecture", "engineering-challenges", "tutorial"],
    },
    {
        "title_en": "1 / DATA",
        "title_zh": "1 / 数据",
        "slugs": [
            "data-spec",
            "data-splits",
            "dataset-budget",
            "scale-and-units",
            "ic-task-taxonomy",
        ],
    },
    {
        "title_en": "2 / MODEL",
        "title_zh": "2 / 模型",
        "slugs": ["model-selection", "eda-semantic-delta"],
    },
    {
        "title_en": "3 / TRAINING",
        "title_zh": "3 / 训练",
        "slugs": ["training-objectives", "reward-design"],
    },
    {
        "title_en": "4 / INFERENCE",
        "title_zh": "4 / 推理",
        "slugs": ["distributed"],
    },
    {
        "title_en": "5 / HARNESS",
        "title_zh": "5 / HARNESS",
        "slugs": ["context-ontology", "trajectory-schema"],
    },
    {
        "title_en": "6 / EVAL",
        "title_zh": "6 / 评测",
        "slugs": ["eval-signoff", "smoke-test"],
    },
    {
        "title_en": "7 / SAFETY",
        "title_zh": "7 / 安全",
        "slugs": ["safety-playbook"],
    },
    {
        "title_en": "8 / OPS",
        "title_zh": "8 / 运维",
        "slugs": ["ops-runbook"],
    },
]

STAGE_NAMES = {
    "data": ("DATA", "数据"),
    "model": ("MODEL", "模型"),
    "training": ("TRAINING", "训练"),
    "inference": ("INFERENCE", "推理"),
    "harness": ("HARNESS", "HARNESS"),
    "eval": ("EVAL", "评测"),
    "safety": ("SAFETY", "安全"),
    "ops": ("OPS", "运维"),
    "annotation": ("ANNOTATION", "标注"),
    "feedback": ("FEEDBACK", "反馈"),
    "people": ("PEOPLE", "人员"),
    "docs": ("DOCS", "文档"),
}

STAGE_ORDER = (
    "data",
    "model",
    "training",
    "inference",
    "harness",
    "eval",
    "safety",
    "ops",
    "annotation",
    "feedback",
    "people",
    "docs",
)

TASK_STAGE_KEYS = (
    "data",
    "model",
    "training",
    "inference",
    "harness",
    "eval",
    "safety",
    "ops",
)

TASK_KEY = "20261226"
TASKS = [
    (TASK_KEY, "20261226 Test", "20261226 测试"),
]

STAGE_TEST_COMMANDS = {
    "data": ("data", "数据", "make smoke"),
    "model": ("model", "模型", "SMOKE_WITH_MODEL=1 make smoke"),
    "training": ("training", "训练", "make smoke"),
    "inference": ("inference", "推理", "make smoke"),
    "harness": ("harness", "harness", "make smoke"),
    "eval": ("eval", "评测", "make smoke"),
    "safety": (
        "safety",
        "安全",
        (
            "python -m rtlcodingagent.harness.smoke_episode_runner "
            "--profile data/smoke/smoke_profile.yaml --live-sandbox"
        ),
    ),
    "ops": ("ops", "运维", "make smoke"),
}


def dashboard_link(out_dir: pathlib.Path) -> str:
    """`file://` link to the dashboard page, printed to the terminal by the CLI."""
    return (out_dir / "dashboard.html").resolve().as_uri()


def _kv_rows(rows: list[dict]) -> str:
    body = "\n".join(
        f"<tr>{bi('th', str(row.get('label_en', '')), str(row.get('label_zh', '')))}"
        f"<td>{esc(row.get('value', ''))}</td></tr>"
        for row in rows
    )
    return f'<div class="table-wrap"><table>{body}</table></div>' if body else ""


def _inline_file(
    rel: str,
    title_en: str | None = None,
    title_zh: str | None = None,
    max_chars: int = 12000,
) -> str:
    path = REPO_ROOT / rel
    if not path.exists():
        text = "Not present in this local run."
    else:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            text = "Unreadable file."
    if len(text) > max_chars:
        text = text[:max_chars] + f"\n... truncated ({len(text)} chars total)"
    label_en = title_en or pathlib.PurePosixPath(rel).name
    label_zh = title_zh or label_en
    source = f'<div class="file-source"><code>{esc(rel)}</code></div>'
    return subsection(label_en, label_zh, f"{source}<pre>{esc(text)}</pre>")


def _sft_train_rows() -> str:
    path = REPO_ROOT / "artifacts" / "sft" / "train_set.jsonl"
    rows = []
    if path.exists():
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            messages = item.get("messages") or []
            chars = {str(m.get("role", "")): len(str(m.get("content", ""))) for m in messages}
            assistant = next(
                (str(m.get("content", "")) for m in messages if m.get("role") == "assistant"),
                "",
            )
            preview = assistant.replace("\n", " ")[:96]
            rows.append(
                f"<tr><td>{index}</td><td>{chars.get('user', 0)}</td>"
                f"<td>{chars.get('assistant', 0)}</td><td><code>{esc(preview)}</code></td></tr>"
            )
    if not rows:
        return "<p>No rows in artifacts/sft/train_set.jsonl.</p>"
    return (
        '<div class="table-wrap"><table>'
        f"<tr><th>#</th><th>user chars</th><th>assistant chars</th><th>assistant preview</th></tr>"
        f"{''.join(rows)}</table></div>"
    )


def _rl_pool_rows() -> str:
    path = REPO_ROOT / "artifacts" / "rl" / "train.parquet"
    if not path.exists():
        return "<p>No rows in artifacts/rl/train.parquet.</p>"
    try:
        import pyarrow.parquet as pq

        parquet_rows = pq.read_table(path).to_pylist()
    except Exception:  # noqa: BLE001 - optional parquet reader
        return "<p>Parquet reader unavailable for artifacts/rl/train.parquet.</p>"
    rows = []
    for index, item in enumerate(parquet_rows, start=1):
        extra = item.get("extra_info") or {}
        if isinstance(extra, str):
            try:
                extra = json.loads(extra)
            except json.JSONDecodeError:
                extra = {}
        prompt = item.get("prompt")
        prompt_chars = len(str(prompt)) if prompt is not None else 0
        reward = item.get("reward_model") or {}
        if isinstance(reward, str):
            try:
                reward = json.loads(reward)
            except json.JSONDecodeError:
                reward = {}
        rows.append(
            f"<tr><td>{index}</td><td><code>{esc(extra.get('instance_id', ''))}</code></td>"
            f"<td>{esc(item.get('data_source', ''))}</td><td>{esc(item.get('ability', ''))}</td>"
            f"<td>{prompt_chars}</td><td>{len(str(reward.get('ground_truth', '')))}</td></tr>"
        )
    if not rows:
        return "<p>No rows in artifacts/rl/train.parquet.</p>"
    return (
        '<div class="table-wrap"><table>'
        "<tr><th>#</th><th>instance_id</th><th>data_source</th><th>ability</th>"
        "<th>prompt chars</th><th>ground_truth chars</th></tr>"
        f"{''.join(rows)}</table></div>"
    )


def _actual_training_body(actual: dict) -> str:
    local_parts = [kpi_grid(actual["kpis"]), _kv_rows(actual.get("rows", []))]
    if actual.get("steps"):
        local_parts.append(subsection("Steps", "步指标", render_table(actual["steps"])))
    opd_body = (
        subsection("Local", "本地", "\n".join(local_parts))
        + subsection("Cloud", "云端", render_table(actual["opd_cloud"]))
    )
    sections = [
        section("SFT", "SFT", render_table(actual["sft"])),
        section("OPD", "OPD", opd_body),
        section("RL", "RL", render_table(actual["rl"])),
    ]
    if actual.get("artifacts"):
        sections.append(
            section("Training data views", "训练数据视图", render_table(actual["artifacts"]))
        )
    return "\n".join(sections)


def _docs_body(root: pathlib.Path = REPO_ROOT) -> str:
    sections = load_docs_sections(root, DOC_GROUPS, REPO_URL)
    return section(
        "Project documentation",
        "项目文档",
        docs_browser(DOC_GROUPS, sections, REPO_URL),
        "README.md and docs/*.md, grouped by System Design and the eight lifecycle stages.",
        "README.md 与 docs/*.md，按系统设计与八个生命周期阶段分组。",
    )


def _data_body(tel: dict) -> str:
    data = tel["data"]
    profile = chart_grid(
        [
            histogram_chart(
                chart["title_en"],
                chart["title_zh"],
                chart["bins"],
                chart["color"],
            )
            for chart in data.get("profile_charts", [])
        ]
    )
    parts = [
        section(
            "Data pipeline",
            "数据流程",
            kpi_grid(data["kpis"])
            + subsection("Stage counts", "阶段计数", funnel_table(data["stages"], "output", "dropped"))
            + subsection("Split counts", "切分计数", render_table(data["splits"])),
        ),
        section("Dataset distributions", "数据分布", profile),
        section(
            "Dataset browser",
            "样本浏览器",
            dataset_browser(data["dataset_browser"]),
        ),
        section("Mixing", "数据配比", render_table(data["mix"])),
        section(
            "Split manifest",
            "切分 manifest",
            _inline_file("artifacts/splits/manifest.json", "manifest.json", "manifest.json"),
        ),
        section(
            "SFT train rows",
            "SFT 训练集行",
            _sft_train_rows(),
        ),
        section(
            "RL train pool rows",
            "RL 训练池行",
            _rl_pool_rows(),
        ),
    ]
    return "\n".join(parts)


def _annotation_body(tel: dict) -> str:
    annotation = tel.get("annotation") or tel["data"].get("annotation") or {}
    kpis = annotation.get("kpis", [])
    tasks = annotation.get("tasks")
    parts = [kpi_grid(kpis)]
    if tasks:
        parts.append(render_table(tasks))
    return section(
        "Annotation queue",
        "标注队列",
        "\n".join(parts),
    )


def _model_body(tel: dict) -> str:
    model = tel["model"]
    return "\n".join(
        [
            section(
                "Model and training configs",
                "模型与训练配置",
                kpi_grid(model["kpis"]) + render_table(model["configs"]),
            ),
            section("Model runs", "模型运行", render_table(model["runs"])),
            section(
                "OPSD report",
                "OPSD 报告",
                _inline_file(
                    "artifacts/opd/local/opsd_report.json",
                    "opsd_report.json",
                    "opsd_report.json",
                    max_chars=12000,
                ),
            ),
            section(
                "Training config files",
                "训练配置文件",
                "\n".join(
                    [
                        _inline_file(
                            "rtlcodingagent/train/configs/sft.yaml",
                            "sft.yaml",
                            "sft.yaml",
                        ),
                        _inline_file(
                            "rtlcodingagent/train/configs/opd.yaml",
                            "opd.yaml",
                            "opd.yaml",
                        ),
                        _inline_file(
                            "rtlcodingagent/train/configs/bailian_opd.yaml",
                            "bailian_opd.yaml",
                            "bailian_opd.yaml",
                        ),
                    ]
                ),
            ),
        ]
    )


def _training_body(tel: dict) -> str:
    return _actual_training_body(tel["training"])


def _inference_body(tel: dict) -> str:
    inference = tel["inference"]
    return "\n".join(
        [
            section(
                "Serving and rollout",
                "服务与 rollout",
                kpi_grid(inference["kpis"])
                + subsection(
                    "Endpoint defaults", "端点默认值", render_table(inference["endpoints"])
                )
                + subsection(
                    "OPD rollout config", "OPD rollout 配置", render_table(inference["rollout"])
                ),
            ),
            section(
                "Serving scripts and report",
                "服务脚本与报告",
                "\n".join(
                    [
                        _inline_file(
                            "rtlcodingagent/serve/launch_vllm.sh",
                            "launch_vllm.sh",
                            "launch_vllm.sh",
                        ),
                        _inline_file(
                            "rtlcodingagent/serve/launch_teacher.sh",
                            "launch_teacher.sh",
                            "launch_teacher.sh",
                        ),
                        _inline_file(
                            "rtlcodingagent/serve/benchmark_throughput.py",
                            "benchmark_throughput.py",
                            "benchmark_throughput.py",
                        ),
                        _inline_file(
                            "artifacts/smoke/smoke-report.json",
                            "smoke-report.json",
                            "smoke-report.json",
                        ),
                    ]
                ),
            ),
        ]
    )


def _harness_body(tel: dict, trace: dict) -> str:
    harness = tel["harness"]
    final_rtl = str(trace.get("final_rtl", ""))
    final_rtl_block = (
        '<div class="actions">'
        + button("show / hide final RTL", "展开 / 收起最终 RTL", 'data-toggle="final-rtl"')
        + button("copy final RTL", "复制最终 RTL", 'data-copy-target="final-rtl"')
        + f'</div><pre id="final-rtl">{esc(final_rtl)}</pre>'
    )
    return "\n".join(
        [
            section(
                "Harness overview",
                "Harness 概览",
                kpi_grid(harness["kpis"]),
            ),
            section("Episode turns", "Episode 轮次", render_table(harness["turns"])),
            section("Harness registry", "Harness 注册表", render_table(harness["harnesses"])),
            section("Tool schemas", "工具 schema", render_table(harness["tools"])),
            section("Final RTL", "最终 RTL", final_rtl_block),
            section(
                "Episode trace and harness source",
                "Episode trace 与 harness 源码",
                "\n".join(
                    [
                        _inline_file(
                            "artifacts/smoke/episode-trace.json",
                            "episode-trace.json",
                            "episode-trace.json",
                        ),
                        _inline_file(
                            "artifacts/smoke/smoke-report.json",
                            "smoke-report.json",
                            "smoke-report.json",
                        ),
                        _inline_file(
                            "rtlcodingagent/harness/harness_registry.py",
                            "harness_registry.py",
                            "harness_registry.py",
                        ),
                        _inline_file(
                            "rtlcodingagent/harness/tool_call_schema.py",
                            "tool_call_schema.py",
                            "tool_call_schema.py",
                        ),
                    ]
                ),
            ),
        ]
    )


def _eval_body(tel: dict) -> str:
    evaluation = tel["eval"]
    return "\n".join(
        [
            section(
                "Eval summary",
                "评测摘要",
                kpi_grid(evaluation["kpis"]),
            ),
            section("Baseline suites", "基线套件", render_table(evaluation["suites"])),
            section(
                "Frozen internal benchmark", "冻结内部基准", render_table(evaluation["internal"])
            ),
            section(
                "Eval artifacts",
                "评测产物",
                "\n".join(
                    [
                        _inline_file(
                            "artifacts/smoke/smoke-report.json",
                            "smoke-report.json",
                            "smoke-report.json",
                        ),
                        _inline_file(
                            "artifacts/smoke/stage_runs/eval/baseline.json",
                            "baseline.json",
                            "baseline.json",
                        ),
                        _inline_file(
                            "artifacts/benchmarks/internal/manifest.json",
                            "manifest.json",
                            "manifest.json",
                        ),
                    ]
                ),
            ),
        ]
    )


def _safety_body(tel: dict) -> str:
    safety = tel["safety"]
    return "\n".join(
        [
            section(
                "Safety checks",
                "安全检查",
                kpi_grid(safety["kpis"]),
            ),
            section("Probe values", "探针值", render_table(safety["checks"])),
            section("Contamination policy", "污染策略", render_table(safety["policy"])),
            section(
                "Safety artifacts",
                "安全产物",
                "\n".join(
                    [
                        _inline_file(
                            "artifacts/smoke/smoke-report.json",
                            "smoke-report.json",
                            "smoke-report.json",
                        ),
                        _inline_file(
                            "artifacts/benchmarks/internal/manifest.json",
                            "manifest.json",
                            "manifest.json",
                        ),
                    ]
                ),
            ),
        ]
    )


def _ops_body(tel: dict) -> str:
    ops = tel["ops"]
    return "\n".join(
        [
            section(
                "Ops overview",
                "运维概览",
                kpi_grid(ops["kpis"]),
            ),
            section("Stage timings", "阶段耗时", render_table(ops["timings"])),
            section("Trace spans", "Trace span", render_table(ops["traces"])),
            section("Feedback and augmentation", "反馈与增强", render_table(ops["feedback"])),
            section("Telemetry services", "遥测服务", render_table(ops["services"])),
            section("Alert rules", "告警规则", render_table(ops["alerts"])),
            section(
                "Ops artifacts and configs",
                "运维产物与配置",
                "\n".join(
                    [
                        _inline_file(
                            "artifacts/smoke/smoke-report.json",
                            "smoke-report.json",
                            "smoke-report.json",
                        ),
                        _inline_file(
                            "artifacts/smoke/scale-telemetry.json",
                            "scale-telemetry.json",
                            "scale-telemetry.json",
                        ),
                        _inline_file(
                            "artifacts/smoke/stage_runs/ops/user-feedback.jsonl",
                            "user-feedback.jsonl",
                            "user-feedback.jsonl",
                        ),
                        _inline_file(
                            "rtlcodingagent/telemetry/grafana/rtlcodingagent.json",
                            "rtlcodingagent.json (Grafana)",
                            "rtlcodingagent.json (Grafana)",
                        ),
                        _inline_file(
                            "rtlcodingagent/telemetry/prometheus.yml",
                            "prometheus.yml",
                            "prometheus.yml",
                        ),
                        _inline_file(
                            "rtlcodingagent/telemetry/alerts.yml",
                            "alerts.yml",
                            "alerts.yml",
                        ),
                        _inline_file(
                            "rtlcodingagent/telemetry/compose.yml",
                            "compose.yml",
                            "compose.yml",
                        ),
                    ]
                ),
            ),
            action_bar(
                [
                    button(
                        "copy golden-tier command",
                        "复制 golden 档命令",
                        'data-copy="make smoke"',
                    ),
                ]
            ),
        ]
    )


def _feedback_body(tel: dict) -> str:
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
        "Submissions are POSTed to the local collector, retried from browser storage "
        "when offline, and reviewed by an engineer before export as augmentation "
        "candidates. Repository credentials are never requested."
    )
    note_zh = (
        "提交内容通过 POST 发送至本地采集服务，离线时保存在浏览器存储中重试，"
        "经工程师核验后再导出为增强候选。不收集仓库凭据。"
    )
    parts = []
    feedback_table = (tel.get("ops") or {}).get("feedback")
    if feedback_table and feedback_table.get("rows"):
        parts.append(
            section(
                "Verified feedback",
                "已验证反馈",
                render_table(feedback_table),
            )
        )
    parts.extend(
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
    return "\n".join(parts)


def _people_body() -> str:
    return personnel_management(STAGE_NAMES)


def _smoke_run_button(stage_en: str, stage_zh: str, command: str) -> str:
    return action_bar(
        [
            button(
                f"run {stage_en} test",
                f"运行{stage_zh}测试",
                f'data-copy="{esc(command)}"',
            )
        ]
    )


def render_smoke_dashboard(
    report: dict,
    trace: dict,
    telemetry: dict | None = None,
    docs_root: pathlib.Path | None = None,
) -> str:
    tel = telemetry if telemetry is not None else build_actual_dashboard_telemetry()
    bodies = {
        "data": _data_body(tel),
        "model": _model_body(tel),
        "training": _training_body(tel),
        "inference": _inference_body(tel),
        "harness": _harness_body(tel, trace),
        "eval": _eval_body(tel),
        "safety": _safety_body(tel),
        "ops": _ops_body(tel),
        "annotation": _annotation_body(tel),
        "feedback": _feedback_body(tel),
        "people": _people_body(),
        "docs": _docs_body(docs_root or REPO_ROOT),
    }
    sections = []
    for key in STAGE_ORDER:
        body = bodies[key]
        command = STAGE_TEST_COMMANDS.get(key)
        if command:
            stage_en, stage_zh, copy_command = command
            body = task_panel(
                TASK_KEY,
                body + "\n" + _smoke_run_button(stage_en, stage_zh, copy_command),
                active=True,
            )
        sections.append(stage_panel(key, body, active=key == STAGE_ORDER[0]))
    header = dashboard_header(
        "💻 RTL Coding Agent",
        "💻 RTL Coding Agent",
        theme_switcher()
        + language_switcher()
        + task_switcher(TASKS)
        + account_switcher(),
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RTL Coding Agent</title>
<style>{STYLE}</style>
</head>
<body>
{header}
{signed_out_notice()}
{no_access_notice()}
{stage_tabs(STAGE_ORDER, STAGE_NAMES)}
{chr(10).join(sections)}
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
    telemetry = build_actual_dashboard_telemetry()
    out_path = out_dir / "dashboard.html"
    out_path.write_text(
        render_smoke_dashboard(report, trace, telemetry=telemetry, docs_root=REPO_ROOT),
        encoding="utf-8",
    )
    (out_dir / "scale-telemetry.json").write_text(
        json.dumps(telemetry, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return out_path


def write_site_dashboard(
    site_dir: pathlib.Path | None = None,
    smoke_dir: pathlib.Path | None = None,
) -> pathlib.Path:
    """Publish the dashboard as the project homepage while preserving the old page as docs.html."""
    root = pathlib.Path(__file__).resolve().parents[2]
    site = pathlib.Path(site_dir) if site_dir is not None else root / "site"
    smoke = pathlib.Path(smoke_dir) if smoke_dir is not None else root / "artifacts" / "smoke"
    site.mkdir(parents=True, exist_ok=True)
    index_path = site / "index.html"
    docs_path = site / "docs.html"
    if not docs_path.exists() and index_path.exists():
        docs_path.write_text(index_path.read_text(encoding="utf-8"), encoding="utf-8")
    report = json.loads((smoke / "smoke-report.json").read_text(encoding="utf-8"))
    trace = json.loads((smoke / "episode-trace.json").read_text(encoding="utf-8"))
    telemetry = build_actual_dashboard_telemetry()
    html = render_smoke_dashboard(
        report,
        trace,
        telemetry=telemetry,
        docs_root=root,
    )
    (site / "dashboard.html").write_text(html, encoding="utf-8")
    index_path.write_text(html, encoding="utf-8")
    return index_path
