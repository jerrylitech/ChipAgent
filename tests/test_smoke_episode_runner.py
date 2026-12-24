"""CPU tests for the deterministic smoke episode (golden patch, recorded tools)."""

from __future__ import annotations

import json
import pathlib
import re
import threading
import urllib.request

import pytest

from rtlcodingagent.harness.agent_loop import extract_rtl
from rtlcodingagent.harness.dashboard_telemetry import build_dashboard_telemetry
from rtlcodingagent.harness.smoke_dashboard import dashboard_link
from rtlcodingagent.harness.smoke_episode_runner import (
    RecordedSandbox,
    load_profile,
    load_smoke_task,
    run_smoke,
)
from rtlcodingagent.harness.user_feedback_collector import (
    FeedbackValidationError,
    append_feedback,
    export_augmentation_candidates,
    feedback_summary,
    make_feedback_server,
    update_feedback_status,
)

PROFILE_PATH = pathlib.Path("data/smoke/smoke_profile.yaml")


def _profile(out_dir: pathlib.Path) -> dict:
    profile = load_profile(PROFILE_PATH)
    profile["out_dir"] = str(out_dir)
    return profile


def test_load_smoke_task_resolves_ground_truth_file():
    profile = load_profile(PROFILE_PATH)
    task = load_smoke_task(profile["task"])
    assert task["extra_info"]["id"] == "smoke-counter8"
    assert task["extra_info"]["top"] == "counter8"
    assert "ground_truth_file" not in task["reward_model"]
    assert "@cocotb.test()" in task["reward_model"]["ground_truth"]


def test_extract_rtl_unwraps_fenced_verilog():
    text = "Here is the module:\n```verilog\nmodule counter8; endmodule\n```\n"
    assert extract_rtl(text) == "module counter8; endmodule\n"
    assert extract_rtl("module counter8; endmodule") == "module counter8; endmodule\n"


def test_golden_smoke_episode_passes_acceptance(tmp_path):
    profile = _profile(tmp_path)
    report = run_smoke(profile, with_model=False, live_sandbox=False, out_dir=tmp_path)
    assert report["ok"] is True
    assert report["tier"] == "golden"
    assert report["gate"] == "ppa"
    assert report["reward"] == 1.0
    assert all(report["acceptance"].values())

    trace = json.loads((tmp_path / "episode-trace.json").read_text(encoding="utf-8"))
    assert trace["task_id"] == "smoke-counter8"
    assert "module counter8" in trace["final_rtl"]

    tools = [call["tool"] for call in report["tool_calls"]]
    assert tools == ["compile", "sim", "sim", "ppa"]
    assert all(call["top"] == "counter8" for call in report["tool_calls"])


