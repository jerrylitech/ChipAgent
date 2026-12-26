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
from datetime import datetime

from rtlcodingagent.data.instruction_spec import SPEC_REL_PATH, load_instruction_spec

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
    data_table,
    dataset_browser,
    docs_browser,
    esc,
    feedback_form,
    funnel_table,
    histogram_chart,
    instruction_spec_manager,
    kpi_grid,
    language_switcher,
    load_docs_sections,
    no_access_notice,
    personnel_management,
    render_table,
    row_detail_dialog,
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
    "test": ("TEST", "测试"),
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
    "test",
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


def _task_key_from_path(report_path: pathlib.Path) -> str:
    stamp = (
        datetime.fromtimestamp(report_path.stat().st_mtime)
        if report_path.exists()
        else datetime.now()
    )
    return stamp.strftime("%Y%m%d-%H%M-test")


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

STAGE_TEST_DESCRIPTIONS = {
    "data": (
        (
            "Runs the local RTL data pipeline smoke profile, including annotation, port "
            "alignment, dual simulation, and split outputs."
        ),
        "运行本地 RTL 数据管线 smoke profile，检查标注、端口对齐、双仿真与切分产物。",
    ),
    "model": (
        (
            "Runs the smoke profile with the model tier enabled to verify model client "
            "configuration and generation."
        ),
        "启用模型档位运行 smoke profile，检查模型客户端配置与生成。",
    ),
    "training": (
        "Runs the local training smoke configuration and verifies SFT / OPD / RL artifacts.",
        "运行本地训练 smoke 配置，检查 SFT / OPD / RL 产物。",
    ),
    "inference": (
        (
            "Runs the smoke profile to verify local inference endpoint configuration and "
            "serving artifacts."
        ),
        "运行 smoke profile，检查本地推理端点配置与服务产物。",
    ),
    "harness": (
        "Runs the episode runner and validates the tool-call harness and trajectory trace.",
        "运行 episode runner，检查工具调用 harness 与轨迹。",
    ),
    "eval": (
        (
            "Runs the smoke profile and checks evaluation baselines and frozen internal "
            "benchmark outputs."
        ),
        "运行 smoke profile，检查评测基线与冻结内部基准输出。",
    ),
    "safety": (
        (
            "Runs the live sandbox episode with the safety profile and records pre-release "
            "gate evidence."
        ),
        "使用 live sandbox 运行 smoke episode，记录发布前安全门禁证据。",
    ),
    "ops": (
        "Runs the smoke profile and verifies telemetry, feedback, and ops artifacts.",
        "运行 smoke profile，检查遥测、反馈与运维产物。",
    ),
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


def _json_text(value: object) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, indent=2)


def _rollout_text(messages: list[dict]) -> str:
    parts: list[str] = []
    for index, message in enumerate(messages, start=1):
        role = str(message.get("role", ""))
        content = str(message.get("content") or "")
        block = f"[{index}] {role}"
        if content:
            block += f"\n{content}"
        tool_calls = message.get("tool_calls") or []
        if tool_calls:
            block += "\n" + json.dumps(tool_calls, ensure_ascii=False, indent=2)
        if message.get("name"):
            block += f"\nname: {message['name']}"
        parts.append(block)
    return "\n\n".join(parts)


def _trajectory_rollouts() -> dict[str, str]:
    path = REPO_ROOT / "artifacts" / "sft" / "trajectories" / "train.jsonl"
    rollouts: dict[str, str] = {}
    if not path.exists():
        return rollouts
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        task_id = str(item.get("task_id", ""))
        messages = [m for m in item.get("messages") or [] if isinstance(m, dict)]
        if task_id and task_id not in rollouts and messages:
            rollouts[task_id] = _rollout_text(messages)
    return rollouts