def test_dashboard_renders_report_and_file_link(tmp_path):
    profile = _profile(tmp_path)
    report = run_smoke(profile, with_model=False, live_sandbox=False, out_dir=tmp_path)

    page = (tmp_path / "dashboard.html").read_text(encoding="utf-8")
    assert report["task_id"] in page
    assert report["tier"] in page
    assert "RTL Coding Agent Dashboard" in page
    assert "smoke dashboard" not in page
    assert 'data-zh="数据"' in page
    assert 'data-zh="运维"' in page
    assert page.count('data-stage-tab="') == 12
    assert page.count('data-stage-panel="') == 12
    assert 'data-stage-tab="data"' in page and 'data-stage-tab="ops"' in page
    assert 'data-stage-tab="annotation"' in page and 'data-stage-panel="annotation"' in page
    assert 'data-stage-tab="feedback"' in page and 'data-stage-panel="feedback"' in page
    assert 'data-stage-tab="people"' in page and 'data-stage-panel="people"' in page
    assert 'data-stage-tab="smoke"' in page and 'data-stage-panel="smoke"' in page
    assert "stage-index" not in page
    assert "01 / " not in page
    assert "tab-number" not in page
    assert ">01<" not in page and ">08<" not in page
    assert 'class="snapshot-bar"' not in page
    assert "Reference scale snapshot" not in page
    assert "参考规模快照" not in page
    assert "TensorBoard tags" not in page
    assert "（TensorBoard 标签）" not in page
    assert "TensorBoard" in page
    assert "(live measurement)" not in page and "（实测）" not in page
    for label in (
        "run data smoke",
        "run model smoke",
        "run training smoke",
        "run inference smoke",
        "run harness smoke",
        "run eval smoke",
        "run safety smoke",
        "run ops smoke",
    ):
        assert label in page
    assert "sft/train_loss" in page and "sft/tokens_per_second" in page
    assert "sft/mfu" in page and "rl/reward_mean" in page
    assert "TTFT" in page and "P95" in page and "SLO" in page
    assert "sandbox_p95_s" in page
    assert 'class="kpi-grid"' in page
    assert 'class="scalar-grid"' in page
    assert 'class="scalar"' in page
    assert 'viewBox="0 0' in page
    assert "scale-telemetry.json" in page
    assert 'id="lang-toggle"' in page
    assert 'class="globe-icon"' in page
    assert 'role="menu"' in page and 'id="lang-menu"' in page
    assert 'data-lang-choice="en"' in page and 'data-lang-choice="zh"' in page
    assert page.index('id="lang-toggle"') < page.index('id="account-toggle"')
    assert 'id="account-toggle"' in page
    assert 'class="account-icon"' in page
    assert 'id="account-menu"' in page
    assert 'id="account-login"' in page and 'id="account-logout"' in page
    assert 'id="account-switch"' in page and 'id="account-switch-list"' in page
    assert 'data-account-action="switch"' in page
    assert 'data-account-action="login"' in page and 'data-account-action="logout"' in page
    assert 'data-switch-user="u-admin"' in page
    assert 'data-switch-user="u-annotator"' in page
    assert 'data-switch-user="u-experience"' in page
    assert 'data-switch-role="u-admin"' in page
    assert "Switch account" in page and "切换账号" in page
    assert 'id="login-dialog"' in page and 'id="login-form"' in page
    assert 'id="signed-out"' in page
    assert 'id="no-access"' in page
    assert 'id="account-reset"' in page
    assert 'data-account-action="reset"' in page
    assert "Reset demo roles and permissions" in page and "重置示例角色与权限" in page
    assert 'id="dashboard-config"' in page
    assert 'const languageKey = sessionKey + "-language";' in page
    assert "history.replaceState" in page
    assert "window.location.hash.slice(1)" in page
    assert 'id="identity-toggle"' not in page
    assert "data-identity-choice" not in page
    assert "overflow: visible;" in page
    assert 'data-user-role="u-admin"' in page
    assert 'data-user-role="u-annotator"' in page
    assert 'data-user-role="u-experience"' in page
    assert 'data-user-status="u-admin"' in page
    assert 'data-user-permission="u-admin"' in page
    assert "data-user-session" not in page
    assert "data-user-extra-permission" not in page
    assert "Chen Jie" in page and "Lin Yu" in page and "Wang Hao" in page
    assert 'data-zh="管理员"' in page and 'data-zh="标注员"' in page and 'data-zh="体验官"' in page
    assert "Experiencer" in page
    assert "Reviewer" in page and "Researcher" in page and "Operator" in page
    assert 'data-zh="审核员"' in page and 'data-zh="研究员"' in page and 'data-zh="运维员"' in page
    assert '<option value="reviewer"' in page
    assert '<option value="researcher"' in page
    assert '<option value="operator"' in page
    assert "Experience officer" not in page
    assert "experience_officer" not in page
    assert '"permissions":["data","annotation","eval"]' in page
    assert (
        '"permissions":["data","model","training","inference","harness","eval","safety","smoke"]'
        in page
    )
    assert '"permissions":["inference","harness","eval","safety","ops","feedback","smoke"]' in page
    assert '"permissions":["data","annotation"]' in page
    assert '"permissions":["feedback"]' in page
    assert 'data-user-permission="u-admin" value="data" checked>' in page
    assert 'data-user-permission="u-admin" value="data" checked disabled' not in page
    assert "permission-option default" not in page
    assert "Grant extra permissions" not in page and "增加额外权限" not in page
    assert "All tabs" not in page and "全部标签" not in page
    assert 'data-en="Permissions" data-zh="权限"' in page
    assert 'data-en="Status" data-zh="状态"' in page
    assert 'data-en="Scope" data-zh="范围"' in page
    assert "data-user-action" not in page
    assert "Checkpoint registry" in page and "检查点管理" in page
    assert "Model management" in page and "模型管理" in page
    assert "Model cards" not in page and "模型卡" not in page
    assert 'data-en="Memory" data-zh="记忆"' in page
    assert 'data-en="Static memory" data-zh="静态记忆"' in page
    assert 'data-en="Dynamic memory" data-zh="动态记忆"' in page
    assert "Static memory: knowledge base" not in page and "静态记忆：知识库" not in page
    assert "Knowledge base and checklists" not in page and "知识库与 checklist" not in page
    assert 'data-en="Orchestration" data-zh="编排"' in page
    assert "Episode harness and task buckets" not in page and "Episode 编排与任务桶" not in page
    assert 'data-en="Tools" data-zh="工具"' in page
    assert "Tool system" not in page and "工具体系" not in page
    assert "Tool-call system" not in page and "工具调用体系" not in page
    assert "Tool execution profile" not in page and "工具执行画像" not in page
    assert "Trace schema and span volume" not in page and "Trace 结构与 span 规模" not in page
    assert "Automated failure analysis" in page and "自动失败分析" in page
    assert "Failure detector quality" in page and "失败检测器质量" in page
    assert "ppv_at_pi0" in page and "outcome_cause_unavailable" in page
    assert "Cluster placement and Docker/Kubernetes allocation" in page
    assert "Personnel management" in page and "Role permissions" in page
    assert "no server database" in page
    assert "rtl-dashboard-session" in page
    assert "EN | 中文" not in page
    assert "data-copy=" in page
    assert "data-toggle=" in page
    assert 'role="tablist"' in page and 'role="tabpanel"' in page
    assert 'aria-controls="data"' in page and 'aria-labelledby="tab-data"' in page
    assert "ArrowRight" in page and "ArrowLeft" in page
    assert "data-table-filter" not in page
    assert "Filter rows in this stage" not in page
    assert "data-dataset-browser" in page
    assert "data-dataset-filter" in page
    assert "data-dataset-row" in page
    assert "data-dataset-dialog" in page
    assert "data-dataset-reset" in page
    assert "showModal" in page
    assert "data-annotation-platform" in page
    assert "data-annotation-select" in page
    assert "data-annotation-reset" in page
    assert page.count('class="annotation-member-row"') == 4
    assert page.count('class="annotation-task-row"') == 12
    assert 'data-dataset-filter="reviewer"' in page
    assert "Data annotation platform" in page
    data_panel = page.split('data-stage-panel="data"', 1)[1].split(
        'data-stage-panel="annotation"', 1
    )[0]
    annotation_panel = page.split('data-stage-panel="annotation"', 1)[1].split(
        'data-stage-panel="model"', 1
    )[0]
    assert "data-annotation-platform" not in data_panel
    assert "data-annotation-platform" in annotation_panel
    assert "Memory system" not in page
    assert "Tool-call system" not in page
    assert 'data-en="MCP" data-zh="MCP"' in page
    assert 'data-en="Skill" data-zh="Skill"' in page
    assert "phamcuong21478/rtl-skills" in page
    assert "varch" in page and "vsynth" in page
    assert "Dataset profile and distributions" in page
    assert "Dataset sample browser" in page
    assert "Token length profile" in page
    assert "Task type distribution" in page
    assert "Difficulty profile" in page
    assert "Subset kind profile" in page
    assert page.count('class="dataset-row"') == 24
    assert page.count('class="dataset-dialog"') == 24
    assert 'id="feedback-form"' in page
    assert "http://127.0.0.1:8787/feedback" in page
    assert "localStorage" in page and "rtl-feedback-queue" in page
    assert "data-feedback-download" in page
    assert "Feedback dashboard" in page
    assert "Feedback submission" in page
    ops_panel = page.split('data-stage-panel="ops"', 1)[1].split('data-stage-panel="feedback"', 1)[
        0
    ]
    feedback_panel = page.split('data-stage-panel="feedback"', 1)[1].split(
        'data-stage-panel="people"', 1
    )[0]
    people_panel = page.split('data-stage-panel="people"', 1)[1].split(
        'data-stage-panel="smoke"', 1
    )[0]
    assert 'id="feedback-form"' not in ops_panel
    assert "Feedback dashboard" in ops_panel
    assert 'id="feedback-form"' in feedback_panel
    assert 'data-user-role="u-admin"' in people_panel
    assert 'id="feedback-form"' not in people_panel
    assert "Repository credentials are never requested." in feedback_panel
    assert "Audio and repository credentials" not in page
    assert "表单不收集音频" not in page
    assert "·" not in page
    assert "wiring check, not a quality gate" not in page
    assert "reward ladder reached the PPA gate" in page
    assert "module counter8" in page  # final RTL rendered
    assert "compile" in page  # tool calls rendered
    assert "data-dataset-search" in page
    assert "data-dataset-prev" in page and "data-dataset-next" in page
    assert "data-dataset-copy" in page
    assert 'class="chart-point"' in page
    assert "data-feedback-queue-panel" in page
    assert "data-feedback-export-queue" in page
    assert "ensureSectionJump" in page
    assert "back-to-top" in page
    assert 'data-copy-target="final-rtl"' in page

    telemetry = json.loads((tmp_path / "scale-telemetry.json").read_text(encoding="utf-8"))
    assert telemetry["meta"]["kind"] == "reference_scale_snapshot"
    assert telemetry["meta"]["sample_count"] == 60_000
    assert telemetry["meta"]["sample_unit"] == "episodes"
    assert set(telemetry) >= {
        "meta",
        "data",
        "model",
        "training",
        "inference",
        "harness",
        "eval",
        "safety",
        "ops",
    }
    assert len(telemetry["training"]["scalar_groups"]) == 2
    assert len(telemetry["inference"]["histograms"]) >= 3
    assert telemetry["ops"]["alerts"]
    browser = telemetry["data"]["dataset_browser"]
    assert browser["key"] == "rtl"
    assert len(browser["samples"]) == 24
    assert {item["key"] for item in browser["filters"]} >= {
        "length",
        "difficulty",
        "type",
        "kind",
        "reviewer",
    }
    assert {item["key"] for item in browser["columns"]} >= {
        "sample_id",
        "task_type",
        "difficulty",
        "tokens",
        "reviewer",
    }
    assert all(
        {"length", "difficulty", "type", "kind", "reviewer"} <= set(sample["facets"])
        and sample["details"]
        for sample in browser["samples"]
    )
    assert all(
        any("Review status" in detail["label_en"] for detail in sample["details"])
        for sample in browser["samples"]
    )
    annotation = telemetry["data"]["annotation_platform"]
    assert len(annotation["roles"]) == 4
    assert len(annotation["annotators"]) == 4
    assert len(annotation["tasks"]) == 12
    assert {task["reviewer"] for task in annotation["tasks"]}
    harness = telemetry["harness"]
    assert {"memory", "tool_calls", "mcp", "skills"} <= set(harness)
    assert {"layer_rows", "note_en", "note_zh", "knowledge_base"} <= set(harness["memory"])
    kb = harness["memory"]["knowledge_base"]
    assert {"spec_rows", "checklist_rows", "note_en", "note_zh"} <= set(kb)
    assert {row["doc"] for row in kb["spec_rows"]["rows"]} == {
        "docs/ic-task-taxonomy.md",
        "docs/context-ontology.md",
        "docs/data-spec.md",
        "docs/safety-playbook.md",
    }
    assert {row["checklist"] for row in kb["checklist_rows"]["rows"]} >= {
        "interface-contract",
        "tool-contract",
        "dual-sim-signoff",
        "failure-report",
    }
    assert {"contract_rows", "note_en", "note_zh"} <= set(harness["tool_calls"])
    assert {"servers", "policy_rows", "note_en", "note_zh"} <= set(harness["mcp"])
    assert {"skill_rows", "note_en", "note_zh"} <= set(harness["skills"])
    assert any(row["skill"] == "varch" for row in harness["skills"]["skill_rows"]["rows"])
    model = telemetry["model"]
    assert {"model_management", "checkpoint_rows"} <= set(model)
    assert len(model["model_management"]["rows"]) == 4
    evaluation = telemetry["eval"]
    assert {"failure_kpis", "failure_rows", "detector_rows"} <= set(evaluation)
    assert len(evaluation["failure_rows"]["rows"]) == 7
    assert len(evaluation["detector_rows"]["rows"]) == 5
    assert len(telemetry["data"]["profile_charts"]) >= 4

    link = dashboard_link(tmp_path)
    assert link.startswith("file://")
    assert link.endswith("/dashboard.html")


def _iter_tables(value):
    if isinstance(value, dict):
        if "columns" in value and "rows" in value:
            yield value
        for child in value.values():
            yield from _iter_tables(child)
    elif isinstance(value, list):
        for child in value:
            yield from _iter_tables(child)


def _assert_standardized_schema(telemetry: dict) -> None:
    assert telemetry["meta"]["schema_version"] == "1"
    tables = list(_iter_tables(telemetry))
    assert tables
    for table in tables:
        keys = [column["key"] for column in table["columns"]]
        assert len(keys) == len(set(keys))
        assert table["rows"]
        for row in table["rows"]:
            for column in table["columns"]:
                key = column["key"]
                fields = (
                    (f"{key}_en", f"{key}_zh") if column.get("format") == "bilingual" else (key,)
                )
                assert all(field in row for field in fields), key


def _assert_tables_aligned(page: str) -> None:
    assert "<th><th" not in page
    tables = re.findall(r"<table\b[^>]*>(.*?)</table>", page, flags=re.DOTALL)
    assert tables
    for table in tables:
        rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, flags=re.DOTALL)
        counts = []
        for row in rows:
            cells = re.findall(r"<(?:th|td)\b([^>]*)>", row)
            count = 0
            for attrs in cells:
                match = re.search(r'colspan="(\d+)"', attrs)
                count += int(match.group(1)) if match else 1
            counts.append(count)
        if counts:
            assert len(set(counts)) == 1, counts