def _sft_train_rows() -> str:
    path = REPO_ROOT / "artifacts" / "sft" / "train_set.jsonl"
    rows = []
    details = []
    titles = []
    if path.exists():
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            messages = [m for m in item.get("messages") or [] if isinstance(m, dict)]
            user = next(
                (str(m.get("content") or "") for m in messages if m.get("role") == "user"),
                "",
            )
            assistant_messages = [
                str(m.get("content") or "")
                for m in messages
                if m.get("role") == "assistant" and str(m.get("content") or "").strip()
            ]
            assistant = assistant_messages[-1] if assistant_messages else ""
            user_chars = sum(
                len(str(m.get("content") or "")) for m in messages if m.get("role") == "user"
            )
            assistant_chars = sum(
                len(str(m.get("content") or "")) for m in messages if m.get("role") == "assistant"
            )
            preview = assistant.replace("\n", " ")[:96]
            rows.append(
                [
                    str(index),
                    str(user_chars),
                    str(assistant_chars),
                    f"<code>{esc(preview)}</code>",
                ]
            )
            details.append(
                [
                    {"label_en": "Row", "label_zh": "行号", "value": str(index)},
                    {
                        "label_en": "User chars",
                        "label_zh": "user 字符数",
                        "value": str(user_chars),
                    },
                    {
                        "label_en": "Assistant chars",
                        "label_zh": "assistant 字符数",
                        "value": str(assistant_chars),
                    },
                    {
                        "label_en": "Messages",
                        "label_zh": "消息数",
                        "value": str(len(messages)),
                    },
                    {"label_en": "User message", "label_zh": "user 消息", "value": user},
                    {
                        "label_en": "Assistant message / code",
                        "label_zh": "assistant 消息 / 设计代码",
                        "value": assistant,
                    },
                    {
                        "label_en": "Full rollout",
                        "label_zh": "完整 rollout",
                        "value": _rollout_text(messages),
                    },
                ]
            )
            titles.append(f"#{index}")
    if not rows:
        return "<p>No rows in artifacts/sft/train_set.jsonl.</p>"
    return data_table(
        [
            ("#", "#"),
            ("user chars", "user 字符数"),
            ("assistant chars", "assistant 字符数"),
            ("assistant preview", "assistant 预览"),
        ],
        rows,
        details,
        titles,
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
    details = []
    titles = []
    rollouts = _trajectory_rollouts()
    for index, item in enumerate(parquet_rows, start=1):
        extra = item.get("extra_info") or {}
        if isinstance(extra, str):
            try:
                extra = json.loads(extra)
            except json.JSONDecodeError:
                extra = {}
        prompt = item.get("prompt")
        prompt_text = _json_text(prompt) if prompt is not None else ""
        prompt_chars = len(prompt_text)
        reward = item.get("reward_model") or {}
        if isinstance(reward, str):
            try:
                reward = json.loads(reward)
            except json.JSONDecodeError:
                reward = {}
        ground_truth = reward.get("ground_truth", "") if isinstance(reward, dict) else ""
        ground_truth_text = _json_text(ground_truth)
        instance_id = str(extra.get("instance_id", ""))
        raw_instance = extra.get("instance_json") if isinstance(extra, dict) else None
        if raw_instance:
            try:
                instance_obj = (
                    json.loads(raw_instance) if isinstance(raw_instance, str) else raw_instance
                )
                instance_text = json.dumps(instance_obj, ensure_ascii=False, indent=2)
            except json.JSONDecodeError:
                instance_text = str(raw_instance)
        else:
            instance_text = ""
        rollout_text = rollouts.get(instance_id) or (
            "No rollout artifact found for this instance in artifacts/sft/trajectories/train.jsonl."
        )
        rows.append(
            [
                str(index),
                f"<code>{esc(instance_id)}</code>",
                esc(item.get("data_source", "")),
                esc(item.get("ability", "")),
                str(prompt_chars),
                str(len(ground_truth_text)),
            ]
        )
        details.append(
            [
                {"label_en": "Row", "label_zh": "行号", "value": str(index)},
                {"label_en": "instance_id", "label_zh": "instance_id", "value": instance_id},
                {
                    "label_en": "data_source",
                    "label_zh": "data_source",
                    "value": str(item.get("data_source", "")),
                },
                {
                    "label_en": "ability",
                    "label_zh": "ability",
                    "value": str(item.get("ability", "")),
                },
                {
                    "label_en": "prompt chars",
                    "label_zh": "prompt 字符数",
                    "value": str(prompt_chars),
                },
                {"label_en": "Prompt", "label_zh": "Prompt", "value": prompt_text},
                {
                    "label_en": "ground_truth chars",
                    "label_zh": "ground_truth 字符数",
                    "value": str(len(ground_truth_text)),
                },
                {
                    "label_en": "ground_truth",
                    "label_zh": "ground_truth",
                    "value": ground_truth_text,
                },
                {
                    "label_en": "reward_model",
                    "label_zh": "reward_model",
                    "value": _json_text(reward),
                },
                {
                    "label_en": "Original task",
                    "label_zh": "原始任务",
                    "value": instance_text or _json_text(extra),
                },
                {
                    "label_en": "Rollout",
                    "label_zh": "Rollout",
                    "value": rollout_text,
                },
                {
                    "label_en": "extra_info",
                    "label_zh": "extra_info",
                    "value": _json_text(extra),
                },
            ]
        )
        titles.append(f"#{index}")
    if not rows:
        return "<p>No rows in artifacts/rl/train.parquet.</p>"
    return data_table(
        [
            ("#", "#"),
            ("instance_id", "instance_id"),
            ("data_source", "data_source"),
            ("ability", "ability"),
            ("prompt chars", "prompt 字符数"),
            ("ground_truth chars", "ground_truth 字符数"),
        ],
        rows,
        details,
        titles,
    )


def _actual_training_body(actual: dict) -> str:
    local_parts = [kpi_grid(actual["kpis"]), _kv_rows(actual.get("rows", []))]
    if actual.get("steps"):
        local_parts.append(subsection("Steps", "步指标", render_table(actual["steps"])))
    opd_body = subsection("Local", "本地", "\n".join(local_parts)) + subsection(
        "Cloud", "云端", render_table(actual["opd_cloud"])
    )
    sections = [
        section("SFT", "SFT", render_table(actual["sft"])),
        section("OPD", "OPD", opd_body),
        section("RL", "RL", render_table(actual["rl"])),
    ]
    return "\n".join(sections)


def _docs_body(root: pathlib.Path = REPO_ROOT) -> str:
    sections = load_docs_sections(root, DOC_GROUPS, REPO_URL)
    return section(
        "Project documentation",
        "项目文档",
        docs_browser(DOC_GROUPS, sections, REPO_URL),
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
            + subsection(
                "Stage counts", "阶段计数", funnel_table(data["stages"], "output", "dropped")
            )
            + subsection("Split counts", "切分计数", render_table(data["splits"])),
        ),
        section("Dataset distributions", "数据分布", profile),
        section(
            "Instruction spec",
            "指令规范",
            instruction_spec_manager(load_instruction_spec(), SPEC_REL_PATH),
        ),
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
    ]
    artifacts = (tel.get("training") or {}).get("artifacts")
    if artifacts:
        parts.append(section("Training data views", "训练数据视图", render_table(artifacts)))
    parts.extend(
        [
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
    )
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


def _smoke_run_button(key: str, command: str) -> str:
    return button(
        "Test",
        "测试",
        f'data-copy="{esc(command)}" data-test-run="{esc(key)}"',
    )


def _test_body() -> str:
    rows = []
    for key in TASK_STAGE_KEYS:
        _, _, command = STAGE_TEST_COMMANDS[key]
        desc_en, desc_zh = STAGE_TEST_DESCRIPTIONS[key]
        label_en, label_zh = STAGE_NAMES[key]
        rows.append(
            [
                bi("span", label_en, label_zh),
                bi("span", desc_en, desc_zh),
                _smoke_run_button(key, command),
                button("View", "查看", f'data-stage-jump="{esc(key)}"'),
            ]
        )
    return section(
        "Unit tests",
        "单元测试",
        data_table(
            [
                ("Stage", "阶段"),
                ("Description", "说明"),
                ("Test", "测试"),
                ("Result", "结果"),
            ],
            rows,
        ),
    )


def render_smoke_dashboard(
    report: dict,
    trace: dict,
    telemetry: dict | None = None,
    docs_root: pathlib.Path | None = None,
    task_key: str | None = None,
) -> str:
    tel = telemetry if telemetry is not None else build_actual_dashboard_telemetry()
    active_task = task_key or datetime.now().strftime("%Y%m%d-%H%M-test")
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
        "test": _test_body(),
    }
    sections = []
    for key in STAGE_ORDER:
        body = bodies[key]
        if key in TASK_STAGE_KEYS:
            body = task_panel(active_task, body, active=True)
        sections.append(stage_panel(key, body, active=key == STAGE_ORDER[0]))
    header = dashboard_header(
        "💻 RTL Coding Agent",
        "💻 RTL Coding Agent",
        theme_switcher()
        + language_switcher()
        + task_switcher([(active_task, active_task, active_task)])
        + account_switcher(),
        github_url=REPO_URL,
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>💻 RTL Coding Agent</title>
<style>{STYLE}</style>
</head>
<body>
{header}
{signed_out_notice()}
{no_access_notice()}
{stage_tabs(STAGE_ORDER, STAGE_NAMES)}
{chr(10).join(sections)}
{row_detail_dialog()}
{account_dialog()}
{dashboard_config("rtl-dashboard-session")}
<script>{SCRIPT}</script>
</body>
</html>
"""


def write_smoke_dashboard(out_dir: pathlib.Path) -> pathlib.Path:
    """Write `dashboard.html` and `scale-telemetry.json`; return dashboard path."""
    report_path = out_dir / "smoke-report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    trace = json.loads((out_dir / "episode-trace.json").read_text(encoding="utf-8"))
    telemetry = build_actual_dashboard_telemetry()
    out_path = out_dir / "dashboard.html"
    out_path.write_text(
        render_smoke_dashboard(
            report,
            trace,
            telemetry=telemetry,
            docs_root=REPO_ROOT,
            task_key=_task_key_from_path(report_path),
        ),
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
    report_path = smoke / "smoke-report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    trace = json.loads((smoke / "episode-trace.json").read_text(encoding="utf-8"))
    telemetry = build_actual_dashboard_telemetry()
    html = render_smoke_dashboard(
        report,
        trace,
        telemetry=telemetry,
        docs_root=root,
        task_key=_task_key_from_path(report_path),
    )
    (site / "dashboard.html").write_text(html, encoding="utf-8")
    index_path.write_text(html, encoding="utf-8")
    return index_path