def test_dashboard_schema_is_stable_and_aligned_with_docs(tmp_path):
    telemetry_a = build_dashboard_telemetry()
    telemetry_b = build_dashboard_telemetry()
    _assert_standardized_schema(telemetry_a)
    shots = []
    for stage in telemetry_a.values():
        if isinstance(stage, dict):
            shots.append(
                {
                    key: [column["key"] for column in value["columns"]]
                    for key, value in stage.items()
                    if isinstance(value, dict) and "columns" in value and "rows" in value
                }
            )
    stable = []
    for stage in telemetry_b.values():
        if isinstance(stage, dict):
            stable.append(
                {
                    key: [column["key"] for column in value["columns"]]
                    for key, value in stage.items()
                    if isinstance(value, dict) and "columns" in value and "rows" in value
                }
            )
    assert shots == stable

    profile = _profile(tmp_path)
    run_smoke(profile, with_model=False, live_sandbox=False, out_dir=tmp_path)
    page = (tmp_path / "dashboard.html").read_text(encoding="utf-8")
    _assert_tables_aligned(page)

    for funnel_stage in (
        "ingest",
        "normalize",
        "deduplicate",
        "annotate",
        "align_ports",
        "verify_dual_sim_equivalence",
        "split",
    ):
        assert funnel_stage in page
    assert 'class="funnel-bar"' in page
    assert 'class="bar drop"' in page
    for evidence in (
        "Dual-sim tripwire",
        "PPA gated behind function",
        "Pre-registered ablation matrix",
        "Pinned model manifest",
        "Tool-call schema contract",
        "Sandbox HTTP contract",
        "Semantic mode recording",
        "Fresh benchmark clones",
        "Three-level quality bar",
        "Signoff proxy zero-slack",
        "PDK liberty provenance",
        "Proprietary rows in public artifacts",
        "Accepted attack regression episodes",
        "Mining loop",
        "Full loop trace",
        "trace-4821",
        "Release tag re-derivation",
        "sandbox-pool",
        "reward-integrity",
    ):
        assert evidence in page


def test_recorded_sandbox_replays_fixture_values():
    recorded = RecordedSandbox(
        results={
            "compile": {"ok": True},
            "sim": {"icarus": {"passed": True, "tests": 3}, "verilator": {"passed": True}},
            "ppa": {"area": 420.0, "wns_ns": 0.85, "power_mw": 1.2},
        }
    )
    assert recorded.compile({"dut.v": "x"}, top="counter8").ok is True
    assert recorded.sim({"dut.v": "x"}, top="counter8", simulator="verilator").passed is True
    assert recorded.ppa({"dut.v": "x"}, top="counter8").area == 420.0
    assert [call["tool"] for call in recorded.calls] == ["compile", "sim", "ppa"]


def _feedback_payload() -> dict:
    return {
        "feedback_id": "fb-test-1",
        "category": "bug",
        "severity": "medium",
        "stage": "inference",
        "task_id": "smoke-counter8",
        "gate": "ppa",
        "flow": "data -> model -> training -> inference",
        "trace_ref": "trace-4821",
        "summary": "PPA gate skipped after simulator disagreement",
        "details": "The reward ladder moved to synthesis despite dual-simulator disagreement.",
        "expected": "Quarantine the sample before synthesis.",
        "include_in_augmentation": True,
    }


def test_feedback_collector_validates_verifies_and_exports(tmp_path):
    store = tmp_path / "user-feedback.jsonl"
    record, created = append_feedback(store, _feedback_payload())
    assert created is True
    assert record["project"] == "rtl-coding-agent"
    assert record["status"] == "submitted"
    assert record["augmentation_candidate"] is False

    duplicate, created_again = append_feedback(store, _feedback_payload())
    assert created_again is False
    assert duplicate["feedback_id"] == "fb-test-1"

    updated = update_feedback_status(store, "fb-test-1", "verified", "reproduced on smoke run")
    assert updated["status"] == "verified"
    assert updated["augmentation_candidate"] is True

    export_path = tmp_path / "augmentation.jsonl"
    exported = export_augmentation_candidates(store, export_path)
    assert [row["feedback_id"] for row in exported] == ["fb-test-1"]
    assert export_path.read_text(encoding="utf-8").count("fb-test-1") == 1
    summary = feedback_summary([updated])
    assert summary["total"] == 1
    assert summary["by_status"]["verified"] == 1
    assert summary["augmentation_candidates"] == 1

    with pytest.raises(FeedbackValidationError):
        append_feedback(store, {**_feedback_payload(), "severity": "urgent"})


def test_feedback_collector_http_contract(tmp_path):
    store = tmp_path / "http-feedback.jsonl"
    server = make_feedback_server(store, "127.0.0.1", 0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/feedback",
            data=json.dumps(_feedback_payload()).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            body = json.loads(response.read().decode("utf-8"))
            assert response.status == 201
            assert body["created"] is True
            assert body["feedback_id"] == "fb-test-1"
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5) as response:
            assert json.loads(response.read().decode("utf-8"))["status"] == "ok"
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/feedback/summary", timeout=5
        ) as response:
            summary = json.loads(response.read().decode("utf-8"))
            assert summary["total"] == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_feedback_table_and_dashboard_alignment(tmp_path):
    telemetry = build_dashboard_telemetry()
    feedback = telemetry["ops"]["feedback_rows"]
    assert [column["key"] for column in feedback["columns"]] == [
        "label",
        "value",
        "window",
        "status",
    ]
    assert len(feedback["rows"]) == 6
    verified = feedback["rows"][1]
    accepted = feedback["rows"][2]
    assert verified["value"].startswith("846")
    assert accepted["value"].startswith("512")

    profile = _profile(tmp_path)
    run_smoke(profile, with_model=False, live_sandbox=False, out_dir=tmp_path)
    page = (tmp_path / "dashboard.html").read_text(encoding="utf-8")
    _assert_tables_aligned(page)
    assert "Feedback dashboard" in page
    assert "Feedback submission" in page
    assert "7847" not in page  # no stray port typo
    assert "127.0.0.1:8787/feedback" in page


def test_project_site_uses_current_stage_numbering_and_plain_terms():
    site = pathlib.Path("site/index.html").read_text(encoding="utf-8")
    for label in (
        "1 / DATA",
        "2 / MODEL",
        "3 / TRAINING",
        "4 / INFERENCE",
        "5 / HARNESS",
        "6 / EVAL",
        "7 / SAFETY",
        "8 / OPERATIONS",
    ):
        assert label in site
    assert "01 / " not in site
    assert "production-grade factory" not in site.lower()
    assert "provably works" not in site.lower()
    assert "actually works" not in site.lower()
    assert 'href="dashboard.html"' in site
    dashboard = pathlib.Path("site/dashboard.html").read_text(encoding="utf-8")
    assert "<title>RTL Coding Agent Dashboard</title>" in dashboard
    assert 'name="viewport"' in dashboard
    assert dashboard.count("data-stage-tab=") == 12
    assert 'data-stage-tab="annotation"' in dashboard
    assert 'data-stage-tab="feedback"' in dashboard
    assert 'data-stage-tab="people"' in dashboard
    assert 'data-stage-tab="smoke"' in dashboard
    assert 'id="account-toggle"' in dashboard
    assert 'id="login-dialog"' in dashboard
    assert "data-dataset-browser" in dashboard
    assert 'id="feedback-form"' in dashboard
