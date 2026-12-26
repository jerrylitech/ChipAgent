"""HTML, CSS and SVG components shared by the self-contained smoke dashboard."""

from __future__ import annotations

import html
import json
import pathlib
import posixpath
import re

SAMPLE_ROLES: dict[str, dict[str, str | list[str] | None]] = {
    "admin": {
        "label_en": "Admin",
        "label_zh": "管理员",
        "permissions": None,
        "description_en": "Full dashboard access, including personnel and role management.",
        "description_zh": "全部看板访问权限，包含人员与角色管理。",
    },
    "researcher": {
        "label_en": "Researcher",
        "label_zh": "研究员",
        "permissions": [
            "data",
            "model",
            "training",
            "inference",
            "harness",
            "eval",
            "safety",
            "test",
            "docs",
        ],
        "description_en": "Model assets, training, inference, Harness debugging and safety evaluation.",
        "description_zh": "管理模型资产、训练、推理、Harness 调试与安全评测。",
    },
    "operator": {
        "label_en": "Operator",
        "label_zh": "运维员",
        "permissions": [
            "inference",
            "harness",
            "eval",
            "safety",
            "ops",
            "feedback",
            "test",
            "docs",
        ],
        "description_en": "Operations monitoring, feedback handling and unit test runs.",
        "description_zh": "查看运行指标、处理反馈与执行单元测试。",
    },
    "reviewer": {
        "label_en": "Reviewer",
        "label_zh": "审核员",
        "permissions": ["data", "annotation", "eval", "docs"],
        "description_en": "Review annotation results and spot-check data.",
        "description_zh": "复核标注结果与抽检数据。",
    },
    "annotator": {
        "label_en": "Annotator",
        "label_zh": "标注员",
        "permissions": ["data", "annotation", "docs"],
        "description_en": "Dataset browsing and annotation platform.",
        "description_zh": "数据集浏览与标注平台。",
    },
    "experiencer": {
        "label_en": "Experiencer",
        "label_zh": "体验官",
        "permissions": ["feedback", "docs"],
        "description_en": "Feedback submission only.",
        "description_zh": "仅限反馈提交。",
    },
}

SAMPLE_USERS: list[dict[str, object]] = [
    {
        "id": "u-admin",
        "name_en": "Chen Jie",
        "name_zh": "陈杰",
        "account": "chen.jie@demo.local",
        "role": "admin",
        "status": "enabled",
        "permission_overrides": None,
    },
    {
        "id": "u-researcher",
        "name_en": "Zhou Tao",
        "name_zh": "周涛",
        "account": "zhou.tao@demo.local",
        "role": "researcher",
        "status": "enabled",
        "permission_overrides": None,
    },
    {
        "id": "u-operator",
        "name_en": "Wu Lei",
        "name_zh": "吴磊",
        "account": "wu.lei@demo.local",
        "role": "operator",
        "status": "enabled",
        "permission_overrides": None,
    },
    {
        "id": "u-annotator",
        "name_en": "Lin Yu",
        "name_zh": "林雨",
        "account": "lin.yu@demo.local",
        "role": "annotator",
        "status": "enabled",
        "permission_overrides": None,
    },
    {
        "id": "u-syn-annotator",
        "name_en": "Sun Wei",
        "name_zh": "孙伟",
        "account": "sun.wei@demo.local",
        "role": "annotator",
        "status": "enabled",
        "permission_overrides": None,
    },
    {
        "id": "u-reviewer",
        "name_en": "Zhao Min",
        "name_zh": "赵敏",
        "account": "zhao.min@demo.local",
        "role": "reviewer",
        "status": "enabled",
        "permission_overrides": None,
    },
    {
        "id": "u-experience",
        "name_en": "Wang Hao",
        "name_zh": "王浩",
        "account": "wang.hao@demo.local",
        "role": "experiencer",
        "status": "enabled",
        "permission_overrides": None,
    },
]

STYLE = """:root {
  color-scheme: light;
  --bg: #f4f6f8;
  --surface: #ffffff;
  --surface-subtle: #f8fafc;
  --surface-inset: #f1f4f8;
  --border: #dfe4ea;
  --border-strong: #c8d0da;
  --text: #101828;
  --text-soft: #344054;
  --muted: #667085;
  --accent: #1f5fbf;
  --accent-hover: #184c9c;
  --accent-soft: #eaf2ff;
  --accent-border: #bfd4f2;
  --accent-contrast: #ffffff;
  --ok: #067647;
  --ok-soft: #ecfdf3;
  --ok-border: #abefc6;
  --ok-contrast: #ffffff;
  --warn: #b54708;
  --warn-soft: #fffaeb;
  --warn-border: #fedf89;
  --bad: #b42318;
  --bad-soft: #fef3f2;
  --bad-border: #fecdca;
  --code-bg: #f1f5f9;
  --code-text: #1e3a5f;
  --pre-bg: #0f172a;
  --pre-text: #dbe7f5;
  --nav-bg: rgba(255, 255, 255, 0.94);
  --backdrop: rgba(9, 24, 44, 0.42);
  --shadow-sm: 0 1px 2px rgba(16, 24, 40, 0.04);
  --shadow-md: 0 12px 32px -22px rgba(16, 24, 40, 0.35);
  --radius-sm: 7px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --font-sans: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI",
    "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

html[data-theme="dark"] {
  color-scheme: dark;
  --bg: #0b1120;
  --surface: #111827;
  --surface-subtle: #0f172a;
  --surface-inset: #182234;
  --border: #263244;
  --border-strong: #344258;
  --text: #e6edf5;
  --text-soft: #cbd5e1;
  --muted: #94a3b8;
  --accent: #6ea8ff;
  --accent-hover: #8bbcff;
  --accent-soft: #172a47;
  --accent-border: #2f4e7a;
  --accent-contrast: #0b1120;
  --ok: #6ee7b7;
  --ok-soft: #0f2e22;
  --ok-border: #1f5c3e;
  --ok-contrast: #0b1120;
  --warn: #f5c56b;
  --warn-soft: #32250c;
  --warn-border: #5d4518;
  --bad: #fda29b;
  --bad-soft: #321a1a;
  --bad-border: #6b2d2d;
  --code-bg: #1b2740;
  --code-text: #a5c8ff;
  --pre-bg: #0a1220;
  --pre-text: #dbe7f5;
  --nav-bg: rgba(17, 24, 39, 0.94);
  --backdrop: rgba(0, 0, 0, 0.58);
  --shadow-sm: none;
  --shadow-md: 0 16px 36px -24px rgba(0, 0, 0, 0.75);
}

* { box-sizing: border-box; }

html {
  min-height: 100%;
  background: var(--bg);
}

body {
  margin: 0 auto;
  max-width: 1280px;
  padding: 28px 24px 64px;
  color: var(--text);
  background: transparent;
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}

[hidden] { display: none !important; }

input[type="radio"], input[type="checkbox"] { accent-color: var(--accent); }

header.top {
  position: relative;
  z-index: 50;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 20px;
  padding: 22px 24px;
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  overflow: visible;
}

.header-copy {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  min-width: 0;
}

h1 {
  margin: 0;
  color: var(--text);
  font-size: clamp(23px, 2.4vw, 30px);
  font-weight: 750;
  line-height: 1.15;
  letter-spacing: -0.03em;
}

.header-github {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 32px;
  padding: 0 10px;
  color: var(--text-soft);
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface);
  font-size: 12px;
  font-weight: 650;
  line-height: 1;
  text-decoration: none;
  white-space: nowrap;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.header-github:hover,
.header-github:focus-visible {
  border-color: var(--accent-border);
  background: var(--accent-soft);
  color: var(--accent);
}

.github-icon {
  display: block;
  flex: 0 0 auto;
  width: 16px;
  height: 16px;
  fill: currentColor;
}

.header-controls {
  position: relative;
  z-index: 1;
  display: flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 8px;
}

.lang-switcher, .task-switcher, .account-switcher, .theme-switcher { position: relative; flex: 0 0 auto; }

#theme-toggle, #lang-toggle, #task-toggle, #account-toggle {
  width: 36px;
  height: 36px;
  padding: 0;
  color: var(--text-soft);
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface);
  box-shadow: none;
}

#theme-toggle:hover, #lang-toggle:hover, #task-toggle:hover, #account-toggle:hover {
  border-color: var(--accent-border);
  background: var(--accent-soft);
  color: var(--accent);
  transform: none;
  box-shadow: none;
}

.theme-icon, .globe-icon, .task-icon, .account-icon { display: block; flex: 0 0 auto; }

.lang-menu, .task-menu, .account-menu {
  position: absolute;
  top: calc(100% + 6px);
  right: 0;
  z-index: 60;
  display: flex;
  min-width: 132px;
  padding: 5px;
  flex-direction: column;
  gap: 2px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface);
  box-shadow: var(--shadow-md);
}

.task-menu { min-width: 190px; }
.task-menu-footer {
  margin-top: 4px;
  padding-top: 5px;
  border-top: 1px solid var(--border);
}
.task-add-toggle {
  width: 100%;
  padding: 7px 9px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--accent);
  font: inherit;
  font-size: 12px;
  font-weight: 650;
  text-align: left;
  cursor: pointer;
}
.task-add-toggle:hover { background: var(--accent-soft); }
.task-add-form { display: flex; gap: 4px; padding: 4px 2px 2px; }
.task-add-input {
  min-width: 0;
  flex: 1;
  padding: 5px 7px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface-subtle);
  color: var(--text);
  font: inherit;
  font-size: 11.5px;
}
.task-add-input:focus { outline: none; border-color: var(--accent-border); }
.task-add-submit {
  padding: 5px 8px;
  border: 1px solid var(--accent-border);
  border-radius: 6px;
  background: var(--accent-soft);
  color: var(--accent);
  font: inherit;
  font-size: 11.5px;
  font-weight: 650;
  cursor: pointer;
}
.account-menu { min-width: 256px; }

.account-summary {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-bottom: 4px;
  padding: 7px 9px 9px;
  border-bottom: 1px solid var(--border);
}

.account-summary-name { color: var(--text); font-size: 12.5px; font-weight: 700; }
.account-summary-role { color: var(--muted); font-size: 11.5px; }

.account-switch-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-bottom: 4px;
  padding: 4px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface-subtle);
}

.account-switch-option {
  display: flex;
  width: 100%;
  padding: 6px 8px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--text-soft);
  font: inherit;
  text-align: left;
  cursor: pointer;
  flex-direction: column;
  gap: 2px;
}

.account-switch-option:hover { background: var(--surface-inset); color: var(--text); }
.account-switch-option.active { background: var(--accent-soft); color: var(--accent); }

.account-switch-line { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.account-switch-name { font-size: 12px; font-weight: 700; }

.account-switch-tag {
  display: none;
  padding: 1px 6px;
  border: 1px solid var(--accent-border);
  border-radius: 999px;
  background: var(--surface);
  color: var(--accent);
  font-size: 10px;
  font-weight: 650;
  white-space: nowrap;
}

.account-switch-option.active .account-switch-tag { display: inline-flex; }
.account-switch-meta { color: var(--muted); font-size: 11px; }
.account-switch-meta code { font-size: 10.5px; }

.lang-option, .task-option, .account-option {
  padding: 7px 9px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--text-soft);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
}

.lang-option:hover, .task-option:hover, .account-option:hover { background: var(--surface-inset); color: var(--text); }
.lang-option.active, .task-option.active, .account-option.active { background: var(--accent-soft); color: var(--accent); }
.account-option[data-account-action="logout"] { color: var(--bad); }
.account-option[data-account-action="logout"]:hover { background: var(--bad-soft); color: var(--bad); }

.pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border: 1px solid var(--accent-border);
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 11px;
  font-weight: 650;
  white-space: nowrap;
}

.pill.pass { border-color: var(--ok-border); background: var(--ok-soft); color: var(--ok); }

.stage-tabs {
  position: sticky;
  top: 10px;
  z-index: 20;
  display: flex;
  gap: 4px;
  margin: 14px 0 18px;
  padding: 6px;
  overflow-x: auto;
  overscroll-behavior-x: contain;
  scroll-padding: 8px;
  scrollbar-width: thin;
  scrollbar-color: var(--border-strong) transparent;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--nav-bg);
  box-shadow: var(--shadow-sm);
  -webkit-backdrop-filter: blur(12px);
  backdrop-filter: blur(12px);
}

.stage-tabs::-webkit-scrollbar { height: 5px; }
.stage-tabs::-webkit-scrollbar-thumb { border-radius: 99px; background: var(--border-strong); }
.stage-tabs::-webkit-scrollbar-track { background: transparent; }

.stage-tab {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 34px;
  padding: 7px 12px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--muted);
  font: inherit;
  font-size: 11.5px;
  font-weight: 650;
  letter-spacing: 0.045em;
  white-space: nowrap;
  cursor: pointer;
  transition: background 140ms ease, color 140ms ease, border-color 140ms ease;
}

.stage-tab:hover { border-color: var(--border); background: var(--surface-inset); color: var(--text); }
.stage-tab.active {
  border-color: var(--accent);
  background: var(--accent);
  color: var(--accent-contrast);
}

.stage-tab-sep {
  flex: 0 0 auto;
  align-self: center;
  width: 1px;
  height: 20px;
  margin: 0 4px;
  background: var(--border-strong);
}

.stage-panel { margin-top: 0; animation: panel-in 160ms ease both; }
.stage-panel.has-section-jump {
  display: grid;
  grid-template-columns: 232px minmax(0, 1fr);
  gap: 14px;
  align-items: start;
}
.stage-content { min-width: 0; }

@keyframes panel-in {
  from { opacity: 0; transform: translateY(3px); }
  to { opacity: 1; transform: none; }
}

.section-jump {
  position: sticky;
  top: 64px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-height: calc(100vh - 92px);
  margin: 14px 0;
  padding: 9px;
  overflow: auto;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.section-jump-btn {
  display: block;
  width: 100%;
  padding: 7px 9px;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-soft);
  font: inherit;
  font-size: 12px;
  font-weight: 550;
  text-align: left;
  cursor: pointer;
  transition: background 140ms ease, border-color 140ms ease, color 140ms ease;
}

.section-jump-btn:hover { background: var(--surface-inset); color: var(--text); }
.section-jump-btn.active {
  border-color: var(--accent-border);
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 650;
}

.back-to-top {
  position: fixed;
  right: 22px;
  bottom: 22px;
  z-index: 40;
  display: grid;
  width: 36px;
  height: 36px;
  padding: 0;
  place-items: center;
  border: 1px solid var(--border-strong);
  border-radius: 50%;
  background: var(--surface);
  color: var(--text-soft);
  font: inherit;
  font-size: 18px;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  box-shadow: var(--shadow-md);
  transition: border-color 140ms ease, color 140ms ease;
}

.back-to-top:hover { border-color: var(--accent-border); color: var(--accent); }

.section {
  margin: 14px 0;
  padding: 20px 22px;
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.section h2 {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0 0 8px;
  color: var(--text);
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.015em;
  scroll-margin-top: 92px;
}

.section h2::before {
  flex: 0 0 auto;
  width: 3px;
  height: 15px;
  border-radius: 2px;
  background: var(--accent);
  content: "";
}

.section-note {
  margin: 0 0 12px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.55;
}

.subsection { margin-top: 16px; }
.subsection:first-child { margin-top: 0; }

.subsection h3 {
  margin: 0 0 8px;
  color: var(--text);
  font-size: 13.5px;
  font-weight: 700;
}

.file-source { margin: -2px 0 8px; color: var(--muted); font-size: 11.5px; }
.file-source code { font-size: 11px; }

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 10px;
  margin: 12px 0 16px;
}

.kpi {
  min-width: 0;
  padding: 13px 14px 12px;
  border: 1px solid var(--border);
  border-left: 3px solid var(--accent-border);
  border-radius: var(--radius-md);
  background: var(--surface-subtle);
  box-shadow: none;
  transition: border-color 140ms ease;
}

.kpi:hover { border-color: var(--border-strong); }

.kpi-label {
  color: var(--muted);
  font-size: 11px;
  font-weight: 650;
  line-height: 1.4;
  letter-spacing: 0.02em;
}

.kpi-value {
  margin-top: 5px;
  color: var(--text);
  font-size: 22px;
  font-weight: 720;
  line-height: 1.15;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.kpi-unit {
  margin-left: 4px;
  color: var(--muted);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0;
}

.kpi-sub { margin-top: 4px; color: var(--muted); font-size: 11px; line-height: 1.45; }
.kpi.ok { border-left-color: var(--ok); }
.kpi.warn { border-left-color: var(--warn); }
.kpi.bad { border-left-color: var(--bad); }
.kpi.info { border-left-color: var(--accent); }

.table-wrap {
  margin: 10px 0 14px;
  max-height: 540px;
  overflow: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface);
}

table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 12.5px; }

th, td {
  padding: 9px 12px;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: middle;
  line-height: 1.45;
}

th {
  position: sticky;
  top: 0;
  z-index: 2;
  border-bottom: 1px solid var(--border-strong);
  background: var(--surface-inset);
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  white-space: nowrap;
}

th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
tr:nth-child(even) td { background: var(--surface-subtle); }
tr:last-child td, tr:last-child th { border-bottom: 0; }
tr:hover td { background: var(--accent-soft); }

.pass { color: var(--ok); font-weight: 650; }
.fail { color: var(--bad); font-weight: 650; }
.warn { color: var(--warn); font-weight: 650; }

span.pass, span.fail, span.warn {
  display: inline-flex;
  align-items: center;
  padding: 1px 8px;
  border-radius: 999px;
  font-size: 11px;
  line-height: 1.65;
  white-space: nowrap;
}

span.pass { background: var(--ok-soft); box-shadow: inset 0 0 0 1px var(--ok-border); }
span.fail { background: var(--bad-soft); box-shadow: inset 0 0 0 1px var(--bad-border); }
span.warn { background: var(--warn-soft); box-shadow: inset 0 0 0 1px var(--warn-border); }

.muted { color: var(--muted); font-size: 12px; }
.mono { font-family: var(--font-mono); font-size: 11.5px; }

code {
  padding: 1.5px 5px;
  border-radius: 4px;
  background: var(--code-bg);
  color: var(--code-text);
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.bar {
  display: inline-block;
  height: 7px;
  margin-right: 6px;
  vertical-align: middle;
  border-radius: 999px;
  background: var(--accent);
}

.bar.drop { background: var(--bad); }
.funnel-bar { display: inline-flex; align-items: center; white-space: nowrap; }
.bar.track { width: 120px; background: var(--surface-inset); }
.bar-fill {
  display: inline-block;
  height: 7px;
  vertical-align: middle;
  border-radius: 999px;
  background: var(--accent);
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 10px;
  margin: 10px 0 14px;
}

figure.chart {
  min-width: 0;
  margin: 0;
  padding: 13px 14px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface);
}

figure.chart figcaption {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 8px;
  color: var(--text-soft);
  font-size: 12px;
  font-weight: 700;
}

.legend { display: flex; flex-wrap: wrap; gap: 10px; color: var(--muted); font-size: 11px; font-weight: 500; }
.legend-item { display: inline-flex; align-items: center; gap: 5px; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; }
figure.chart svg { display: block; width: 100%; height: auto; border-radius: 6px; }
.chart-point { cursor: pointer; transition: r 120ms ease, stroke-width 120ms ease; }
.chart-point:hover { r: 5; stroke: var(--surface); stroke-width: 2; }

.hist { display: grid; gap: 7px; }
.hist-row { display: grid; grid-template-columns: 88px 1fr 88px; gap: 8px; align-items: center; font-size: 11.5px; }
.hist-row > span:first-child { color: var(--text-soft); }
.hist-row .num { color: var(--text-soft); text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.hist-track { height: 10px; overflow: hidden; border-radius: 999px; background: var(--surface-inset); }
.hist-fill { height: 10px; border-radius: 999px; background-image: linear-gradient(90deg, rgba(255,255,255,.16), rgba(255,255,255,0)); }

.scalar-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(215px, 1fr)); gap: 10px; margin: 10px 0 14px; }
.scalar { min-width: 0; padding: 11px 12px 8px; border: 1px solid var(--border); border-radius: var(--radius-md); background: var(--surface); }
.scalar-tag { color: var(--muted); font-family: var(--font-mono); font-size: 11px; overflow-wrap: anywhere; }
.scalar-value { margin: 4px 0 2px; color: var(--text); font-size: 20px; font-weight: 750; line-height: 1.15; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.scalar-meta { color: var(--muted); font-size: 11px; }
.scalar svg { display: block; width: 100%; height: 36px; margin-top: 6px; }

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0;
  padding: 10px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface-subtle);
}

.spec-manager { display: grid; gap: 10px; }
.spec-editor {
  width: 100%;
  min-height: 360px;
  resize: vertical;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--pre-bg);
  color: var(--pre-text);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.55;
}
.spec-manager .actions { margin: 0; }
.test-description { margin: 0 0 10px; }

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 7px 11px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text-soft);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.2;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: background 140ms ease, border-color 140ms ease, color 140ms ease;
}

.btn:hover { border-color: var(--accent-border); background: var(--accent-soft); color: var(--accent); }

#feedback-form button[type="submit"],
.login-dialog button[type="submit"] {
  border-color: var(--accent);
  background: var(--accent);
  color: var(--accent-contrast);
}

#feedback-form button[type="submit"]:hover,
.login-dialog button[type="submit"]:hover {
  border-color: var(--accent-hover);
  background: var(--accent-hover);
  color: var(--accent-contrast);
}

.btn-approve { border-color: var(--ok); background: var(--ok); color: var(--ok-contrast); }
.btn-approve:hover { border-color: var(--ok); background: var(--ok); color: var(--ok-contrast); filter: brightness(0.96); }
.btn-reject { border-color: var(--bad-border); background: var(--bad-soft); color: var(--bad); }
.btn-reject:hover { border-color: var(--bad); background: var(--bad-soft); color: var(--bad); }

pre {
  margin: 10px 0;
  padding: 14px;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--pre-bg);
  color: var(--pre-text);
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.6;
}

audio { height: 34px; vertical-align: middle; }

details {
  margin: 10px 0;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface-subtle);
}

summary { color: var(--text-soft); font-size: 12px; font-weight: 650; cursor: pointer; }

.stage-tab:focus-visible, .btn:focus-visible, .link-button:focus-visible,
.lang-option:focus-visible, .account-option:focus-visible,
.account-switch-option:focus-visible, .section-jump-btn:focus-visible,
.docs-nav-btn:focus-visible, input:focus-visible, select:focus-visible,
textarea:focus-visible, summary:focus-visible, .back-to-top:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.link-button {
  padding: 0;
  border: 0;
  background: none;
  color: var(--accent);
  font: inherit;
  font-size: 12px;
  text-decoration: underline;
  text-underline-offset: 2px;
  cursor: pointer;
}

.dataset-filters {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
  align-items: end;
  margin: 8px 0 10px;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface-subtle);
}

.dataset-filter { display: flex; flex-direction: column; gap: 5px; font-size: 11.5px; }
.dataset-filter label { color: var(--text-soft); font-weight: 650; }

.dataset-filter select, .dataset-search, .role-select {
  height: 34px;
  padding: 5px 9px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text);
  font: inherit;
  font-size: 12px;
}

.dataset-search { min-width: 220px; }
.dataset-controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin: 10px 0; }
.dataset-controls-right { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.dataset-count { color: var(--muted); font-size: 12px; font-weight: 550; }

.dataset-empty {
  margin: 10px 0;
  padding: 14px;
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);
  background: var(--surface-subtle);
  color: var(--muted);
  font-size: 12px;
  text-align: center;
}

.dataset-row, .detail-row { cursor: pointer; }
.dataset-row:hover, .detail-row:hover, .annotation-task-row:hover, .annotation-member-row:hover { background: var(--surface-inset); }
.detail-row:focus-visible { outline: 2px solid var(--accent-border); outline-offset: -2px; }
.detail-value {
  margin: 0;
  padding: 8px 10px;
  max-height: 320px;
  overflow: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface-subtle);
  color: var(--text-soft);
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.ui-toast {
  position: fixed;
  left: 50%;
  bottom: 24px;
  z-index: 90;
  transform: translateX(-50%) translateY(8px);
  opacity: 0;
  pointer-events: none;
  padding: 8px 14px;
  border-radius: 999px;
  background: #0d213b;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
  box-shadow: 0 12px 28px -14px rgba(10, 25, 48, 0.55);
  transition: opacity 160ms ease, transform 160ms ease;
}

.ui-toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

.annotation-heading { margin: 12px 0 6px; color: var(--text-soft); font-size: 12.5px; font-weight: 700; }
.annotation-task-row { cursor: pointer; }

.annotation-pre {
  margin: 8px 0;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface-subtle);
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.5;
  white-space: pre-wrap;
}

.annotation-note-input {
  width: 100%;
  min-height: 68px;
  margin-top: 6px;
  padding: 8px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text);
  font: inherit;
  font-size: 12px;
  resize: vertical;
}

.annotation-review-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}

.dataset-dialog, .annotation-dialog {
  width: min(700px, calc(100vw - 32px));
  max-height: 85vh;
  padding: 0;
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background: var(--surface);
  color: var(--text);
  box-shadow: var(--shadow-md);
}

.dataset-dialog::backdrop, .annotation-dialog::backdrop {
  background: var(--backdrop);
  -webkit-backdrop-filter: blur(3px);
  backdrop-filter: blur(3px);
}

.dataset-dialog-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
  background: var(--surface-subtle);
}

.dataset-dialog-head h3 { margin: 0; color: var(--text); font-size: 15px; font-weight: 700; }
.dataset-dialog-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.btn-sm { padding: 5px 9px; font-size: 11.5px; }
.dataset-dialog-body { max-height: 66vh; overflow-y: auto; padding: 6px 16px 14px; }
.dataset-dialog-body table { font-size: 12px; table-layout: fixed; }
.dataset-dialog-body th {
  position: static;
  width: 34%;
  vertical-align: top;
  border-bottom-color: var(--border);
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0;
  text-transform: none;
  white-space: nowrap;
}
.dataset-dialog-body td { vertical-align: top; overflow-wrap: anywhere; }

.login-dialog { width: min(520px, calc(100vw - 32px)); }
.row-detail-dialog { width: min(820px, calc(100vw - 32px)); }
.mermaid-diagram {
  margin: 12px 0 14px;
  padding: 12px;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface-subtle);
}

.mermaid-stage { position: relative; margin: 0 auto; }
.mermaid-stage svg.mermaid-edges { position: absolute; inset: 0; z-index: 1; overflow: visible; pointer-events: none; }
.mermaid-edge { fill: none; stroke: var(--muted); stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.mermaid-edge.dashed { stroke-dasharray: 5 4; }
.mermaid-arrow { fill: var(--muted); }

.mermaid-group {
  position: absolute;
  z-index: 0;
  border: 1px dashed var(--border-strong);
  border-radius: 10px;
  background: var(--surface);
  box-shadow: inset 0 0 0 1px var(--surface-subtle);
}

.mermaid-group-label {
  position: absolute;
  top: 7px;
  left: 11px;
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.mermaid-node {
  position: absolute;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 10px;
  box-sizing: border-box;
  border: 1px solid var(--accent-border);
  border-radius: 8px;
  background: var(--surface);
  color: var(--text);
  box-shadow: var(--shadow-sm);
  font-size: 12px;
  line-height: 1.35;
  text-align: center;
  white-space: nowrap;
}

.mermaid-edge-label {
  position: absolute;
  z-index: 3;
  box-sizing: border-box;
  max-width: 230px;
  padding: 2px 5px;
  overflow: hidden;
  transform: translate(-50%, -50%);
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface);
  color: var(--text-soft);
  font-size: 10.5px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
  pointer-events: none;
}

.login-options { display: flex; flex-direction: column; gap: 8px; padding: 14px 16px; }

.login-option {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface);
  cursor: pointer;
}

.login-option:hover { border-color: var(--accent-border); background: var(--surface-subtle); }
.login-option input { margin: 0; }
.login-option-name { display: block; color: var(--text); font-size: 13px; font-weight: 700; }
.login-option-meta { display: block; margin-top: 2px; color: var(--muted); font-size: 11.5px; }

.login-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 16px 16px;
  border-top: 1px solid var(--border);
}

.signed-out {
  margin: 18px 0;
  padding: 24px;
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-lg);
  background: var(--surface);
  text-align: center;
}

.signed-out h2 { margin: 0 0 8px; color: var(--text); font-size: 18px; }
.signed-out p { margin: 0 0 14px; color: var(--muted); }

.account-account { margin-top: 2px; color: var(--muted); font-size: 11px; }
.permission-options { display: flex; flex-wrap: wrap; gap: 4px 10px; }
.permission-option { display: inline-flex; align-items: center; gap: 4px; color: var(--text-soft); font-size: 11px; }
.permission-option input { margin: 0; }

.feedback-panel {
  margin: 10px 0;
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--surface-subtle);
}

.feedback-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }
.feedback-field { display: flex; flex-direction: column; gap: 5px; font-size: 11.5px; }
.feedback-field.wide { grid-column: 1 / -1; }
.feedback-field label { color: var(--text-soft); font-weight: 650; }

.feedback-field input, .feedback-field select, .feedback-field textarea {
  padding: 7px 9px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text);
  font: inherit;
  font-size: 12.5px;
}

.feedback-field textarea { min-height: 78px; resize: vertical; }
.feedback-consent { display: flex; gap: 8px; align-items: flex-start; margin: 12px 0; color: var(--muted); font-size: 11.5px; line-height: 1.5; }
.feedback-status { min-height: 18px; margin-top: 8px; color: var(--muted); font-size: 11.5px; font-weight: 400; }
.feedback-status.ok { color: var(--ok); }
.feedback-status.warn { color: var(--warn); }
.feedback-status.fail { color: var(--bad); }

.feedback-queue-panel {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 12px;
  padding: 10px 12px;
  border: 1px solid var(--warn-border);
  border-radius: var(--radius-md);
  background: var(--warn-soft);
  color: var(--warn);
  font-size: 12px;
}

.feedback-queue-actions { display: flex; flex-wrap: wrap; gap: 6px; }

.docs-browser {
  display: grid;
  grid-template-columns: 232px minmax(0, 1fr);
  gap: 14px;
  align-items: start;
}

.stage-panel[data-stage-panel=docs] > .stage-content > .section {
  margin-top: 0;
  padding: 0;
  border: 0;
  background: transparent;
  box-shadow: none;
}

.stage-panel[data-stage-panel=docs] > .stage-content > .section > .section-note {
  margin-left: 0;
}

.docs-nav {
  position: sticky;
  top: 64px;
  max-height: calc(100vh - 92px);
  overflow: auto;
  padding: 9px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.docs-group { margin-bottom: 10px; }
.docs-group:last-child { margin-bottom: 0; }

.docs-group-title {
  margin: 4px 6px 5px;
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.docs-nav-btn {
  display: block;
  width: 100%;
  margin: 2px 0;
  padding: 7px 9px;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-soft);
  font: inherit;
  font-size: 12px;
  font-weight: 550;
  text-align: left;
  cursor: pointer;
  transition: background 140ms ease, border-color 140ms ease, color 140ms ease;
}

.docs-nav-btn:hover { background: var(--surface-inset); color: var(--text); }
.docs-nav-btn.active { border-color: var(--accent-border); background: var(--accent-soft); color: var(--accent); font-weight: 650; }

.docs-content { min-width: 0; }

.doc-panel {
  min-width: 0;
  padding: 20px 22px;
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.doc-panel-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
}

.doc-title { margin: 0; color: var(--text); font-size: 19px; font-weight: 700; letter-spacing: -0.015em; }
.doc-source-link { color: var(--accent); font-size: 11.5px; font-weight: 600; text-decoration: none; }
.doc-source-link:hover { text-decoration: underline; }
.doc-lang { color: var(--text-soft); font-size: 13px; line-height: 1.7; overflow-wrap: anywhere; }

html[lang="zh"] .doc-lang[lang="en"],
html[lang="en"] .doc-lang[lang="zh"] { display: none; }

.doc-body h2, .doc-body h3 { margin: 18px 0 8px; font-size: 15px; font-weight: 700; letter-spacing: -0.01em; }
.doc-body h4 { margin: 18px 0 8px; color: var(--text); font-size: 15px; font-weight: 700; letter-spacing: -0.01em; }
.doc-body h5 { margin: 14px 0 6px; color: var(--text); font-size: 13.5px; font-weight: 700; }
.doc-body h6 { margin: 12px 0 5px; color: var(--text-soft); font-size: 12.5px; font-weight: 700; }
.doc-body p { margin: 8px 0; }
.doc-body ul, .doc-body ol { margin: 8px 0; padding-left: 21px; }
.doc-body li { margin: 4px 0; }
.doc-body a { color: var(--accent); font-weight: 600; text-decoration: none; }
.doc-body a:hover { text-decoration: underline; }

.doc-body pre {
  margin: 10px 0;
  padding: 12px;
  overflow: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface-subtle);
  color: var(--text-soft);
  font-size: 11.5px;
  line-height: 1.55;
}

.doc-body pre code { padding: 0; background: transparent; color: inherit; font-size: inherit; }

.doc-body table {
  display: block;
  width: 100%;
  margin: 10px 0;
  border-collapse: collapse;
  overflow-x: auto;
  font-size: 12px;
}

.doc-body th, .doc-body td { padding: 7px 9px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
.doc-body th { background: var(--surface-inset); color: var(--text-soft); font-weight: 700; }

.doc-body blockquote {
  margin: 10px 0;
  padding: 8px 12px;
  border-left: 3px solid var(--accent-border);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  background: var(--surface-subtle);
  color: var(--text-soft);
}

.doc-body hr { margin: 16px 0; border: 0; border-top: 1px solid var(--border); }
.doc-body img { max-width: 100%; height: auto; }

@media (max-width: 760px) {
  body { padding: 16px 14px 40px; }
  header.top { display: block; padding: 18px; border-radius: 12px; }
  .header-copy { display: block; }
  h1 { padding-right: 178px; font-size: 23px; }
  .header-github { margin-top: 8px; }
  .header-controls { position: absolute; top: 16px; right: 16px; margin-left: 0; }
  .stage-tabs { top: 4px; margin: 12px 0 14px; padding: 5px; border-radius: 10px; }
  .stage-tab { padding: 6px 10px; font-size: 11px; }
  .section { padding: 16px; border-radius: 12px; }
  .section h2 { font-size: 15.5px; }
  .section-note { margin-left: 0; }
  .kpi-grid { grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 8px; }
  .kpi { padding: 12px; }
  .kpi-value { font-size: 20px; }
  .chart-grid { grid-template-columns: 1fr; }
  .hist-row { grid-template-columns: 72px 1fr 86px; }
  .dataset-search { width: 100%; }
  .actions { padding: 8px; }
  .stage-panel.has-section-jump { grid-template-columns: 1fr; gap: 0; }
  .section-jump {
    position: static;
    flex-direction: row;
    flex-wrap: nowrap;
    align-items: center;
    gap: 4px;
    max-height: none;
    overflow-x: auto;
    margin: 14px 0 0;
    padding: 8px;
    border-radius: 10px;
    scrollbar-width: thin;
  }
  .section-jump-btn { width: auto; white-space: nowrap; }
  .docs-browser { grid-template-columns: 1fr; gap: 10px; }
  .docs-nav {
    position: static;
    display: flex;
    flex-wrap: nowrap;
    gap: 12px;
    max-height: none;
    overflow-x: auto;
    padding: 8px;
    scrollbar-width: thin;
  }
  .docs-group { flex: 0 0 auto; min-width: 144px; max-width: 220px; margin: 0; }
  .docs-group-title { margin: 2px 4px 4px; white-space: nowrap; }
  .docs-nav-btn { display: block; width: 100%; white-space: normal; }
  .doc-panel { padding: 16px 14px; }
  .dataset-filters { padding: 10px; }
  .feedback-panel { padding: 12px; }
}

@media (max-width: 480px) {
  .header-controls { gap: 6px; }
  .account-menu { max-width: calc(100vw - 24px); }
}

@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
}
"""

SCRIPT = """
(() => {
  const root = document.documentElement;
  const themeToggle = document.getElementById("theme-toggle");
  const toggle = document.getElementById("lang-toggle");
  const langMenu = document.getElementById("lang-menu");
  const langChoices = [...document.querySelectorAll("[data-lang-choice]")];
  const taskToggle = document.getElementById("task-toggle");
  const taskMenu = document.getElementById("task-menu");
  let taskChoices = [...document.querySelectorAll("[data-task-choice]")];
  const taskAddToggle = document.getElementById("task-add-toggle");
  const taskAddForm = document.getElementById("task-add-form");
  const taskAddInput = document.getElementById("task-add-input");
  const configElement = document.getElementById("dashboard-config");
  const config = configElement
    ? JSON.parse(configElement.textContent || "{}")
    : { users: [], roles: {} };
  const roles = config.roles || {};
  const users = (config.users || []).map((user) => ({ ...user }));
  const defaultUserId = config.default_user_id || "";
  const sessionKey = config.session_key || "dashboard-session";
  const roleOverrideKey = sessionKey + "-roles";
  const permissionOverrideKey = sessionKey + "-permissions";
  const statusOverrideKey = sessionKey + "-statuses";
  const languageKey = sessionKey + "-language";
  const themeKey = sessionKey + "-theme";
  const taskKey = sessionKey + "-task";
  const taskListKey = sessionKey + "-tasks";
  const annotationStateKey = sessionKey + "-annotations";
  const LOGGED_OUT_SENTINEL = "__signed_out__";
  const accountToggle = document.getElementById("account-toggle");
  const accountMenu = document.getElementById("account-menu");
  const accountName = document.querySelector("[data-account-name]");
  const accountRole = document.querySelector("[data-account-role]");
  const accountSwitch = document.getElementById("account-switch");
  const accountSwitchList = document.getElementById("account-switch-list");
  const loginDialog = document.getElementById("login-dialog");
  const loginForm = document.getElementById("login-form");
  const rowDetailDialog = document.getElementById("row-detail-dialog");
  const signedOutNotice = document.getElementById("signed-out");
  const noAccessNotice = document.getElementById("no-access");
  const translatable = [...document.querySelectorAll("[data-en][data-zh]")];
  const datasetBrowsers = [...document.querySelectorAll("[data-dataset-browser]")];
  const annotationPlatforms = [...document.querySelectorAll("[data-annotation-platform]")];
  const placeholders = [
    ...document.querySelectorAll("[data-en-placeholder][data-zh-placeholder]")
  ];
  let lang = "en";
  let theme = "light";
  let task = "";
  let customTasks = [];
  let currentUserId = null;
  let feedbackStatusKey = "";
  let feedbackStatusClass = "";
  let activeDetailRow = null;
  let mermaidCounter = 0;
  const STATUS_TEXT = {
    submitted: ["Submitted. Feedback ID: ", "已提交。反馈编号："],
    queued: [
      "Collector unavailable. Saved locally and queued for automatic retry.",
      "采集服务暂不可用，已保存到本地并排队，恢复后自动重试。",
    ],
    retried: [
      "Queued feedback delivered to the collector.",
      "排队中的反馈已送达采集服务。",
    ],
    invalid: [
      "Fill the required fields before downloading.",
      "下载前请填写必填项。",
    ],
    failed: [
      "Submission failed and could not be queued in this browser.",
      "提交失败，且无法在此浏览器中排队保存。",
    ],
  };
  function renderFeedbackStatus() {
    const el = document.querySelector("[data-feedback-status]");
    if (!el) {
      return;
    }
    el.className = "feedback-status" + (feedbackStatusClass ? " " + feedbackStatusClass : "");
    if (!feedbackStatusKey) {
      el.textContent = "";
      return;
    }
    const texts = STATUS_TEXT[feedbackStatusKey] || [feedbackStatusKey, feedbackStatusKey];
    el.textContent = texts[lang === "en" ? 0 : 1] + (el.dataset.feedbackId || "");
  }
  function setFeedbackStatus(key, feedbackId, cls) {
    feedbackStatusKey = key;
    feedbackStatusClass = cls || "";
    const el = document.querySelector("[data-feedback-status]");
    if (el) {
      el.dataset.feedbackId = feedbackId || "";
    }
    renderFeedbackStatus();
  }
  const toastEl = document.createElement("div");
  toastEl.id = "ui-toast";
  toastEl.className = "ui-toast";
  toastEl.setAttribute("role", "status");
  toastEl.setAttribute("aria-live", "polite");
  document.body.appendChild(toastEl);
  let toastTimer = null;
  function showToast(text) {
    if (!text) {
      return;
    }
    toastEl.textContent = text;
    toastEl.classList.add("show");
    if (toastTimer) {
      clearTimeout(toastTimer);
    }
    toastTimer = setTimeout(() => { toastEl.classList.remove("show"); }, 1800);
  }
  function uiText(en, zh) {
    return lang === "en" ? en : zh;
  }
  function currentUser() {
    return users.find((user) => user.id === currentUserId) || null;
  }
  function roleLabel(roleKey) {
    const role = roles[roleKey];
    if (!role) {
      return roleKey;
    }
    return uiText(role.label_en, role.label_zh);
  }
  function userName(user) {
    return uiText(user.name_en, user.name_zh);
  }
  function allTabKeys() {
    return [...document.querySelectorAll("[data-stage-tab]")].map(
      (tab) => tab.dataset.stageTab || ""
    );
  }
  function roleDefaultPermissions(roleKey) {
    const role = roles[roleKey];
    if (!role) {
      return [];
    }
    const keys = allTabKeys();
    if (role.permissions === null) {
      return keys;
    }
    const allowed = new Set(role.permissions || []);
    return keys.filter((key) => allowed.has(key));
  }
  function userPermissions(user) {
    if (!user) {
      return [];
    }
    if (Array.isArray(user.permission_overrides)) {
      const allowed = new Set(user.permission_overrides);
      return allTabKeys().filter((key) => allowed.has(key));
    }
    return roleDefaultPermissions(user.role);
  }
  function permissionsMatchRole(user) {
    const defaults = roleDefaultPermissions(user.role);
    const current = userPermissions(user);
    return (
      defaults.length === current.length &&
      defaults.every((key, index) => key === current[index])
    );
  }
  function loadRoleOverrides() {
    try {
      const overrides = JSON.parse(localStorage.getItem(roleOverrideKey) || "{}");
      if (overrides && typeof overrides === "object") {
        for (const user of users) {
          if (roles[overrides[user.id]]) {
            user.role = overrides[user.id];
          }
        }
      }
    } catch (error) {
      return;
    }
  }
  function saveRoleOverrides() {
    const overrides = {};
    const originals = config.users || [];
    for (const user of users) {
      const original = originals.find((item) => item.id === user.id);
      if (original && original.role !== user.role) {
        overrides[user.id] = user.role;
      }
    }
    try {
      localStorage.setItem(roleOverrideKey, JSON.stringify(overrides));
    } catch (error) {
      return;
    }
  }
  function loadPermissionOverrides() {
    try {
      const overrides = JSON.parse(localStorage.getItem(permissionOverrideKey) || "{}");
      if (!overrides || typeof overrides !== "object") {
        return;
      }
      for (const user of users) {
        const stored = overrides[user.id];
        if (!Array.isArray(stored)) {
          continue;
        }
        user.permission_overrides = allTabKeys().filter((key) => stored.includes(key));
      }
    } catch (error) {
      return;
    }
  }
  function savePermissionOverrides() {
    const overrides = {};
    for (const user of users) {
      if (!permissionsMatchRole(user)) {
        overrides[user.id] = userPermissions(user);
      }
    }
    try {
      localStorage.setItem(permissionOverrideKey, JSON.stringify(overrides));
    } catch (error) {
      return;
    }
  }
  function loadStatusOverrides() {
    try {
      const overrides = JSON.parse(localStorage.getItem(statusOverrideKey) || "{}");
      if (!overrides || typeof overrides !== "object") {
        return;
      }
      for (const user of users) {
        if (overrides[user.id] === "enabled" || overrides[user.id] === "disabled") {
          user.status = overrides[user.id];
        }
      }
    } catch (error) {
      return;
    }
  }
  function saveStatusOverrides() {
    const overrides = {};
    for (const user of users) {
      overrides[user.id] = user.status === "disabled" ? "disabled" : "enabled";
    }
    try {
      localStorage.setItem(statusOverrideKey, JSON.stringify(overrides));
    } catch (error) {
      return;
    }
  }
  function loadCurrentUser() {
    let stored = null;
    try {
      stored = localStorage.getItem(sessionKey);
    } catch (error) {
      stored = null;
    }
    if (stored === LOGGED_OUT_SENTINEL) {
      currentUserId = null;
      return;
    }
    if (stored && users.some((user) => user.id === stored)) {
      currentUserId = stored;
      return;
    }
    currentUserId =
      (defaultUserId && users.some((user) => user.id === defaultUserId)
        ? defaultUserId
        : users[0] && users[0].id) || null;
  }
  function saveCurrentUser() {
    try {
      localStorage.setItem(sessionKey, currentUserId || LOGGED_OUT_SENTINEL);
    } catch (error) {
      return;
    }
  }
  function loadLanguage() {
    try {
      const stored = localStorage.getItem(languageKey);
      if (stored === "en" || stored === "zh") {
        lang = stored;
      }
    } catch (error) {
      return;
    }
  }
  function saveLanguage() {
    try {
      localStorage.setItem(languageKey, lang);
    } catch (error) {
      return;
    }
  }
  function loadTheme() {
    try {
      const stored = localStorage.getItem(themeKey);
      if (stored === "dark" || stored === "light") {
        theme = stored;
      }
    } catch (error) {
      return;
    }
  }
  function saveTheme() {
    try {
      localStorage.setItem(themeKey, theme);
    } catch (error) {
      return;
    }
  }
  function applyTheme() {
    if (theme === "dark") {
      root.setAttribute("data-theme", "dark");
    } else {
      root.removeAttribute("data-theme");
    }
    if (themeToggle) {
      const sun = themeToggle.querySelector("[data-theme-sun]");
      const moon = themeToggle.querySelector("[data-theme-moon]");
      if (sun) {
        sun.toggleAttribute("hidden", theme !== "dark");
      }
      if (moon) {
        moon.toggleAttribute("hidden", theme === "dark");
      }
      const label = theme === "dark"
        ? uiText("Switch to light mode", "切换浅色模式")
        : uiText("Switch to dark mode", "切换深色模式");
      themeToggle.setAttribute("aria-label", label);
      themeToggle.setAttribute("title", label);
    }
  }
  function taskLabel(def) {
    return lang === "en"
      ? def.en || def.zh || def.id || ""
      : def.zh || def.en || def.id || "";
  }
  function addTaskChoice(def) {
    if (!taskMenu || taskChoices.some((choice) => choice.dataset.taskChoice === def.id)) {
      return;
    }
    const choice = document.createElement("button");
    choice.className = "task-option";
    choice.type = "button";
    choice.setAttribute("role", "menuitemradio");
    choice.setAttribute("aria-checked", "false");
    choice.dataset.taskChoice = def.id;
    choice.dataset.en = def.en || def.name || def.id;
    choice.dataset.zh = def.zh || def.name || def.id;
    choice.textContent = taskLabel(def);
    const footer = taskMenu.querySelector(".task-menu-footer");
    taskMenu.insertBefore(choice, footer || null);
    taskChoices.push(choice);
    translatable.push(choice);
  }
  function addCustomTaskPanels(id) {
    const stageKeys = [
      "data",
      "model",
      "training",
      "inference",
      "harness",
      "eval",
      "safety",
      "ops",
    ];
    for (const key of stageKeys) {
      const stage = [...document.querySelectorAll("[data-stage-panel]")].find(
        (item) => item.dataset.stagePanel === key
      );
      if (!stage) {
        continue;
      }
      const exists = [...stage.querySelectorAll("[data-task-panel]")].some(
        (panel) => panel.dataset.taskPanel === id
      );
      if (exists) {
        continue;
      }
      const wrap = stage.querySelector(".stage-content") || stage;
      const panel = document.createElement("div");
      panel.className = "task-panel";
      panel.dataset.taskPanel = id;
      panel.hidden = true;
      const block = document.createElement("div");
      block.className = "section";
      const heading = document.createElement("h2");
      heading.dataset.en = "Task data";
      heading.dataset.zh = "任务数据";
      heading.textContent = uiText("Task data", "任务数据");
      const note = document.createElement("p");
      note.className = "muted";
      note.dataset.en = "No run data recorded for this task yet.";
      note.dataset.zh = "此任务暂无运行数据。";
      note.textContent = uiText("No run data recorded for this task yet.", "此任务暂无运行数据。");
      block.append(heading, note);
      panel.appendChild(block);
      wrap.appendChild(panel);
      translatable.push(heading, note);
    }
  }
  function ensureCustomTask(def) {
    if (!def || typeof def.id !== "string" || !def.id) {
      return;
    }
    if (!customTasks.some((item) => item.id === def.id)) {
      customTasks.push(def);
    }
    addTaskChoice(def);
    addCustomTaskPanels(def.id);
  }
  function loadCustomTasks() {
    try {
      const stored = JSON.parse(localStorage.getItem(taskListKey) || "[]");
      if (!Array.isArray(stored)) {
        return;
      }
      for (const item of stored) {
        if (!item || typeof item !== "object" || typeof item.id !== "string") {
          continue;
        }
        if (taskChoices.some((choice) => choice.dataset.taskChoice === item.id)) {
          continue;
        }
        const name = String(item.name || item.en || item.zh || item.id).trim();
        if (!name) {
          continue;
        }
        ensureCustomTask({ id: item.id, en: name, zh: name });
      }
    } catch (error) {
      return;
    }
  }
  function saveCustomTasks() {
    try {
      localStorage.setItem(
        taskListKey,
        JSON.stringify(
          customTasks.map((item) => ({
            id: item.id,
            name: item.zh || item.en || item.id,
          }))
        )
      );
    } catch (error) {
      return;
    }
  }
  function createCustomTask(name) {
    const clean = String(name || "").trim();
    if (!clean || !taskMenu) {
      return "";
    }
    const base = "custom-" + Date.now().toString(36);
    let id = base;
    let suffix = 1;
    while (taskChoices.some((choice) => choice.dataset.taskChoice === id)) {
      id = base + "-" + suffix;
      suffix += 1;
    }
    ensureCustomTask({ id: id, en: clean, zh: clean });
    saveCustomTasks();
    task = id;
    saveTask();
    setTaskMenu(false);
    applyTask();
    if (taskAddInput) {
      taskAddInput.value = "";
    }
    if (taskAddForm) {
      taskAddForm.hidden = true;
    }
    return id;
  }
  function pad2(value) {
    return String(value).padStart(2, "0");
  }
  function testTaskName(date = new Date()) {
    return (
      date.getFullYear() +
      pad2(date.getMonth() + 1) +
      pad2(date.getDate()) +
      "-" +
      pad2(date.getHours()) +
      pad2(date.getMinutes()) +
      "-test"
    );
  }
  function createTestTask() {
    const id = testTaskName();
    if (!taskMenu || taskChoices.some((choice) => choice.dataset.taskChoice === id)) {
      return id;
    }
    ensureCustomTask({ id: id, en: id, zh: id });
    saveCustomTasks();
    return id;
  }
  function loadTask() {
    if (!task) {
      task = (taskChoices[0] && taskChoices[0].dataset.taskChoice) || "";
    }
    try {
      const stored = localStorage.getItem(taskKey);
      if (stored && taskChoices.some((choice) => choice.dataset.taskChoice === stored)) {
        task = stored;
      }
    } catch (error) {
      return;
    }
  }
  function saveTask() {
    try {
      localStorage.setItem(taskKey, task);
    } catch (error) {
      return;
    }
  }
  function updateTaskToggleLabel() {
    if (!taskToggle) {
      return;
    }
    const active = taskChoices.find((choice) => choice.dataset.taskChoice === task);
    const name = active ? (lang === "en" ? active.dataset.en || "" : active.dataset.zh || "") : "";
    const label = lang === "en"
      ? "Task" + (name ? ": " + name : "")
      : "任务" + (name ? "：" + name : "");
    taskToggle.setAttribute("aria-label", label);
    taskToggle.setAttribute("title", label);
  }
  function applyTask() {
    root.setAttribute("data-task", task);
    for (const panel of document.querySelectorAll("[data-task-panel]")) {
      panel.hidden = panel.dataset.taskPanel !== task;
    }
    for (const choice of taskChoices) {
      const active = choice.dataset.taskChoice === task;
      choice.classList.toggle("active", active);
      choice.setAttribute("aria-checked", active ? "true" : "false");
    }
    updateTaskToggleLabel();
    const stages = [...document.querySelectorAll("[data-stage-panel]")];
    for (const panel of stages) {
      const jump = panel.querySelector(".section-jump");
      if (jump) {
        jump.remove();
      }
      panel.classList.remove("has-section-jump");
      sectionJumpState.delete(panel);
    }
    const current = stages.find((panel) => !panel.hidden);
    if (current) {
      ensureSectionJump(current);
    }
    requestSectionJumpUpdate();
  }
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      theme = theme === "dark" ? "light" : "dark";
      saveTheme();
      applyTheme();
    });
  }
  function renderAccount() {
    const user = currentUser();
    if (accountName) {
      accountName.textContent = user ? userName(user) : uiText("Not signed in", "未登录");
    }
    if (accountRole) {
      accountRole.textContent = user
        ? roleLabel(user.role)
        : uiText("Choose a demo account to continue", "请选择示例账号登录");
    }
    if (accountToggle) {
      const label = user
        ? uiText(
            "Account: " + userName(user) + " (" + roleLabel(user.role) + ")",
            "账号：" + userName(user) + "（" + roleLabel(user.role) + "）"
          )
        : uiText("Sign in", "登录");
      accountToggle.setAttribute("aria-label", label);
      accountToggle.setAttribute("title", label);
    }
    if (accountSwitch) {
      accountSwitch.hidden = !user;
      if (!user) {
        accountSwitch.setAttribute("aria-expanded", "false");
      }
    }
    if (accountSwitchList && !user) {
      accountSwitchList.hidden = true;
    }
    for (const option of document.querySelectorAll("[data-switch-user]")) {
      const isCurrent = Boolean(user) && option.dataset.switchUser === currentUserId;
      option.classList.toggle("active", isCurrent);
      option.setAttribute("aria-checked", isCurrent ? "true" : "false");
    }
    for (const roleTag of document.querySelectorAll("[data-switch-role]")) {
      const switchUser = users.find((item) => item.id === roleTag.dataset.switchRole);
      if (!switchUser) {
        continue;
      }
      const role = roles[switchUser.role];
      roleTag.textContent = roleLabel(switchUser.role);
      roleTag.dataset.en = role ? role.label_en : switchUser.role;
      roleTag.dataset.zh = role ? role.label_zh : switchUser.role;
    }
    const menuLogin = document.getElementById("account-login");
    const menuLogout = document.getElementById("account-logout");
    if (menuLogin) {
      menuLogin.hidden = Boolean(user);
    }
    if (menuLogout) {
      menuLogout.hidden = !user;
    }
    if (signedOutNotice) {
      signedOutNotice.hidden = Boolean(user);
    }
    if (noAccessNotice) {
      const hasAccess = Boolean(user) && userPermissions(user).length > 0;
      noAccessNotice.hidden = !user || hasAccess;
    }
  }
  function renderPeople() {
    for (const select of document.querySelectorAll("[data-user-role]")) {
      const user = users.find((item) => item.id === select.dataset.userRole);
      if (user) {
        select.value = user.role;
      }
    }
    for (const checkbox of document.querySelectorAll("[data-user-permission]")) {
      const user = users.find((item) => item.id === checkbox.dataset.userPermission);
      if (!user) {
        continue;
      }
      checkbox.disabled = false;
      checkbox.checked = userPermissions(user).includes(checkbox.value);
    }
    for (const select of document.querySelectorAll("[data-user-status]")) {
      const user = users.find((item) => item.id === select.dataset.userStatus);
      if (user) {
        select.value = user.status === "disabled" ? "disabled" : "enabled";
      }
    }
  }
  function applyLanguage() {
    root.lang = lang;
    for (const el of translatable) {
      el.textContent = el.dataset[lang] || el.dataset.en || "";
    }
    for (const el of placeholders) {
      el.placeholder = lang === "en" ? el.dataset.enPlaceholder : el.dataset.zhPlaceholder;
    }
    for (const link of document.querySelectorAll("[data-en-href][data-zh-href]")) {
      link.href = lang === "en" ? link.dataset.enHref : link.dataset.zhHref;
    }
    if (toggle) {
      const label = lang === "en" ? "Choose language" : "选择语言";
      toggle.setAttribute("aria-label", label);
      toggle.setAttribute("title", label);
    }
    for (const choice of langChoices) {
      const active = choice.dataset.langChoice === lang;
      choice.classList.toggle("active", active);
      choice.setAttribute("aria-checked", active ? "true" : "false");
    }
    renderAccount();
    renderPeople();
    renderFeedbackStatus();
    updateTaskToggleLabel();
    applyTheme();
    filterDatasetBrowsers();
    filterAnnotationPlatforms();
    for (const panel of document.querySelectorAll("[data-stage-panel]")) {
      const jump = panel.querySelector(".section-jump");
      if (jump) {
        for (const btn of jump.querySelectorAll(".section-jump-btn")) {
          btn.textContent = lang === "en" ? btn.dataset.en || "" : btn.dataset.zh || "";
        }
      }
    }
    requestSectionJumpUpdate();
    const backBtn = document.getElementById("back-to-top");
    if (backBtn) {
      const label = uiText("Back to top", "返回顶部");
      backBtn.textContent = "↑";
      backBtn.setAttribute("aria-label", label);
      backBtn.setAttribute("title", label);
    }
    if (rowDetailDialog && rowDetailDialog.open && activeDetailRow) {
      renderDetailBody(activeDetailRow);
    }
  }
  function filterDataset(browser) {
    const selects = [...browser.querySelectorAll("[data-dataset-filter]")];
    const searchInput = browser.querySelector("[data-dataset-search]");
    const query = searchInput ? String(searchInput.value || "").trim().toLowerCase() : "";
    const rows = [...browser.querySelectorAll("[data-dataset-row]")];
    let visible = 0;
    for (const row of rows) {
      let show = true;
      for (const select of selects) {
        if (!select.value) {
          continue;
        }
        if (row.getAttribute("data-facet-" + select.dataset.datasetFilter) !== select.value) {
          show = false;
          break;
        }
      }
      if (show && query) {
        const dialog = browser.querySelector(
          '[data-dataset-dialog="' + row.dataset.datasetRow + '"]'
        );
        const haystack = (
          (row.textContent || "") +
          " " +
          (dialog ? dialog.textContent || "" : "")
        ).toLowerCase();
        if (!haystack.includes(query)) {
          show = false;
        }
      }
      row.hidden = !show;
      if (show) {
        visible += 1;
      }
    }
    const count = browser.querySelector("[data-dataset-count]");
    if (count) {
      const total = rows.length;
      count.dataset.en = "Showing " + visible + " of " + total + " samples";
      count.dataset.zh = "显示 " + total + " 条样本中的 " + visible + " 条";
      count.textContent = lang === "en" ? count.dataset.en : count.dataset.zh;
    }
    const empty = browser.querySelector("[data-dataset-empty]");
    if (empty) {
      empty.hidden = visible !== 0;
    }
  }
  function filterDatasetBrowsers() {
    for (const browser of datasetBrowsers) {
      filterDataset(browser);
    }
  }
  function currentAnnotatorSlug(platform) {
    const user = currentUser();
    if (!user || user.role !== "annotator") {
      return null;
    }
    const members = [...platform.querySelectorAll("[data-annotation-member]")];
    const slugs = members.map((m) => m.dataset.annotator || "");
    const byName = String(user.name_en || "").trim().toLowerCase().replace(/\\s+/g, "-");
    if (slugs.includes(byName)) {
      return byName;
    }
    return slugs[0] || null;
  }
  function annotationMatches(row, selects, ownSlug) {
    if (ownSlug && row.getAttribute("data-annotator") !== ownSlug) {
      return false;
    }
    for (const select of selects) {
      if (!select.value) {
        continue;
      }
      const attr = select.dataset.annotationSelect === "annotator" ? "data-annotator" : "data-role";
      if (row.getAttribute(attr) !== select.value) {
        return false;
      }
    }
    return true;
  }
  function filterAnnotationPlatform(platform) {
    const selects = [...platform.querySelectorAll("[data-annotation-select]")];
    const ownSlug = currentAnnotatorSlug(platform);
    const annotatorSelect = platform.querySelector('[data-annotation-select="annotator"]');
    if (annotatorSelect) {
      if (ownSlug) {
        annotatorSelect.value = ownSlug;
        annotatorSelect.disabled = true;
      } else {
        annotatorSelect.disabled = false;
      }
    }
    const tasks = [...platform.querySelectorAll("[data-annotation-task]")];
    const members = [...platform.querySelectorAll("[data-annotation-member]")];
    let visible = 0;
    for (const task of tasks) {
      const show = annotationMatches(task, selects, ownSlug);
      task.hidden = !show;
      if (show) {
        visible += 1;
      }
    }
    for (const member of members) {
      member.hidden = !annotationMatches(member, selects, ownSlug);
    }
    const count = platform.querySelector("[data-annotation-count]");
    if (count) {
      const total = tasks.length;
      count.dataset.en = "Showing " + visible + " of " + total + " annotation tasks";
      count.dataset.zh = "显示 " + total + " 个标注任务中的 " + visible + " 个";
      count.textContent = lang === "en" ? count.dataset.en : count.dataset.zh;
    }
    const empty = platform.querySelector("[data-annotation-empty]");
    if (empty) {
      empty.hidden = visible !== 0;
    }
  }
  function filterAnnotationPlatforms() {
    function loadAnnotationState() {
    try {
      return JSON.parse(localStorage.getItem(annotationStateKey) || "{}");
    } catch (error) {
      return {};
    }
  }
  function saveAnnotationState(state) {
    try {
      localStorage.setItem(annotationStateKey, JSON.stringify(state));
    } catch (error) {
      return;
    }
  }
  function applyAnnotationDecision(taskId, verdict, note) {
    const state = loadAnnotationState();
    state[taskId] = { verdict: verdict, note: note || "" };
    saveAnnotationState(state);
    const row = document.querySelector('[data-annotation-task="' + taskId + '"]');
    if (row) {
      const statusCell = row.querySelector("[data-annotation-status-cell]");
      if (statusCell) {
        if (verdict === "approved") {
          statusCell.innerHTML = '<span class="pass" data-en="approved" data-zh="已通过">' + uiText("approved", "已通过") + "</span>";
        } else {
          statusCell.innerHTML = '<span class="fail" data-en="needs fix" data-zh="需修正">' + uiText("needs fix", "需修正") + "</span>";
        }
      }
    }
    const dialog = document.querySelector('[data-annotation-dialog="' + taskId + '"]');
    if (dialog) {
      const statusEl = dialog.querySelector("[data-annotation-dialog-status]");
      if (statusEl) {
        statusEl.textContent = verdict === "approved"
          ? uiText("Approved", "已通过")
          : uiText("Needs fix", "需修正");
      }
    }
  }
  function visibleAnnotationIds(platform) {
    if (!platform) {
      return [];
    }
    return [...platform.querySelectorAll("[data-annotation-task]")]
      .filter((row) => !row.hidden)
      .map((row) => row.dataset.annotationTask || "");
  }
  function openAnnotationDialog(taskId) {
    const dialog = document.querySelector('[data-annotation-dialog="' + taskId + '"]');
    if (!dialog || typeof dialog.showModal !== "function") {
      return;
    }
    const state = loadAnnotationState();
    const saved = state[taskId];
    const noteEl = dialog.querySelector("[data-annotation-note]");
    if (noteEl && saved && typeof saved.note === "string") {
      noteEl.value = saved.note;
    }
    if (!dialog.open) {
      dialog.showModal();
    }
    const platform = dialog.closest("[data-annotation-platform]");
    const ids = visibleAnnotationIds(platform);
    const idx = ids.indexOf(taskId);
    const prevBtn = dialog.querySelector("[data-annotation-prev]");
    const nextBtn = dialog.querySelector("[data-annotation-next]");
    if (prevBtn) {
      prevBtn.disabled = idx <= 0;
    }
    if (nextBtn) {
      nextBtn.disabled = idx < 0 || idx >= ids.length - 1;
    }
  }
  function stepAnnotationDialog(dialog, delta) {
    const platform = dialog.closest("[data-annotation-platform]");
    const ids = visibleAnnotationIds(platform);
    const idx = ids.indexOf(dialog.dataset.annotationDialog || "");
    const targetId = ids[idx + delta];
    if (!targetId) {
      return false;
    }
    dialog.close();
    openAnnotationDialog(targetId);
    return true;
  }
  for (const row of document.querySelectorAll("[data-annotation-task]")) {
    row.addEventListener("click", () => {
      const sel = window.getSelection ? window.getSelection().toString() : "";
      if (sel) {
        return;
      }
      openAnnotationDialog(row.dataset.annotationTask || "");
    });
  }
  for (const dialog of document.querySelectorAll("[data-annotation-dialog]")) {
    const taskId = dialog.dataset.annotationDialog || "";
    const close = dialog.querySelector("[data-annotation-close]");
    if (close) {
      close.addEventListener("click", () => dialog.close());
    }
    const prevBtn = dialog.querySelector("[data-annotation-prev]");
    if (prevBtn) {
      prevBtn.addEventListener("click", () => stepAnnotationDialog(dialog, -1));
    }
    const nextBtn = dialog.querySelector("[data-annotation-next]");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => stepAnnotationDialog(dialog, 1));
    }
    const approveBtn = dialog.querySelector("[data-annotation-approve]");
    if (approveBtn) {
      approveBtn.addEventListener("click", () => {
        const noteEl = dialog.querySelector("[data-annotation-note]");
        applyAnnotationDecision(taskId, "approved", noteEl ? noteEl.value : "");
        showToast(uiText("Annotation approved", "已审核通过"));
      });
    }
    const approveNextBtn = dialog.querySelector("[data-annotation-approve-next]");
    if (approveNextBtn) {
      approveNextBtn.addEventListener("click", () => {
        const noteEl = dialog.querySelector("[data-annotation-note]");
        applyAnnotationDecision(taskId, "approved", noteEl ? noteEl.value : "");
        showToast(uiText("Approved, moving to next", "已通过，进入下一条"));
        if (!stepAnnotationDialog(dialog, 1)) {
          dialog.close();
        }
      });
    }
    const rejectBtn = dialog.querySelector("[data-annotation-reject]");
    if (rejectBtn) {
      rejectBtn.addEventListener("click", () => {
        const noteEl = dialog.querySelector("[data-annotation-note]");
        applyAnnotationDecision(taskId, "needs_fix", noteEl ? noteEl.value : "");
        showToast(uiText("Marked as needs fix", "已退回重标"));
      });
    }
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) {
        dialog.close();
      }
    });
  }
  const savedAnnotations = loadAnnotationState();
  for (const [savedId, savedItem] of Object.entries(savedAnnotations)) {
    if (savedItem && savedItem.verdict) {
      applyAnnotationDecision(savedId, savedItem.verdict, savedItem.note || "");
    }
  }
  for (const platform of annotationPlatforms) {
      filterAnnotationPlatform(platform);
    }
  }
  function setLanguageMenu(open) {
    if (!toggle || !langMenu) {
      return;
    }
    langMenu.hidden = !open;
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  }
  function setTaskMenu(open) {
    if (!taskToggle || !taskMenu) {
      return;
    }
    taskMenu.hidden = !open;
    taskToggle.setAttribute("aria-expanded", open ? "true" : "false");
  }
  function setAccountSwitchList(open) {
    if (!accountSwitch || !accountSwitchList) {
      return;
    }
    accountSwitchList.hidden = !open;
    accountSwitch.setAttribute("aria-expanded", open ? "true" : "false");
  }
  function setAccountMenu(open) {
    if (!accountToggle || !accountMenu) {
      return;
    }
    accountMenu.hidden = !open;
    accountToggle.setAttribute("aria-expanded", open ? "true" : "false");
    if (!open) {
      setAccountSwitchList(false);
    }
  }
  function openLoginDialog() {
    setAccountMenu(false);
    if (!loginDialog) {
      return;
    }
    const user = currentUser();
    const targetId = user ? user.id : users[0] && users[0].id;
    if (loginForm) {
      for (const input of loginForm.querySelectorAll('input[name="user_id"]')) {
        input.checked = input.value === targetId;
      }
    }
    if (typeof loginDialog.showModal === "function") {
      if (!loginDialog.open) {
        loginDialog.showModal();
      }
    } else {
      loginDialog.setAttribute("open", "");
    }
  }
  function closeLoginDialog() {
    if (!loginDialog) {
      return;
    }
    if (typeof loginDialog.close === "function" && loginDialog.open) {
      loginDialog.close();
    } else {
      loginDialog.removeAttribute("open");
    }
  }
  function signIn(userId) {
    const user = users.find((item) => item.id === userId);
    if (!user) {
      return;
    }
    currentUserId = user.id;
    saveCurrentUser();
    closeLoginDialog();
    setAccountMenu(false);
    applyAccess();
  }
  function signOut() {
    currentUserId = null;
    saveCurrentUser();
    closeLoginDialog();
    setAccountMenu(false);
    applyAccess();
  }
  if (toggle && langMenu) {
    toggle.addEventListener("click", (event) => {
      event.stopPropagation();
      setLanguageMenu(langMenu.hidden);
    });
    for (const choice of langChoices) {
      choice.addEventListener("click", () => {
        lang = choice.dataset.langChoice;
        saveLanguage();
        setLanguageMenu(false);
        applyLanguage();
      });
    }
  }
  if (taskToggle && taskMenu) {
    taskToggle.addEventListener("click", (event) => {
      event.stopPropagation();
      setTaskMenu(taskMenu.hidden);
    });
    taskMenu.addEventListener("click", (event) => {
      const target = event.target instanceof Element ? event.target : null;
      const choice = target ? target.closest("[data-task-choice]") : null;
      if (!choice || !taskMenu.contains(choice)) {
        return;
      }
      task = choice.dataset.taskChoice || "";
      saveTask();
      setTaskMenu(false);
      applyTask();
    });
    if (taskAddToggle && taskAddForm && taskAddInput) {
      taskAddToggle.addEventListener("click", (event) => {
        event.stopPropagation();
        taskAddForm.hidden = !taskAddForm.hidden;
        if (!taskAddForm.hidden) {
          taskAddInput.focus();
        }
      });
      taskAddForm.addEventListener("submit", (event) => {
        event.preventDefault();
        event.stopPropagation();
        createCustomTask(taskAddInput.value);
      });
      taskAddInput.addEventListener("click", (event) => event.stopPropagation());
    }
  }
  if (accountToggle && accountMenu) {
    accountToggle.addEventListener("click", (event) => {
      event.stopPropagation();
      setAccountMenu(accountMenu.hidden);
    });
  }
  for (const action of document.querySelectorAll("[data-account-action]")) {
    action.addEventListener("click", (event) => {
      if (action.dataset.accountAction === "login") {
        openLoginDialog();
      } else if (action.dataset.accountAction === "logout") {
        signOut();
      } else if (action.dataset.accountAction === "switch") {
        event.stopPropagation();
        setAccountSwitchList(Boolean(accountSwitchList && accountSwitchList.hidden));
      }
    });
  }
  for (const option of document.querySelectorAll("[data-switch-user]")) {
    option.addEventListener("click", () => {
      signIn(option.dataset.switchUser || "");
    });
  }
  if (loginForm) {
    loginForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const selected = loginForm.querySelector('input[name="user_id"]:checked');
      if (selected) {
        signIn(selected.value);
      }
    });
  }
  for (const close of document.querySelectorAll("[data-login-close], [data-login-cancel]")) {
    close.addEventListener("click", closeLoginDialog);
  }
  document.addEventListener("click", (event) => {
    if (langMenu && !langMenu.hidden &&
        !langMenu.contains(event.target) && !toggle.contains(event.target)) {
      setLanguageMenu(false);
    }
    if (taskMenu && taskToggle && !taskMenu.hidden &&
        !taskMenu.contains(event.target) && !taskToggle.contains(event.target)) {
      setTaskMenu(false);
    }
    if (accountMenu && accountToggle && !accountMenu.hidden &&
        !accountMenu.contains(event.target) && !accountToggle.contains(event.target)) {
      setAccountMenu(false);
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      if (langMenu && !langMenu.hidden) {
        setLanguageMenu(false);
        if (toggle) {
          toggle.focus();
        }
      }
      if (taskMenu && !taskMenu.hidden) {
        setTaskMenu(false);
        if (taskToggle) {
          taskToggle.focus();
        }
      }
      if (accountMenu && !accountMenu.hidden) {
        setAccountMenu(false);
        if (accountToggle) {
          accountToggle.focus();
        }
      }
    }
  });
  for (const btn of document.querySelectorAll("[data-copy]")) {
    btn.addEventListener("click", async () => {
      const createdTask = btn.dataset.testRun ? createTestTask() : "";
      let label;
      try {
        await navigator.clipboard.writeText(btn.dataset.copy);
        label = lang === "en" ? "copied" : "已复制";
        showToast(
          createdTask
            ? uiText(
                "Copied to clipboard | Task created: " + createdTask,
                "已复制到剪贴板 | 已创建任务：" + createdTask
              )
            : uiText("Copied to clipboard", "已复制到剪贴板")
        );
      } catch (error) {
        label = lang === "en" ? "copy failed" : "复制失败";
        if (createdTask) {
          showToast(uiText("Task created: " + createdTask, "已创建任务：" + createdTask));
        }
      }
      btn.textContent = label;
      setTimeout(() => { btn.textContent = btn.dataset[lang] || ""; }, 1200);
    });
  }
  for (const btn of document.querySelectorAll("[data-copy-target]")) {
    btn.addEventListener("click", async () => {
      const target = document.getElementById(btn.dataset.copyTarget || "");
      let label;
      try {
        await navigator.clipboard.writeText(target ? target.textContent || "" : "");
        label = lang === "en" ? "copied" : "已复制";
        showToast(uiText("Copied RTL to clipboard", "已复制 RTL 到剪贴板"));
      } catch (error) {
        label = lang === "en" ? "copy failed" : "复制失败";
      }
      btn.textContent = label;
      setTimeout(() => { btn.textContent = btn.dataset[lang] || ""; }, 1200);
    });
  }
  for (const btn of document.querySelectorAll("[data-toggle]")) {
    const target = document.getElementById(btn.dataset.toggle);
    if (!target) {
      continue;
    }
    btn.setAttribute("aria-controls", target.id);
    btn.setAttribute("aria-expanded", target.hidden ? "false" : "true");
    btn.addEventListener("click", () => {
      target.hidden = !target.hidden;
      btn.setAttribute("aria-expanded", target.hidden ? "false" : "true");
    });
  }
  for (const btn of document.querySelectorAll("[data-audio]")) {
    const audio = document.getElementById(btn.dataset.audio);
    btn.addEventListener("click", () => {
      if (!audio) {
        return;
      }
      if (audio.paused) {
        audio.play();
      } else {
        audio.pause();
      }
    });
  }
  const tabs = [...document.querySelectorAll("[data-stage-tab]")];
  const panels = [...document.querySelectorAll("[data-stage-panel]")];
  const separators = [...document.querySelectorAll("[data-stage-sep]")];
  function visibleTabs() {
    return tabs.filter(tab => !tab.hidden);
  }
  function showStage(name, options = {}) {
    const target = tabs.find(tab => tab.dataset.stageTab === name && !tab.hidden);
    if (!target) {
      return;
    }
    for (const tab of tabs) {
      const active = tab === target;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
      tab.tabIndex = active ? 0 : -1;
    }
    let activePanel = null;
    for (const panel of panels) {
      const active = panel.dataset.stagePanel === name;
      panel.hidden = !active;
      if (active) {
        activePanel = panel;
      }
    }
    const nav = document.querySelector(".stage-tabs");
    if (nav) {
      const navRect = nav.getBoundingClientRect();
      const tabRect = target.getBoundingClientRect();
      const delta = tabRect.left + tabRect.width / 2 - (navRect.left + navRect.width / 2);
      if (Math.abs(delta) > 1) {
        nav.scrollBy({ left: delta });
      }
    }
    if (options.reveal && activePanel && nav) {
      const navBottom = nav.getBoundingClientRect().bottom;
      if (activePanel.getBoundingClientRect().top < navBottom + 8) {
        const top = activePanel.getBoundingClientRect().top + window.scrollY
          - nav.offsetHeight - 16;
        window.scrollTo(0, Math.max(0, top));
      }
    }
    if (activePanel) {
      ensureSectionJump(activePanel);
    }
    requestSectionJumpUpdate();
    try {
      history.replaceState(null, "", "#" + name);
    } catch (error) {
      window.location.hash = name;
    }
  }
  const sectionJumpState = new WeakMap();
  function setSectionJumpActive(panel, index) {
    const state = sectionJumpState.get(panel);
    if (!state || index < 0 || index >= state.buttons.length) {
      return;
    }
    state.buttons.forEach((btn, btnIndex) => {
      const active = btnIndex === index;
      btn.classList.toggle("active", active);
      if (active) {
        btn.setAttribute("aria-current", "true");
      } else {
        btn.removeAttribute("aria-current");
      }
    });
    const nav = state.jump;
    const btn = state.buttons[index];
    const navRect = nav.getBoundingClientRect();
    const btnRect = btn.getBoundingClientRect();
    if (nav.scrollHeight > nav.clientHeight + 1) {
      if (btnRect.top < navRect.top + 4) {
        nav.scrollTop -= navRect.top + 4 - btnRect.top;
      } else if (btnRect.bottom > navRect.bottom - 4) {
        nav.scrollTop += btnRect.bottom - navRect.bottom + 4;
      }
    }
    if (nav.scrollWidth > nav.clientWidth + 1) {
      if (btnRect.left < navRect.left + 4) {
        nav.scrollLeft -= navRect.left + 4 - btnRect.left;
      } else if (btnRect.right > navRect.right - 4) {
        nav.scrollLeft += btnRect.right - navRect.right + 4;
      }
    }
  }
  function updateSectionJump() {
    for (const panel of document.querySelectorAll("[data-stage-panel]")) {
      if (panel.hidden) {
        continue;
      }
      const state = sectionJumpState.get(panel);
      if (!state || !state.headings.length) {
        continue;
      }
      const nav = document.querySelector(".stage-tabs");
      const offset = (nav ? nav.offsetHeight : 0) + 18;
      let activeIndex = 0;
      for (let index = 0; index < state.headings.length; index += 1) {
        if (state.headings[index].getBoundingClientRect().top <= offset) {
          activeIndex = index;
        }
      }
      const atBottom = window.innerHeight + window.scrollY >=
        document.documentElement.scrollHeight - 4;
      if (atBottom) {
        activeIndex = state.headings.length - 1;
      }
      setSectionJumpActive(panel, activeIndex);
    }
  }
  let sectionJumpFrame = 0;
  function requestSectionJumpUpdate() {
    if (sectionJumpFrame) {
      return;
    }
    sectionJumpFrame = window.requestAnimationFrame(() => {
      sectionJumpFrame = 0;
      updateSectionJump();
    });
  }
  window.addEventListener("scroll", requestSectionJumpUpdate, { passive: true });
  window.addEventListener("resize", requestSectionJumpUpdate);
  function ensureSectionJump(panel) {
    if (!panel || panel.querySelector(".section-jump")) {
      return;
    }
    const headings = [...panel.querySelectorAll(".section > h2")].filter((h2) => {
      let node = h2.parentElement;
      while (node && node !== panel) {
        if (node.hasAttribute("data-task-panel") && node.hidden) {
          return false;
        }
        node = node.parentElement;
      }
      return true;
    });
    if (headings.length < 3) {
      return;
    }
    const jump = document.createElement("div");
    jump.className = "section-jump";
    jump.setAttribute("role", "navigation");
    jump.setAttribute("aria-label", "Section navigation");
    const nav = document.querySelector(".stage-tabs");
    const jumpButtons = [];
    const activate = (index) => setSectionJumpActive(panel, index);
    for (const h2 of headings) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "section-jump-btn";
      btn.dataset.en = h2.dataset.en || h2.textContent || "";
      btn.dataset.zh = h2.dataset.zh || h2.textContent || "";
      btn.textContent = lang === "en" ? btn.dataset.en : btn.dataset.zh;
      btn.addEventListener("click", () => {
        activate(jumpButtons.indexOf(btn));
        const offset = (nav ? nav.offsetHeight : 0) + 14;
        const top = h2.getBoundingClientRect().top + window.scrollY - offset;
        window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
      });
      jumpButtons.push(btn);
      jump.appendChild(btn);
    }
    panel.classList.add("has-section-jump");
    panel.prepend(jump);
    sectionJumpState.set(panel, { jump, headings, buttons: jumpButtons });
    if (jumpButtons.length) {
      activate(0);
    }
  }
  const backToTopBtn = document.createElement("button");
  backToTopBtn.id = "back-to-top";
  backToTopBtn.type = "button";
  backToTopBtn.className = "back-to-top";
  backToTopBtn.hidden = true;
  backToTopBtn.textContent = "↑";
  backToTopBtn.setAttribute("aria-label", uiText("Back to top", "返回顶部"));
  backToTopBtn.setAttribute("title", uiText("Back to top", "返回顶部"));
  backToTopBtn.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  document.body.appendChild(backToTopBtn);
  window.addEventListener("scroll", () => {
    backToTopBtn.hidden = window.scrollY < 360;
  }, { passive: true });
  function applyAccess() {
    const user = currentUser();
    const allowed = new Set(user ? userPermissions(user) : []);
    for (const tab of tabs) {
      const permitted = Boolean(user) && allowed.has(tab.dataset.stageTab);
      tab.hidden = !permitted;
      tab.disabled = !permitted;
    }
    for (const sep of separators) {
      let before = false;
      let after = false;
      let node = sep.previousElementSibling;
      while (node) {
        if (node.hasAttribute("data-stage-tab") && !node.hidden) {
          before = true;
          break;
        }
        node = node.previousElementSibling;
      }
      node = sep.nextElementSibling;
      while (node) {
        if (node.hasAttribute("data-stage-tab") && !node.hidden) {
          after = true;
          break;
        }
        node = node.nextElementSibling;
      }
      sep.hidden = !(before && after);
    }
    if (!user) {
      for (const panel of panels) {
        panel.hidden = true;
      }
    } else {
      const current = tabs.find(tab => tab.classList.contains("active") && !tab.hidden);
      const target = current || visibleTabs()[0];
      if (target) {
        showStage(target.dataset.stageTab, { reveal: !current });
      } else {
        for (const panel of panels) {
          panel.hidden = true;
        }
      }
    }
    renderAccount();
    renderPeople();
    filterAnnotationPlatforms();
  }
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => showStage(tab.dataset.stageTab, { reveal: true }));
    tab.addEventListener("keydown", (event) => {
      const visible = visibleTabs();
      const index = visible.indexOf(tab);
      if (index < 0) {
        return;
      }
      let next = null;
      if (event.key === "ArrowRight") {
        next = (index + 1) % visible.length;
      } else if (event.key === "ArrowLeft") {
        next = (index - 1 + visible.length) % visible.length;
      } else if (event.key === "Home") {
        next = 0;
      } else if (event.key === "End") {
        next = visible.length - 1;
      }
      if (next === null) {
        return;
      }
      event.preventDefault();
      showStage(visible[next].dataset.stageTab, { reveal: true });
      visible[next].focus();
    });
  });
  for (const btn of document.querySelectorAll("[data-stage-jump]")) {
    btn.addEventListener("click", () => {
      showStage(btn.dataset.stageJump || "", { reveal: true });
    });
  }
  loadLanguage();
  loadTheme();
  applyTheme();
  loadCustomTasks();
  loadTask();
  applyTask();
  loadRoleOverrides();
  loadPermissionOverrides();
  loadStatusOverrides();
  loadCurrentUser();
  if (tabs.length) {
    const requested = window.location.hash.slice(1);
    const initial = tabs.some(tab => tab.dataset.stageTab === requested)
      ? requested
      : tabs[0].dataset.stageTab;
    showStage(initial);
  }
  applyAccess();
  for (const select of document.querySelectorAll("[data-user-role]")) {
    select.addEventListener("change", () => {
      const user = users.find((item) => item.id === select.dataset.userRole);
      if (!user || !roles[select.value]) {
        return;
      }
      user.role = select.value;
      user.permission_overrides = null;
      saveRoleOverrides();
      savePermissionOverrides();
      applyAccess();
    });
  }
  for (const select of document.querySelectorAll("[data-user-status]")) {
    select.addEventListener("change", () => {
      const user = users.find((item) => item.id === select.dataset.userStatus);
      if (!user || !["enabled", "disabled"].includes(select.value)) {
        return;
      }
      user.status = select.value;
      saveStatusOverrides();
    });
  }
  for (const checkbox of document.querySelectorAll("[data-user-permission]")) {
    checkbox.addEventListener("change", () => {
      const user = users.find((item) => item.id === checkbox.dataset.userPermission);
      if (!user) {
        return;
      }
      const allowed = new Set(userPermissions(user));
      if (checkbox.checked) {
        allowed.add(checkbox.value);
      } else {
        allowed.delete(checkbox.value);
      }
      user.permission_overrides = allTabKeys().filter((key) => allowed.has(key));
      savePermissionOverrides();
      applyAccess();
    });
  }
  for (const browser of datasetBrowsers) {
    for (const select of browser.querySelectorAll("[data-dataset-filter]")) {
      select.addEventListener("change", () => filterDataset(browser));
    }
    const searchInput = browser.querySelector("[data-dataset-search]");
    if (searchInput) {
      searchInput.addEventListener("input", () => filterDataset(browser));
    }
    const reset = browser.querySelector("[data-dataset-reset]");
    if (reset) {
      reset.addEventListener("click", () => {
        for (const select of browser.querySelectorAll("[data-dataset-filter]")) {
          select.value = "";
        }
        if (searchInput) {
          searchInput.value = "";
        }
        filterDataset(browser);
      });
    }
  }
  function loadAnnotationState() {
    try {
      return JSON.parse(localStorage.getItem(annotationStateKey) || "{}");
    } catch (error) {
      return {};
    }
  }
  function saveAnnotationState(state) {
    try {
      localStorage.setItem(annotationStateKey, JSON.stringify(state));
    } catch (error) {
      return;
    }
  }
  function applyAnnotationDecision(taskId, verdict, note) {
    const state = loadAnnotationState();
    state[taskId] = { verdict: verdict, note: note || "" };
    saveAnnotationState(state);
    const row = document.querySelector('[data-annotation-task="' + taskId + '"]');
    if (row) {
      const statusCell = row.querySelector("[data-annotation-status-cell]");
      if (statusCell) {
        if (verdict === "approved") {
          statusCell.innerHTML = '<span class="pass" data-en="approved" data-zh="已通过">' + uiText("approved", "已通过") + "</span>";
        } else {
          statusCell.innerHTML = '<span class="fail" data-en="needs fix" data-zh="需修正">' + uiText("needs fix", "需修正") + "</span>";
        }
      }
    }
    const dialog = document.querySelector('[data-annotation-dialog="' + taskId + '"]');
    if (dialog) {
      const statusEl = dialog.querySelector("[data-annotation-dialog-status]");
      if (statusEl) {
        statusEl.textContent = verdict === "approved"
          ? uiText("Approved", "已通过")
          : uiText("Needs fix", "需修正");
      }
    }
  }
  function visibleAnnotationIds(platform) {
    if (!platform) {
      return [];
    }
    return [...platform.querySelectorAll("[data-annotation-task]")]
      .filter((row) => !row.hidden)
      .map((row) => row.dataset.annotationTask || "");
  }
  function openAnnotationDialog(taskId) {
    const dialog = document.querySelector('[data-annotation-dialog="' + taskId + '"]');
    if (!dialog || typeof dialog.showModal !== "function") {
      return;
    }
    const state = loadAnnotationState();
    const saved = state[taskId];
    const noteEl = dialog.querySelector("[data-annotation-note]");
    if (noteEl && saved && typeof saved.note === "string") {
      noteEl.value = saved.note;
    }
    if (!dialog.open) {
      dialog.showModal();
    }
    const platform = dialog.closest("[data-annotation-platform]");
    const ids = visibleAnnotationIds(platform);
    const idx = ids.indexOf(taskId);
    const prevBtn = dialog.querySelector("[data-annotation-prev]");
    const nextBtn = dialog.querySelector("[data-annotation-next]");
    if (prevBtn) {
      prevBtn.disabled = idx <= 0;
    }
    if (nextBtn) {
      nextBtn.disabled = idx < 0 || idx >= ids.length - 1;
    }
  }
  function stepAnnotationDialog(dialog, delta) {
    const platform = dialog.closest("[data-annotation-platform]");
    const ids = visibleAnnotationIds(platform);
    const idx = ids.indexOf(dialog.dataset.annotationDialog || "");
    const targetId = ids[idx + delta];
    if (!targetId) {
      return false;
    }
    dialog.close();
    openAnnotationDialog(targetId);
    return true;
  }
  for (const row of document.querySelectorAll("[data-annotation-task]")) {
    row.addEventListener("click", () => {
      const sel = window.getSelection ? window.getSelection().toString() : "";
      if (sel) {
        return;
      }
      openAnnotationDialog(row.dataset.annotationTask || "");
    });
  }
  for (const dialog of document.querySelectorAll("[data-annotation-dialog]")) {
    const taskId = dialog.dataset.annotationDialog || "";
    const close = dialog.querySelector("[data-annotation-close]");
    if (close) {
      close.addEventListener("click", () => dialog.close());
    }
    const prevBtn = dialog.querySelector("[data-annotation-prev]");
    if (prevBtn) {
      prevBtn.addEventListener("click", () => stepAnnotationDialog(dialog, -1));
    }
    const nextBtn = dialog.querySelector("[data-annotation-next]");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => stepAnnotationDialog(dialog, 1));
    }
    const approveBtn = dialog.querySelector("[data-annotation-approve]");
    if (approveBtn) {
      approveBtn.addEventListener("click", () => {
        const noteEl = dialog.querySelector("[data-annotation-note]");
        applyAnnotationDecision(taskId, "approved", noteEl ? noteEl.value : "");
        showToast(uiText("Annotation approved", "已审核通过"));
      });
    }
    const approveNextBtn = dialog.querySelector("[data-annotation-approve-next]");
    if (approveNextBtn) {
      approveNextBtn.addEventListener("click", () => {
        const noteEl = dialog.querySelector("[data-annotation-note]");
        applyAnnotationDecision(taskId, "approved", noteEl ? noteEl.value : "");
        showToast(uiText("Approved, moving to next", "已通过，进入下一条"));
        if (!stepAnnotationDialog(dialog, 1)) {
          dialog.close();
        }
      });
    }
    const rejectBtn = dialog.querySelector("[data-annotation-reject]");
    if (rejectBtn) {
      rejectBtn.addEventListener("click", () => {
        const noteEl = dialog.querySelector("[data-annotation-note]");
        applyAnnotationDecision(taskId, "needs_fix", noteEl ? noteEl.value : "");
        showToast(uiText("Marked as needs fix", "已退回重标"));
      });
    }
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) {
        dialog.close();
      }
    });
  }
  const savedAnnotations = loadAnnotationState();
  for (const [savedId, savedItem] of Object.entries(savedAnnotations)) {
    if (savedItem && savedItem.verdict) {
      applyAnnotationDecision(savedId, savedItem.verdict, savedItem.note || "");
    }
  }
  for (const platform of annotationPlatforms) {
    for (const select of platform.querySelectorAll("[data-annotation-select]")) {
      select.addEventListener("change", () => filterAnnotationPlatform(platform));
    }
    const reset = platform.querySelector("[data-annotation-reset]");
    if (reset) {
      reset.addEventListener("click", () => {
        for (const select of platform.querySelectorAll("[data-annotation-select]")) {
          select.value = "";
        }
        filterAnnotationPlatform(platform);
      });
    }
  }
  function openSampleDialog(sampleId) {
    const dialog = document.querySelector('[data-dataset-dialog="' + sampleId + '"]');
    if (dialog && typeof dialog.showModal === "function") {
      if (!dialog.open) {
        dialog.showModal();
      }
      updateDialogNavState(dialog);
    }
  }
  function visibleSampleIds(browser) {
    if (!browser) {
      return [];
    }
    return [...browser.querySelectorAll("[data-dataset-row]")]
      .filter((row) => !row.hidden)
      .map((row) => row.dataset.datasetRow || "");
  }
  function updateDialogNavState(dialog) {
    const browser = dialog.closest("[data-dataset-browser]");
    const ids = visibleSampleIds(browser);
    const idx = ids.indexOf(dialog.dataset.datasetDialog || "");
    const prevBtn = dialog.querySelector("[data-dataset-prev]");
    const nextBtn = dialog.querySelector("[data-dataset-next]");
    if (prevBtn) {
      prevBtn.disabled = idx <= 0;
    }
    if (nextBtn) {
      nextBtn.disabled = idx < 0 || idx >= ids.length - 1;
    }
  }
  function stepSampleDialog(dialog, delta) {
    const browser = dialog.closest("[data-dataset-browser]");
    const ids = visibleSampleIds(browser);
    const idx = ids.indexOf(dialog.dataset.datasetDialog || "");
    const targetId = ids[idx + delta];
    if (!targetId) {
      return;
    }
    dialog.close();
    openSampleDialog(targetId);
  }
  for (const row of document.querySelectorAll("[data-dataset-row]")) {
    row.addEventListener("click", () => {
      const sel = window.getSelection ? window.getSelection().toString() : "";
      if (sel) {
        return;
      }
      openSampleDialog(row.dataset.datasetRow || "");
    });
  }
  for (const dialog of document.querySelectorAll("[data-dataset-dialog]")) {
    const close = dialog.querySelector("[data-dataset-close]");
    if (close) {
      close.addEventListener("click", () => dialog.close());
    }
    const prevBtn = dialog.querySelector("[data-dataset-prev]");
    if (prevBtn) {
      prevBtn.addEventListener("click", () => stepSampleDialog(dialog, -1));
    }
    const nextBtn = dialog.querySelector("[data-dataset-next]");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => stepSampleDialog(dialog, 1));
    }
    const copyBtn = dialog.querySelector("[data-dataset-copy]");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        const record = { sample_id: dialog.dataset.datasetDialog || "" };
        for (const tr of dialog.querySelectorAll("tr")) {
          const th = tr.querySelector("th");
          const td = tr.querySelector("td");
          if (th && td) {
            record[th.textContent.trim()] = td.textContent.trim();
          }
        }
        let label;
        try {
          await navigator.clipboard.writeText(JSON.stringify(record, null, 2));
          label = lang === "en" ? "Copied" : "已复制";
          showToast(uiText("Copied sample JSON", "已复制样本 JSON"));
        } catch (error) {
          label = lang === "en" ? "Copy failed" : "复制失败";
        }
        copyBtn.textContent = label;
        setTimeout(() => {
          copyBtn.textContent = lang === "en" ? copyBtn.dataset.en || "" : copyBtn.dataset.zh || "";
        }, 1200);
      });
    }
    dialog.addEventListener("keydown", (event) => {
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        stepSampleDialog(dialog, -1);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        stepSampleDialog(dialog, 1);
      }
    });
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) {
        dialog.close();
      }
    });
  }
  function detailRowsFor(row) {
    const table = row.closest("table");
    return table ? [...table.querySelectorAll("[data-detail-row]")] : [row];
  }
  function detailItemsFor(row) {
    try {
      const items = JSON.parse(row.dataset.detailJson || "[]");
      return Array.isArray(items) ? items : [];
    } catch (error) {
      return [];
    }
  }
  function updateDetailNav(row) {
    if (!rowDetailDialog) {
      return;
    }
    const rows = detailRowsFor(row);
    const index = rows.indexOf(row);
    const prevBtn = rowDetailDialog.querySelector("[data-row-detail-prev]");
    const nextBtn = rowDetailDialog.querySelector("[data-row-detail-next]");
    if (prevBtn) {
      prevBtn.disabled = index <= 0;
    }
    if (nextBtn) {
      nextBtn.disabled = index < 0 || index >= rows.length - 1;
    }
  }
  function renderDetailBody(row) {
    const body = document.getElementById("row-detail-body");
    const title = document.getElementById("row-detail-title");
    if (!body || !title) {
      return;
    }
    title.textContent = row.dataset.detailTitle || "";
    const table = document.createElement("table");
    const items = detailItemsFor(row);
    for (const item of items) {
      const tr = document.createElement("tr");
      const th = document.createElement("th");
      th.textContent =
        lang === "en"
          ? item.label_en || item.label_zh || ""
          : item.label_zh || item.label_en || "";
      const td = document.createElement("td");
      const value = String(item.value ?? "");
      if (item.code || value.length > 80 || value.includes("\\n")) {
        const pre = document.createElement("pre");
        pre.className = "detail-value";
        pre.textContent = value;
        td.appendChild(pre);
      } else {
        td.textContent = value;
      }
      tr.append(th, td);
      table.appendChild(tr);
    }
    body.replaceChildren(table);
    updateDetailNav(row);
  }
  function openDetailRow(row) {
    if (!row || !rowDetailDialog || typeof rowDetailDialog.showModal !== "function") {
      return;
    }
    activeDetailRow = row;
    renderDetailBody(row);
    if (!rowDetailDialog.open) {
      rowDetailDialog.showModal();
    }
  }
  function stepDetailRow(delta) {
    if (!activeDetailRow) {
      return;
    }
    const rows = detailRowsFor(activeDetailRow);
    const target = rows[rows.indexOf(activeDetailRow) + delta];
    if (target) {
      openDetailRow(target);
    }
  }
  document.addEventListener("click", (event) => {
    const target = event.target instanceof Element ? event.target : null;
    const row = target ? target.closest("[data-detail-row]") : null;
    if (!row) {
      return;
    }
    const selection = window.getSelection ? window.getSelection().toString() : "";
    if (selection) {
      return;
    }
    openDetailRow(row);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") {
      return;
    }
    const target = event.target instanceof Element ? event.target : null;
    const row = target ? target.closest("[data-detail-row]") : null;
    if (!row || target.closest("button, a, input, select, textarea")) {
      return;
    }
    event.preventDefault();
    openDetailRow(row);
  });
  if (rowDetailDialog) {
    const close = rowDetailDialog.querySelector("[data-row-detail-close]");
    if (close) {
      close.addEventListener("click", () => rowDetailDialog.close());
    }
    const prevBtn = rowDetailDialog.querySelector("[data-row-detail-prev]");
    if (prevBtn) {
      prevBtn.addEventListener("click", () => stepDetailRow(-1));
    }
    const nextBtn = rowDetailDialog.querySelector("[data-row-detail-next]");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => stepDetailRow(1));
    }
    const copyBtn = rowDetailDialog.querySelector("[data-row-detail-copy]");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        const record = {
          title: activeDetailRow ? activeDetailRow.dataset.detailTitle || "" : "",
          fields: {},
        };
        for (const item of activeDetailRow ? detailItemsFor(activeDetailRow) : []) {
          record.fields[item.label_en || item.label_zh || ""] = item.value ?? "";
        }
        let label;
        try {
          await navigator.clipboard.writeText(JSON.stringify(record, null, 2));
          label = lang === "en" ? "Copied" : "已复制";
          showToast(uiText("Copied row JSON", "已复制条目 JSON"));
        } catch (error) {
          label = lang === "en" ? "Copy failed" : "复制失败";
        }
        copyBtn.textContent = label;
        setTimeout(() => {
          copyBtn.textContent = lang === "en" ? copyBtn.dataset.en || "" : copyBtn.dataset.zh || "";
        }, 1200);
      });
    }
    rowDetailDialog.addEventListener("keydown", (event) => {
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        stepDetailRow(-1);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        stepDetailRow(1);
      }
    });
    rowDetailDialog.addEventListener("click", (event) => {
      if (event.target === rowDetailDialog) {
        rowDetailDialog.close();
      }
    });
  }
  const form = document.getElementById("feedback-form");
  if (form) {
    const endpoint = form.dataset.feedbackEndpoint;
    const queueKey = form.dataset.feedbackQueueKey || "feedbackQueue";
    const queue = () => {
      try {
        return JSON.parse(localStorage.getItem(queueKey) || "[]");
      } catch (error) {
        return [];
      }
    };
    const saveQueue = (items) => {
      try {
        localStorage.setItem(queueKey, JSON.stringify(items));
      } catch (error) {
        setFeedbackStatus("failed", "", "fail");
      }
    };
    const fieldValue = (name) => {
      const field = form.elements.namedItem(name);
      if (!field) {
        return "";
      }
      if (field.type === "checkbox") {
        return field.checked;
      }
      return String(field.value || "").trim();
    };
    const buildPayload = () => ({
      feedback_id: "fb-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8),
      submitted_at: new Date().toISOString(),
      source: "dashboard",
      category: fieldValue("category"),
      severity: fieldValue("severity"),
      stage: fieldValue("stage"),
      scenario: fieldValue("scenario"),
      language: fieldValue("language") || lang,
      task_id: fieldValue("task_id"),
      gate: fieldValue("gate"),
      flow: fieldValue("flow"),
      trace_ref: fieldValue("trace_ref"),
      summary: fieldValue("summary"),
      details: fieldValue("details"),
      expected: fieldValue("expected"),
      include_in_augmentation: Boolean(fieldValue("include_in_augmentation")),
    });
    const postFeedback = async (payload) => {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) {
        throw new Error("feedback collector returned " + response.status);
      }
      return response.json();
    };
    const queuePanel = form.querySelector("[data-feedback-queue-panel]");
    const queueCount = form.querySelector("[data-feedback-queue-count]");
    const renderFeedbackQueue = () => {
      if (!queuePanel || !queueCount) {
        return;
      }
      const items = queue();
      queuePanel.hidden = items.length === 0;
      if (items.length > 0) {
        queueCount.dataset.en = items.length + " offline feedback item(s) queued locally";
        queueCount.dataset.zh = "本地离线队列中有 " + items.length + " 条待发送反馈";
        queueCount.textContent = lang === "en" ? queueCount.dataset.en : queueCount.dataset.zh;
      }
    };
    const saveQueueAndRender = (items) => {
      saveQueue(items);
      renderFeedbackQueue();
    };
    const flushQueue = async () => {
      const items = queue();
      if (!items.length) {
        renderFeedbackQueue();
        return;
      }
      const remaining = [];
      let delivered = 0;
      for (const item of items) {
        try {
          await postFeedback(item);
          delivered += 1;
        } catch (error) {
          remaining.push(item);
        }
      }
      saveQueueAndRender(remaining);
      if (delivered && !remaining.length) {
        setFeedbackStatus("retried", "", "ok");
      } else if (remaining.length) {
        setFeedbackStatus("queued", "", "warn");
      }
    };
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!form.reportValidity()) {
        return;
      }
      const payload = buildPayload();
      try {
        const result = await postFeedback(payload);
        setFeedbackStatus("submitted", result.feedback_id || payload.feedback_id, "ok");
        form.reset();
        renderFeedbackQueue();
      } catch (error) {
        const items = queue();
        items.push(payload);
        saveQueueAndRender(items);
        setFeedbackStatus("queued", "", "warn");
      }
    });
    const retryBtn = form.querySelector("[data-feedback-retry]");
    if (retryBtn) {
      retryBtn.addEventListener("click", () => { flushQueue(); });
    }
    const exportQueueBtn = form.querySelector("[data-feedback-export-queue]");
    if (exportQueueBtn) {
      exportQueueBtn.addEventListener("click", () => {
        const items = queue();
        if (!items.length) {
          return;
        }
        const jsonl = items.map((item) => JSON.stringify(item)).join("\\n") + "\\n";
        const blob = new Blob([jsonl], { type: "application/jsonl" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = "queued-feedback-" + Date.now() + ".jsonl";
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        URL.revokeObjectURL(url);
      });
    }
    const clearQueueBtn = form.querySelector("[data-feedback-clear-queue]");
    if (clearQueueBtn) {
      clearQueueBtn.addEventListener("click", () => {
        saveQueueAndRender([]);
        setFeedbackStatus("", "", "");
      });
    }
    const download = document.querySelector("[data-feedback-download]");
    if (download) {
      download.addEventListener("click", () => {
        if (!form.reportValidity()) {
          setFeedbackStatus("invalid", "", "fail");
          return;
        }
        const payload = buildPayload();
        const blob = new Blob([JSON.stringify(payload) + "\\n"], { type: "application/jsonl" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = payload.feedback_id + ".jsonl";
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        URL.revokeObjectURL(url);
      });
    }
    flushQueue();
    renderFeedbackQueue();
    if (queue().length) {
      setFeedbackStatus("queued", "", "warn");
    }
  }
  for (const docsRoot of document.querySelectorAll("[data-docs-root]")) {
    const navButtons = [...docsRoot.querySelectorAll("[data-doc-target]")];
    const docPanels = [...docsRoot.querySelectorAll("[data-doc-panel]")];
    if (!navButtons.length || !docPanels.length) {
      continue;
    }
    const showDoc = (slug, options = {}) => {
      const target = docPanels.find(panel => panel.dataset.docPanel === slug);
      if (!target) {
        return;
      }
      for (const btn of navButtons) {
        const active = btn.dataset.docTarget === slug;
        btn.classList.toggle("active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      }
      for (const panel of docPanels) {
        panel.hidden = panel !== target;
      }
      if (options.reveal) {
        const top = docsRoot.getBoundingClientRect().top + window.scrollY - 64;
        window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
      }
    };
    for (const btn of navButtons) {
      btn.addEventListener("click", () => showDoc(btn.dataset.docTarget));
    }
    docsRoot.addEventListener("click", (event) => {
      const target = event.target instanceof Element ? event.target : null;
      const link = target ? target.closest("[data-doc-link]") : null;
      if (!link || !docsRoot.contains(link)) {
        return;
      }
      event.preventDefault();
      showDoc(link.dataset.docLink, { reveal: true });
    });
    const initial = navButtons.find(btn => btn.classList.contains("active")) || navButtons[0];
    showDoc(initial.dataset.docTarget);
  }
  function mermaidLines(label) {
    return String(label || "")
      .split(/<br\\s*\\/?>/i)
      .map((line) => line.trim())
      .filter((line) => line.length);
  }
  function parseMermaid(source) {
    const nodes = new Map();
    const groups = new Map();
    const groupOrder = [];
    const edges = [];
    const stack = [];
    let direction = "TB";
    const ensureNode = (raw) => {
      const token = String(raw || "").trim().replace(/;$/, "");
      if (!token) {
        return null;
      }
      const match = token.match(
        /^([A-Za-z_][A-Za-z0-9_\\-]*)\\s*(?:\\[\\s*"([\\s\\S]*)"\\s*\\]|\\[\\s*([^\\]]*?)\\s*\\]|\\(\\s*"([\\s\\S]*)"\\s*\\))?$/
      );
      if (!match) {
        return null;
      }
      const id = match[1];
      const label = match[2] ?? match[3] ?? match[4];
      if (label === undefined && !nodes.has(id) && groups.has(id)) {
        return "group:" + id;
      }
      let node = nodes.get(id);
      const group = stack.length ? stack[stack.length - 1] : null;
      if (!node) {
        node = { id, label: label || id, group };
        nodes.set(id, node);
      } else if (label) {
        node.label = label;
      }
      if (node.group && groups.has(node.group)) {
        const members = groups.get(node.group).members;
        if (!members.includes(id)) {
          members.push(id);
        }
      }
      return id;
    };
    for (const rawLine of String(source || "").split(/\\r?\\n/)) {
      const line = rawLine.trim();
      if (!line || line.startsWith("%%")) {
        continue;
      }
      const head = line.match(/^(?:flowchart|graph)\\s+(TB|TD|BT|RL|LR)\\b/i);
      if (head) {
        direction = head[1].toUpperCase();
        continue;
      }
      const sub = line.match(
        /^subgraph\\s+([A-Za-z_][A-Za-z0-9_\\-]*)(?:\\s*\\[\\s*"(.*)"\\s*\\])?/i
      );
      if (sub) {
        const id = sub[1];
        if (!groups.has(id)) {
          groups.set(id, { id, label: sub[2] || id, members: [] });
          groupOrder.push(id);
        }
        stack.push(id);
        continue;
      }
      if (/^end$/i.test(line)) {
        stack.pop();
        continue;
      }
      const arrowRe = /(?:-->|-\\.->|==>|---)(?:\\|"([^"]*)"\\||\\|([^|]*)\\|)?/g;
      const matches = [...line.matchAll(arrowRe)];
      if (!matches.length) {
        ensureNode(line);
        continue;
      }
      const segments = [];
      let cursor = 0;
      for (const match of matches) {
        segments.push(line.slice(cursor, match.index));
        cursor = match.index + match[0].length;
      }
      segments.push(line.slice(cursor));
      const ids = segments.map((segment) => ensureNode(segment));
      for (let index = 0; index < matches.length; index += 1) {
        if (!ids[index] || !ids[index + 1]) {
          continue;
        }
        const arrow = matches[index][0];
        edges.push({
          from: ids[index],
          to: ids[index + 1],
          label: matches[index][1] ?? matches[index][2] ?? "",
          dashed: arrow.startsWith("-."),
        });
      }
    }
    const groupList = groupOrder
      .map((id) => groups.get(id))
      .filter((group) => group.members.length);
    return { direction, nodes, edges, groups: groupList };
  }
  function assignMermaidLayers(ids, edges) {
    const allowed = new Set(ids);
    const adjacency = new Map(ids.map((id) => [id, []]));
    for (const edge of edges) {
      if (!allowed.has(edge.from) || !allowed.has(edge.to) || edge.from === edge.to) {
        continue;
      }
      adjacency.get(edge.from).push(edge);
    }
    const state = new Map();
    const dagEdges = [];
    const visit = (id) => {
      state.set(id, 1);
      for (const edge of adjacency.get(id) || []) {
        const targetState = state.get(edge.to) || 0;
        if (targetState === 1) {
          continue;
        }
        dagEdges.push(edge);
        if (targetState === 0) {
          visit(edge.to);
        }
      }
      state.set(id, 2);
    };
    for (const id of ids) {
      if (!state.get(id)) {
        visit(id);
      }
    }
    const incoming = new Map(ids.map((id) => [id, []]));
    const outgoing = new Map(ids.map((id) => [id, []]));
    for (const edge of dagEdges) {
      incoming.get(edge.to).push(edge.from);
      outgoing.get(edge.from).push(edge.to);
    }
    const layers = new Map(ids.map((id) => [id, 0]));
    const remaining = new Map(ids.map((id) => [id, incoming.get(id).length]));
    const queue = ids.filter((id) => remaining.get(id) === 0);
    let head = 0;
    while (head < queue.length) {
      const id = queue[head++];
      for (const next of outgoing.get(id)) {
        layers.set(next, Math.max(layers.get(next), layers.get(id) + 1));
        remaining.set(next, remaining.get(next) - 1);
        if (remaining.get(next) === 0) {
          queue.push(next);
        }
      }
    }
    return layers;
  }
  function layoutMermaidLayers(ids, edges, sizes, direction) {
    const layers = assignMermaidLayers(ids, edges);
    const buckets = [];
    for (const id of ids) {
      const index = layers.get(id) || 0;
      if (!buckets[index]) {
        buckets[index] = [];
      }
      buckets[index].push(id);
    }
    const gapAlong = 64;
    const gapAcross = 28;
    const positions = new Map();
    const horizontal = direction === "LR" || direction === "RL";
    if (horizontal) {
      const columns = [];
      let cursor = 0;
      let maxHeight = 0;
      for (const bucket of buckets) {
        if (!bucket || !bucket.length) {
          continue;
        }
        const layerWidth = Math.max(...bucket.map((id) => sizes.get(id).w));
        const totalHeight =
          bucket.reduce((sum, id) => sum + sizes.get(id).h, 0) +
          gapAcross * (bucket.length - 1);
        columns.push({ bucket, x: cursor, layerWidth, totalHeight });
        maxHeight = Math.max(maxHeight, totalHeight);
        cursor += layerWidth + gapAlong;
      }
      for (const column of columns) {
        let y = (maxHeight - column.totalHeight) / 2;
        for (const id of column.bucket) {
          const size = sizes.get(id);
          positions.set(id, {
            x: column.x + (column.layerWidth - size.w) / 2,
            y,
          });
          y += size.h + gapAcross;
        }
      }
      return { positions, width: Math.max(0, cursor - gapAlong), height: maxHeight };
    }
    const rows = [];
    let cursor = 0;
    let maxWidth = 0;
    for (const bucket of buckets) {
      if (!bucket || !bucket.length) {
        continue;
      }
      const layerHeight = Math.max(...bucket.map((id) => sizes.get(id).h));
      const totalWidth =
        bucket.reduce((sum, id) => sum + sizes.get(id).w, 0) +
        gapAcross * (bucket.length - 1);
      rows.push({ bucket, y: cursor, layerHeight, totalWidth });
      maxWidth = Math.max(maxWidth, totalWidth);
      cursor += layerHeight + gapAlong;
    }
    for (const row of rows) {
      let x = (maxWidth - row.totalWidth) / 2;
      for (const id of row.bucket) {
        const size = sizes.get(id);
        positions.set(id, {
          x,
          y: row.y + (row.layerHeight - size.h) / 2,
        });
        x += size.w + gapAcross;
      }
    }
    return { positions, width: maxWidth, height: Math.max(0, cursor - gapAlong) };
  }
  function routeMermaidEdge(from, to, direction) {
    const horizontal = direction === "LR" || direction === "RL";
    const fromCx = from.x + from.w / 2;
    const fromCy = from.y + from.h / 2;
    const toCx = to.x + to.w / 2;
    const toCy = to.y + to.h / 2;
    const backward = horizontal ? toCx < fromCx - 4 : toCy < fromCy - 4;
    let p0;
    let p1;
    let p2;
    let p3;
    if (backward) {
      if (horizontal) {
        const bottom = Math.max(from.y + from.h, to.y + to.h) + 44;
        p0 = { x: fromCx, y: from.y + from.h };
        p1 = { x: fromCx, y: bottom };
        p2 = { x: toCx, y: bottom };
        p3 = { x: toCx, y: to.y + to.h };
      } else {
        const right = Math.max(from.x + from.w, to.x + to.w) + 44;
        p0 = { x: from.x + from.w, y: fromCy };
        p1 = { x: right, y: fromCy };
        p2 = { x: right, y: toCy };
        p3 = { x: to.x + to.w, y: toCy };
      }
    } else if (horizontal) {
      if (Math.abs(toCx - fromCx) < 20) {
        const below = toCy >= fromCy;
        const start = below ? from.y + from.h : from.y;
        const end = below ? to.y : to.y + to.h;
        const control = Math.max(26, Math.abs(end - start) * 0.45);
        p0 = { x: fromCx, y: start };
        p1 = { x: fromCx, y: start + (below ? 1 : -1) * control };
        p2 = { x: toCx, y: end - (below ? 1 : -1) * control };
        p3 = { x: toCx, y: end };
      } else {
        const right = toCx >= fromCx;
        const start = right ? from.x + from.w : from.x;
        const end = right ? to.x : to.x + to.w;
        const control = Math.max(26, Math.abs(end - start) * 0.45);
        p0 = { x: start, y: fromCy };
        p1 = { x: start + (right ? 1 : -1) * control, y: fromCy };
        p2 = { x: end - (right ? 1 : -1) * control, y: toCy };
        p3 = { x: end, y: toCy };
      }
    } else if (Math.abs(toCy - fromCy) < 20) {
      const right = toCx >= fromCx;
      const start = right ? from.x + from.w : from.x;
      const end = right ? to.x : to.x + to.w;
      const control = Math.max(26, Math.abs(end - start) * 0.45);
      p0 = { x: start, y: fromCy };
      p1 = { x: start + (right ? 1 : -1) * control, y: fromCy };
      p2 = { x: end - (right ? 1 : -1) * control, y: toCy };
      p3 = { x: end, y: toCy };
    } else {
      const below = toCy >= fromCy;
      const start = below ? from.y + from.h : from.y;
      const end = below ? to.y : to.y + to.h;
      const control = Math.max(26, Math.abs(end - start) * 0.45);
      p0 = { x: fromCx, y: start };
      p1 = { x: fromCx, y: start + (below ? 1 : -1) * control };
      p2 = { x: toCx, y: end - (below ? 1 : -1) * control };
      p3 = { x: toCx, y: end };
    }
    return {
      kind: "cubic",
      p0,
      p1,
      p2,
      p3,
      d: "M " + p0.x + " " + p0.y + " C " + p1.x + " " + p1.y + ", " + p2.x + " " + p2.y + ", " + p3.x + " " + p3.y,
    };
  }
  function mermaidCubicPoint(route, ratio) {
    const t = Math.max(0, Math.min(1, ratio));
    const u = 1 - t;
    const a = u * u * u;
    const b = 3 * u * u * t;
    const c = 3 * u * t * t;
    const d = t * t * t;
    return {
      x: a * route.p0.x + b * route.p1.x + c * route.p2.x + d * route.p3.x,
      y: a * route.p0.y + b * route.p1.y + c * route.p2.y + d * route.p3.y,
    };
  }
  function mermaidSegmentPoint(points, ratio) {
    const lengths = [];
    let total = 0;
    for (let index = 1; index < points.length; index += 1) {
      const length = Math.hypot(
        points[index].x - points[index - 1].x,
        points[index].y - points[index - 1].y
      );
      lengths.push(length);
      total += length;
    }
    if (!total) {
      return { x: points[0].x, y: points[0].y, tx: 1, ty: 0 };
    }
    let distance = Math.max(0, Math.min(1, ratio)) * total;
    for (let index = 0; index < lengths.length; index += 1) {
      const start = points[index];
      const end = points[index + 1];
      if (distance <= lengths[index] || index === lengths.length - 1) {
        const local = lengths[index] ? distance / lengths[index] : 0;
        return {
          x: start.x + (end.x - start.x) * local,
          y: start.y + (end.y - start.y) * local,
          tx: end.x - start.x,
          ty: end.y - start.y,
        };
      }
      distance -= lengths[index];
    }
    return { x: points[points.length - 1].x, y: points[points.length - 1].y, tx: 1, ty: 0 };
  }
  function mermaidRouteSample(route, ratio) {
    if (route.kind === "cubic") {
      const t = Math.max(0, Math.min(1, ratio));
      const point = mermaidCubicPoint(route, t);
      const u = 1 - t;
      return {
        x: point.x,
        y: point.y,
        tx:
          3 * u * u * (route.p1.x - route.p0.x) +
          6 * u * t * (route.p2.x - route.p1.x) +
          3 * t * t * (route.p3.x - route.p2.x),
        ty:
          3 * u * u * (route.p1.y - route.p0.y) +
          6 * u * t * (route.p2.y - route.p1.y) +
          3 * t * t * (route.p3.y - route.p2.y),
      };
    }
    return mermaidSegmentPoint(route.points, ratio);
  }
  function mermaidRouteHits(route, boxes, margin) {
    for (let step = 1; step < 28; step += 1) {
      const point = mermaidRouteSample(route, step / 28);
      for (const box of boxes) {
        if (
          point.x > box.x - margin &&
          point.x < box.x + box.w + margin &&
          point.y > box.y - margin &&
          point.y < box.y + box.h + margin
        ) {
          return true;
        }
      }
    }
    return false;
  }
  function mermaidCompactPoints(points) {
    const filtered = [];
    for (const point of points) {
      const last = filtered[filtered.length - 1];
      if (!last || Math.abs(last.x - point.x) > 0.5 || Math.abs(last.y - point.y) > 0.5) {
        filtered.push({ x: point.x, y: point.y });
      }
    }
    const result = [];
    for (const point of filtered) {
      while (result.length >= 2) {
        const a = result[result.length - 2];
        const b = result[result.length - 1];
        const sameX =
          Math.abs(a.x - b.x) < 0.5 &&
          Math.abs(b.x - point.x) < 0.5 &&
          (b.y - a.y) * (point.y - b.y) >= 0;
        const sameY =
          Math.abs(a.y - b.y) < 0.5 &&
          Math.abs(b.y - point.y) < 0.5 &&
          (b.x - a.x) * (point.x - b.x) >= 0;
        if (sameX || sameY) {
          result.pop();
        } else {
          break;
        }
      }
      result.push(point);
    }
    return result;
  }
  function mermaidPolylineD(points) {
    return points
      .map((point, index) => (index ? "L " : "M ") + point.x + " " + point.y)
      .join(" ");
  }
  function mermaidOrthogonalRoute(from, to, direction, obstacles, stageWidth, stageHeight) {
    const horizontal = direction === "LR" || direction === "RL";
    const fromCx = from.x + from.w / 2;
    const fromCy = from.y + from.h / 2;
    const toCx = to.x + to.w / 2;
    const toCy = to.y + to.h / 2;
    let start;
    let startOut;
    let end;
    let endOut;
    if (horizontal) {
      const right = toCx >= fromCx;
      start = { x: right ? from.x + from.w : from.x, y: fromCy };
      end = { x: right ? to.x : to.x + to.w, y: toCy };
      startOut = { x: start.x + (right ? 1 : -1) * 14, y: start.y };
      endOut = { x: end.x - (right ? 1 : -1) * 14, y: end.y };
    } else {
      const below = toCy >= fromCy;
      start = { x: fromCx, y: below ? from.y + from.h : from.y };
      end = { x: toCx, y: below ? to.y : to.y + to.h };
      startOut = { x: start.x, y: start.y + (below ? 1 : -1) * 14 };
      endOut = { x: end.x, y: end.y - (below ? 1 : -1) * 14 };
    }
    const inset = 6;
    const clearance = 9;
    const xs = [inset, stageWidth - inset, start.x, startOut.x, end.x, endOut.x];
    const ys = [inset, stageHeight - inset, start.y, startOut.y, end.y, endOut.y];
    for (const box of obstacles) {
      xs.push(box.x - clearance, box.x + box.w + clearance);
      ys.push(box.y - clearance, box.y + box.h + clearance);
    }
    const uniqueSorted = (values, low, high) => {
      const sorted = values
        .filter((value) => value >= low && value <= high)
        .sort((a, b) => a - b);
      const result = [];
      for (const value of sorted) {
        if (!result.length || Math.abs(value - result[result.length - 1]) > 0.5) {
          result.push(value);
        }
      }
      return result;
    };
    const xLines = uniqueSorted(xs, inset, stageWidth - inset);
    const yLines = uniqueSorted(ys, inset, stageHeight - inset);
    if (!xLines.length || !yLines.length) {
      return null;
    }
    const nx = xLines.length;
    const ny = yLines.length;
    const findLine = (lines, value) => {
      let best = 0;
      let bestDiff = Infinity;
      for (let index = 0; index < lines.length; index += 1) {
        const diff = Math.abs(lines[index] - value);
        if (diff < bestDiff) {
          bestDiff = diff;
          best = index;
        }
      }
      return best;
    };
    const startIx = findLine(xLines, startOut.x);
    const startIy = findLine(yLines, startOut.y);
    const endIx = findLine(xLines, endOut.x);
    const endIy = findLine(yLines, endOut.y);
    const segmentBlocked = (ax, ay, bx, by) => {
      const minX = Math.min(ax, bx);
      const maxX = Math.max(ax, bx);
      const minY = Math.min(ay, by);
      const maxY = Math.max(ay, by);
      for (const box of obstacles) {
        if (
          maxX > box.x - clearance + 0.5 &&
          minX < box.x + box.w + clearance - 0.5 &&
          maxY > box.y - clearance + 0.5 &&
          minY < box.y + box.h + clearance - 0.5
        ) {
          return true;
        }
      }
      return false;
    };
    const moves = [
      { ix: 1, iy: 0, dir: 0 },
      { ix: -1, iy: 0, dir: 1 },
      { ix: 0, iy: 1, dir: 2 },
      { ix: 0, iy: -1, dir: 3 },
    ];
    const heap = [];
    const push = (item) => {
      heap.push(item);
      let index = heap.length - 1;
      while (index > 0) {
        const parent = (index - 1) >> 1;
        if (heap[parent].f <= item.f) {
          break;
        }
        heap[index] = heap[parent];
        index = parent;
      }
      heap[index] = item;
    };
    const pop = () => {
      const top = heap[0];
      const last = heap.pop();
      if (heap.length && last) {
        let index = 0;
        heap[0] = last;
        while (true) {
          const left = index * 2 + 1;
          const right = left + 1;
          let smallest = index;
          if (left < heap.length && heap[left].f < heap[smallest].f) {
            smallest = left;
          }
          if (right < heap.length && heap[right].f < heap[smallest].f) {
            smallest = right;
          }
          if (smallest === index) {
            break;
          }
          const temp = heap[smallest];
          heap[smallest] = heap[index];
          heap[index] = temp;
          index = smallest;
        }
      }
      return top;
    };
    const stateKey = (ix, iy, dir) => (iy * nx + ix) * 5 + (dir + 1);
    const startKey = stateKey(startIx, startIy, -1);
    const gScores = new Map();
    const cameFrom = new Map();
    const closed = new Set();
    gScores.set(startKey, 0);
    push({
      key: startKey,
      ix: startIx,
      iy: startIy,
      dir: -1,
      f: Math.abs(xLines[startIx] - xLines[endIx]) + Math.abs(yLines[startIy] - yLines[endIy]),
    });
    let endKey = -1;
    while (heap.length) {
      const current = pop();
      if (closed.has(current.key)) {
        continue;
      }
      closed.add(current.key);
      if (current.ix === endIx && current.iy === endIy) {
        endKey = current.key;
        break;
      }
      const currentG = gScores.get(current.key) || 0;
      for (const move of moves) {
        const nextIx = current.ix + move.ix;
        const nextIy = current.iy + move.iy;
        if (nextIx < 0 || nextIx >= nx || nextIy < 0 || nextIy >= ny) {
          continue;
        }
        const ax = xLines[current.ix];
        const ay = yLines[current.iy];
        const bx = xLines[nextIx];
        const by = yLines[nextIy];
        if (segmentBlocked(ax, ay, bx, by)) {
          continue;
        }
        const key = stateKey(nextIx, nextIy, move.dir);
        if (closed.has(key)) {
          continue;
        }
        const turn = current.dir === -1 || current.dir === move.dir ? 0 : 0.3;
        const nextG = currentG + Math.hypot(bx - ax, by - ay) + turn;
        if (nextG >= (gScores.get(key) ?? Infinity)) {
          continue;
        }
        gScores.set(key, nextG);
        cameFrom.set(key, current.key);
        const heuristic = Math.abs(bx - xLines[endIx]) + Math.abs(by - yLines[endIy]);
        push({
          key,
          ix: nextIx,
          iy: nextIy,
          dir: move.dir,
          f: nextG + heuristic,
        });
      }
    }
    if (endKey === -1) {
      return null;
    }
    const gridPath = [];
    let cursor = endKey;
    while (cursor !== startKey && cursor !== undefined) {
      const cell = Math.floor(cursor / 5);
      const ix = cell % nx;
      const iy = Math.floor(cell / nx);
      gridPath.push({ x: xLines[ix], y: yLines[iy] });
      cursor = cameFrom.get(cursor);
    }
    gridPath.push({ x: xLines[startIx], y: yLines[startIy] });
    gridPath.reverse();
    const points = mermaidCompactPoints([start, ...gridPath, end]);
    return { kind: "polyline", points, d: mermaidPolylineD(points) };
  }
  function mermaidPlaceLabel(route, width, height, nodeBoxes, placedBoxes, stageWidth, stageHeight) {
    const fractions = [0.5, 0.42, 0.58, 0.34, 0.66, 0.27, 0.73, 0.2, 0.8, 0.14, 0.86];
    const offsets = [0, height / 2 + 5, -(height / 2 + 5), height + 8, -(height + 8)];
    const candidates = [];
    for (const ratio of fractions) {
      const sample = mermaidRouteSample(route, ratio);
      const length = Math.hypot(sample.tx, sample.ty) || 1;
      const nx = -sample.ty / length;
      const ny = sample.tx / length;
      for (const offset of offsets) {
        candidates.push({ x: sample.x + nx * offset, y: sample.y + ny * offset });
      }
    }
    const overlapScore = (candidate) => {
      const rect = {
        x: candidate.x - width / 2,
        y: candidate.y - height / 2,
        w: width,
        h: height,
      };
      let score = 0;
      if (
        rect.x < 4 ||
        rect.y < 4 ||
        rect.x + rect.w > stageWidth - 4 ||
        rect.y + rect.h > stageHeight - 4
      ) {
        score += 100;
      }
      for (const box of nodeBoxes) {
        if (
          rect.x < box.x + box.w + 3 &&
          rect.x + rect.w > box.x - 3 &&
          rect.y < box.y + box.h + 3 &&
          rect.y + rect.h > box.y - 3
        ) {
          score += 10;
        }
      }
      for (const box of placedBoxes) {
        if (
          rect.x < box.x + box.w + 4 &&
          rect.x + rect.w > box.x - 4 &&
          rect.y < box.y + box.h + 4 &&
          rect.y + rect.h > box.y - 4
        ) {
          score += 20;
        }
      }
      return score;
    };
    let best = candidates[0];
    let bestScore = overlapScore(best);
    if (bestScore > 0) {
      for (const candidate of candidates) {
        const score = overlapScore(candidate);
        if (score < bestScore) {
          best = candidate;
          bestScore = score;
          if (!score) {
            break;
          }
        }
      }
    }
    return best;
  }
  function renderMermaid(container) {
    const sourceEl = container.querySelector(".mermaid-source");
    const source = sourceEl ? sourceEl.textContent || "" : "";
    const parsed = parseMermaid(source);
    if (!parsed.nodes.size) {
      return;
    }
    const { direction, nodes, edges, groups } = parsed;
    const measureContext = document.createElement("canvas").getContext("2d");
    if (measureContext) {
      measureContext.font = "12px ui-sans-serif, system-ui, sans-serif";
    }
    const labelWidth = (text) => {
      const maxWidth = 230;
      if (!measureContext) {
        return Math.min(maxWidth, text.length * 7 + 14);
      }
      measureContext.font = "10.5px ui-sans-serif, system-ui, sans-serif";
      const measured = Math.ceil(measureContext.measureText(text).width) + 14;
      measureContext.font = "12px ui-sans-serif, system-ui, sans-serif";
      return Math.min(maxWidth, measured);
    };
    const sizes = new Map();
    for (const node of nodes.values()) {
      const lines = mermaidLines(node.label || node.id);
      let textWidth = 0;
      for (const line of lines) {
        textWidth = Math.max(
          textWidth,
          measureContext ? measureContext.measureText(line).width : line.length * 7.5
        );
      }
      sizes.set(node.id, {
        w: Math.max(92, Math.min(360, Math.ceil(textWidth + 28))),
        h: Math.max(38, lines.length * 16 + 20),
      });
    }
    const macros = new Map();
    const macroOrder = [];
    const macroForNode = new Map();
    for (const group of groups) {
      const members = group.members.filter((id) => nodes.has(id));
      if (!members.length) {
        continue;
      }
      const internalEdges = edges.filter(
        (edge) => members.includes(edge.from) && members.includes(edge.to)
      );
      const inner = layoutMermaidLayers(members, internalEdges, sizes, direction);
      const pad = 18;
      const titleHeight = 30;
      const macro = {
        key: `group:${group.id}`,
        group,
        members,
        inner,
        w: Math.max(inner.width + pad * 2, 150),
        h: inner.height + titleHeight + pad,
        pad,
        titleHeight,
      };
      macros.set(macro.key, macro);
      macroOrder.push(macro.key);
      macroForNode.set(macro.key, macro.key);
      for (const id of members) {
        macroForNode.set(id, macro.key);
      }
    }
    for (const id of nodes.keys()) {
      if (macroForNode.has(id)) {
        continue;
      }
      const size = sizes.get(id);
      const key = `node:${id}`;
      macros.set(key, { key, node: id, w: size.w, h: size.h });
      macroOrder.push(key);
      macroForNode.set(id, key);
    }
    const macroEdges = [];
    for (const edge of edges) {
      const from = macroForNode.get(edge.from);
      const to = macroForNode.get(edge.to);
      if (from && to && from !== to) {
        macroEdges.push({ from, to });
      }
    }
    const macroSizes = new Map(
      macroOrder.map((key) => {
        const macro = macros.get(key);
        return [key, { w: macro.w, h: macro.h }];
      })
    );
    const macroLayout = layoutMermaidLayers(macroOrder, macroEdges, macroSizes, direction);
    const padding = 22;
    const positions = new Map();
    const groupBoxes = new Map();
    for (const key of macroOrder) {
      const macro = macros.get(key);
      const base = macroLayout.positions.get(key) || { x: 0, y: 0 };
      const mx = base.x + padding;
      const my = base.y + padding;
      if (macro.group) {
        groupBoxes.set(macro.group.id, {
          x: mx,
          y: my,
          w: macro.w,
          h: macro.h,
          label: macro.group.label,
        });
        positions.set(macro.key, { x: mx, y: my, w: macro.w, h: macro.h });
        for (const id of macro.members) {
          const inner = macro.inner.positions.get(id) || { x: 0, y: 0 };
          const size = sizes.get(id);
          positions.set(id, {
            x: mx + macro.pad + inner.x,
            y: my + macro.titleHeight + inner.y,
            w: size.w,
            h: size.h,
          });
        }
      } else {
        const size = sizes.get(macro.node);
        positions.set(macro.node, { x: mx, y: my, w: size.w, h: size.h });
      }
    }
    let maxX = 0;
    let maxY = 0;
    for (const pos of positions.values()) {
      maxX = Math.max(maxX, pos.x + pos.w);
      maxY = Math.max(maxY, pos.y + pos.h);
    }
    for (const box of groupBoxes.values()) {
      maxX = Math.max(maxX, box.x + box.w);
      maxY = Math.max(maxY, box.y + box.h);
    }
    const stageWidth = Math.ceil(maxX + padding + 92);
    const stageHeight = Math.ceil(maxY + padding + 46);
    const nodeBoxes = [];
    for (const node of nodes.values()) {
      const pos = positions.get(node.id);
      if (pos) {
        nodeBoxes.push({ id: node.id, x: pos.x, y: pos.y, w: pos.w, h: pos.h });
      }
    }
    const stage = document.createElement("div");
    stage.className = "mermaid-stage";
    stage.style.width = `${stageWidth}px`;
    stage.style.height = `${stageHeight}px`;
    for (const box of groupBoxes.values()) {
      const el = document.createElement("div");
      el.className = "mermaid-group";
      el.style.left = `${box.x}px`;
      el.style.top = `${box.y}px`;
      el.style.width = `${box.w}px`;
      el.style.height = `${box.h}px`;
      const label = document.createElement("div");
      label.className = "mermaid-group-label";
      label.textContent = box.label;
      el.appendChild(label);
      stage.appendChild(el);
    }
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("class", "mermaid-edges");
    svg.setAttribute("width", String(stageWidth));
    svg.setAttribute("height", String(stageHeight));
    svg.setAttribute("viewBox", `0 0 ${stageWidth} ${stageHeight}`);
    const markerId = `mermaid-arrow-${(mermaidCounter += 1)}`;
    const defs = document.createElementNS(svgNS, "defs");
    defs.innerHTML =
      `<marker id="${markerId}" viewBox="0 0 10 10" refX="8.5" refY="5" ` +
      'markerWidth="7" markerHeight="7" orient="auto-start-reverse">' +
      '<path d="M0 0 L10 5 L0 10 z" class="mermaid-arrow"></path></marker>';
    svg.appendChild(defs);
    const pendingLabels = [];
    for (const edge of edges) {
      const from = positions.get(edge.from);
      const to = positions.get(edge.to);
      if (!from || !to) {
        continue;
      }
      const obstacles = nodeBoxes.filter(
        (box) => box.id !== edge.from && box.id !== edge.to
      );
      let route = routeMermaidEdge(from, to, direction);
      if (mermaidRouteHits(route, obstacles, 6)) {
        const detour = mermaidOrthogonalRoute(
          from,
          to,
          direction,
          obstacles,
          stageWidth,
          stageHeight
        );
        if (detour) {
          route = detour;
        }
      }
      const path = document.createElementNS(svgNS, "path");
      path.setAttribute("d", route.d);
      path.setAttribute("class", `mermaid-edge${edge.dashed ? " dashed" : ""}`);
      path.setAttribute("marker-end", `url(#${markerId})`);
      svg.appendChild(path);
      if (edge.label) {
        pendingLabels.push({ label: edge.label, route });
      }
    }
    stage.insertBefore(svg, stage.firstChild);
    for (const node of nodes.values()) {
      const pos = positions.get(node.id);
      if (!pos) {
        continue;
      }
      const el = document.createElement("div");
      el.className = "mermaid-node";
      el.style.left = `${pos.x}px`;
      el.style.top = `${pos.y}px`;
      el.style.width = `${pos.w}px`;
      el.style.height = `${pos.h}px`;
      const text = document.createElement("span");
      mermaidLines(node.label || node.id).forEach((line, index) => {
        if (index) {
          text.appendChild(document.createElement("br"));
        }
        text.appendChild(document.createTextNode(line));
      });
      el.appendChild(text);
      stage.appendChild(el);
    }
    const placedLabelBoxes = [];
    const labelHeight = 22;
    for (const item of pendingLabels) {
      const width = labelWidth(item.label);
      const position = mermaidPlaceLabel(
        item.route,
        width,
        labelHeight,
        nodeBoxes,
        placedLabelBoxes,
        stageWidth,
        stageHeight
      );
      const label = document.createElement("div");
      label.className = "mermaid-edge-label";
      label.textContent = item.label;
      label.style.left = `${position.x}px`;
      label.style.top = `${position.y}px`;
      stage.appendChild(label);
      placedLabelBoxes.push({
        x: position.x - width / 2,
        y: position.y - labelHeight / 2,
        w: width,
        h: labelHeight,
      });
    }
    for (const stale of container.querySelectorAll(".mermaid-stage")) {
      stale.remove();
    }
    container.appendChild(stage);
  }
  function initInstructionSpecManager() {
    const manager = document.querySelector("[data-spec-manager]");
    if (!manager) {
      return;
    }
    const editor = manager.querySelector(".spec-editor");
    const status = manager.querySelector("[data-spec-status]");
    if (!editor) {
      return;
    }
    const storageKey = manager.dataset.specStorageKey || "instruction-spec";
    const defaultSpec = editor.value;
    const setStatus = (message) => {
      if (status) {
        status.textContent = message;
      }
    };
    try {
      const saved = localStorage.getItem(storageKey);
      if (saved) {
        editor.value = saved;
        setStatus(uiText("Loaded saved local spec draft.", "已加载本地保存的规范草稿。"));
      }
    } catch (error) {
      // localStorage may be unavailable in file:// contexts
    }
    manager.addEventListener("click", async (event) => {
      const target = event.target instanceof Element ? event.target.closest("[data-spec-action]") : null;
      if (!target || !manager.contains(target)) {
        return;
      }
      const action = target.dataset.specAction;
      if (action === "save") {
        try {
          localStorage.setItem(storageKey, editor.value);
          setStatus(uiText("Saved local spec draft.", "已保存本地规范草稿。"));
          showToast(uiText("Saved instruction spec draft", "已保存指令规范草稿"));
        } catch (error) {
          setStatus(uiText("Could not save local spec draft.", "无法保存本地规范草稿。"));
        }
      } else if (action === "restore") {
        editor.value = defaultSpec;
        try {
          localStorage.removeItem(storageKey);
        } catch (error) {
          // restore the in-page value even when localStorage is unavailable
        }
        setStatus(uiText("Restored repository spec.", "已恢复仓库规范。"));
        showToast(uiText("Restored default instruction spec", "已恢复默认指令规范"));
      } else if (action === "copy") {
        try {
          await navigator.clipboard.writeText(editor.value);
          showToast(uiText("Copied instruction spec", "已复制指令规范"));
        } catch (error) {
          setStatus(uiText("Copy failed.", "复制失败。"));
        }
      } else if (action === "download") {
        const blob = new Blob([editor.value], { type: "text/markdown;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = "instruction-spec.md";
        anchor.click();
        URL.revokeObjectURL(url);
        setStatus(uiText("Downloaded instruction-spec.md.", "已下载 instruction-spec.md。"));
      }
    });
    editor.addEventListener("input", () => {
      setStatus(uiText("Unsaved local draft.", "本地草稿未保存。"));
    });
  }
  initInstructionSpecManager();
  for (const diagram of document.querySelectorAll("[data-mermaid]")) {
    renderMermaid(diagram);
  }
  applyLanguage();
})();
"""

PALETTE = ("#0969da", "#1a7f37", "#bf8700", "#cf222e", "#8250df", "#1b7c83")


def esc(value: object) -> str:
    return html.escape(str(value))


def bi(tag: str, en: str, zh: str, attrs: str = "") -> str:
    space = f" {attrs}" if attrs else ""
    return f'<{tag}{space} data-en="{esc(en)}" data-zh="{esc(zh)}">{esc(en)}</{tag}>'


def status_badge(status: str) -> str:
    key = status.lower()
    if key in {"pass", "ok"}:
        return '<span class="pass" data-en="pass" data-zh="通过">pass</span>'
    if key == "healthy":
        return '<span class="pass" data-en="healthy" data-zh="健康">healthy</span>'
    if key == "inactive":
        return '<span class="muted" data-en="inactive" data-zh="未触发">inactive</span>'
    if key == "closed":
        return '<span class="pass" data-en="closed" data-zh="已关闭">closed</span>'
    if key == "completed":
        return '<span class="pass" data-en="completed" data-zh="已完成">completed</span>'
    if key == "active":
        return '<span class="pass" data-en="active" data-zh="在岗">active</span>'
    if key == "promoted":
        return '<span class="pass" data-en="promoted" data-zh="已晋升">promoted</span>'
    if key in {"canary", "candidate"}:
        return (
            f'<span class="warn" data-en="{esc(key)}" '
            f'data-zh="{"金丝雀" if key == "canary" else "候选"}">{esc(key)}</span>'
        )
    if key in {"kept", "smoke"}:
        return (
            f'<span class="pill" data-en="{esc(key)}" '
            f'data-zh="{"保留" if key == "kept" else "smoke"}">{esc(key)}</span>'
        )
    if key == "superseded":
        return '<span class="muted" data-en="superseded" data-zh="已替换">superseded</span>'
    if key in {"in_progress", "running"}:
        return '<span class="pill" data-en="in progress" data-zh="进行中">in progress</span>'
    if key == "not_started":
        return '<span class="warn" data-en="not started" data-zh="未开始">not started</span>'
    if key == "needs_fix":
        return '<span class="fail" data-en="needs fix" data-zh="需修正">needs fix</span>'
    if key in {"warn", "warning", "pending"}:
        return '<span class="warn" data-en="warn" data-zh="警告">warn</span>'
    if key in {"fail", "bad", "error", "critical", "firing"}:
        return '<span class="fail" data-en="fail" data-zh="失败">fail</span>'
    return f'<span class="muted">{esc(status)}</span>'


def badge(ok: bool) -> str:
    return status_badge("pass" if ok else "fail")


def button(label_en: str, label_zh: str, attrs: str) -> str:
    return (
        f'<button class="btn" type="button" {attrs} '
        f'data-en="{esc(label_en)}" data-zh="{esc(label_zh)}">{esc(label_en)}</button>'
    )


def link(label_en: str, label_zh: str, href: str, attrs: str = "") -> str:
    extra = f" {attrs}" if attrs else ""
    return (
        f'<a class="btn" href="{esc(href)}" target="_blank"{extra} '
        f'data-en="{esc(label_en)}" data-zh="{esc(label_zh)}">{esc(label_en)}</a>'
    )


def kpi_grid(kpis: list[dict]) -> str:
    cards = []
    for kpi in kpis:
        status = str(kpi.get("status", "info"))
        label = bi("div", str(kpi["label_en"]), str(kpi["label_zh"]), 'class="kpi-label"')
        unit = f'<span class="kpi-unit">{esc(kpi["unit"])}</span>' if kpi.get("unit") else ""
        sub = ""
        if kpi.get("sub_en") or kpi.get("sub_zh"):
            sub = bi(
                "div",
                str(kpi.get("sub_en", "")),
                str(kpi.get("sub_zh", "")),
                'class="kpi-sub"',
            )
        cards.append(
            f'<div class="kpi {esc(status)}">{label}'
            f'<div class="kpi-value">{esc(kpi["value"])}{unit}</div>{sub}</div>'
        )
    return '<div class="kpi-grid">\n' + "\n".join(cards) + "\n</div>"


def kv_table(
    rows: list[dict],
    value_header: tuple[str, str] = ("Value", "值"),
) -> str:
    body_rows = []
    for row in rows:
        missing = [key for key in ("label_en", "label_zh", "value") if key not in row]
        if missing:
            raise ValueError(f"kv_table row missing keys: {missing}")
        body_rows.append(
            f"<tr><td>{bi('span', str(row['label_en']), str(row['label_zh']))}</td>"
            f"<td>{esc(row['value'])}</td></tr>"
        )
    body = "\n".join(body_rows)
    return (
        '<div class="table-wrap">\n<table>\n'
        f"<tr><th>{bi('span', 'Metric', '指标')}</th>"
        f"<th>{bi('span', *value_header)}</th></tr>\n"
        f"{body}\n</table>\n</div>"
    )


def data_table(
    headers: list[tuple[str, str]],
    rows: list[list[str]],
    details: list[list[dict[str, str]]] | None = None,
    detail_titles: list[str] | None = None,
) -> str:
    head = "".join(f"<th>{bi('span', en, zh)}</th>" for en, zh in headers)
    body_parts = []
    for index, row in enumerate(rows):
        attrs = ""
        if details is not None:
            payload = details[index] if index < len(details) else []
            title = (
                detail_titles[index]
                if detail_titles is not None and index < len(detail_titles)
                else str(index + 1)
            )
            attrs = (
                ' class="detail-row" tabindex="0" role="button"'
                f' data-detail-row="{index}"'
                f' data-detail-title="{esc(title)}"'
                f' data-detail-json="{esc(json.dumps(payload, ensure_ascii=False))}"'
            )
        body_parts.append(f"<tr{attrs}>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>")
    body = "\n".join(body_parts)
    return f'<div class="table-wrap">\n<table>\n<tr>{head}</tr>\n{body}\n</table>\n</div>'


def _detail_items_from_row(columns: list[dict], row: dict) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    column_keys: set[str] = set()
    for column in columns:
        key = str(column["key"])
        column_keys.add(key)
        if column.get("format") == "bilingual":
            value = f"{row.get(f'{key}_en', '')} | {row.get(f'{key}_zh', '')}"
        else:
            value = row.get(key, "")
        items.append(
            {
                "label_en": str(column["label_en"]),
                "label_zh": str(column["label_zh"]),
                "value": str(value),
            }
        )
    for key, value in row.items():
        if key in column_keys or key.endswith(("_en", "_zh")):
            continue
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False, indent=2)
        items.append({"label_en": str(key), "label_zh": str(key), "value": str(value)})
    return items


def _detail_title_from_row(columns: list[dict], row: dict, index: int) -> str:
    if not columns:
        return f"#{index + 1}"
    first = columns[0]
    key = str(first["key"])
    if first.get("format") == "bilingual":
        value = row.get(f"{key}_en", "")
    else:
        value = row.get(key, "")
    text = str(value).strip()
    return text or f"#{index + 1}"


def _table_details(table: dict) -> tuple[list[list[dict[str, str]]], list[str]]:
    columns = list(table["columns"])
    details = []
    titles = []
    for index, raw_row in enumerate(table["rows"]):
        row = dict(raw_row)
        details.append(_detail_items_from_row(columns, row))
        titles.append(_detail_title_from_row(columns, row, index))
    return details, titles


def _format_table_cell(row: dict, column: dict) -> str:
    key = str(column["key"])
    cell_format = str(column.get("format", "text"))
    if cell_format == "bilingual":
        return bi("span", str(row[f"{key}_en"]), str(row[f"{key}_zh"]))
    if key not in row:
        raise ValueError(f"table row missing key {key!r}")
    value = row[key]
    if cell_format == "status":
        return status_badge(str(value))
    if cell_format == "code":
        return f"<code>{esc(value)}</code>"
    if cell_format == "pill":
        return f'<span class="pill">{esc(value)}</span>'
    return esc(value)


def _metric_number(value: object) -> float:
    text = str(value).replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return 0.0


def _funnel_bar_cell(value: object, peak: float, css_class: str) -> str:
    width = 0.0 if peak <= 0 else 160.0 * _metric_number(value) / peak
    classes = f"bar {css_class}".strip()
    return (
        f'<span class="funnel-bar"><span class="{classes}" '
        f'style="width:{width:.1f}px"></span>'
        f'<span class="num">{esc(value)}</span></span>'
    )


def funnel_table(table: dict, kept_key: str, dropped_key: str) -> str:
    columns = list(table["columns"])
    rows = [dict(row) for row in table["rows"]]
    peak = 0.0
    for row in rows:
        for key in (kept_key, dropped_key):
            peak = max(peak, _metric_number(row.get(key, 0)))
    headers = [(str(column["label_en"]), str(column["label_zh"])) for column in columns]
    body = []
    for row in rows:
        cells = []
        for column in columns:
            key = str(column["key"])
            if key == kept_key:
                cells.append(_funnel_bar_cell(row[key], peak, ""))
            elif key == dropped_key:
                cells.append(_funnel_bar_cell(row[key], peak, "drop"))
            else:
                cells.append(_format_table_cell(row, column))
        body.append(cells)
    details, titles = _table_details(table)
    return data_table(headers, body, details, titles)


def render_table(table: dict) -> str:
    columns = list(table["columns"])
    headers = [(str(column["label_en"]), str(column["label_zh"])) for column in columns]
    body = [[_format_table_cell(dict(row), column) for column in columns] for row in table["rows"]]
    details, titles = _table_details(table)
    return data_table(headers, body, details, titles)


def row_detail_dialog() -> str:
    return (
        '<dialog class="dataset-dialog row-detail-dialog" id="row-detail-dialog" '
        'aria-label="Row details">'
        '<div class="dataset-dialog-head">'
        '<h3><span id="row-detail-title"></span> | '
        '<span data-en="Row details" data-zh="条目详情">Row details</span></h3>'
        '<div class="dataset-dialog-actions">'
        '<button class="btn btn-sm" type="button" data-row-detail-prev '
        'data-en="Prev" data-zh="上一条">Prev</button>'
        '<button class="btn btn-sm" type="button" data-row-detail-next '
        'data-en="Next" data-zh="下一条">Next</button>'
        '<button class="btn btn-sm" type="button" data-row-detail-copy '
        'data-en="Copy JSON" data-zh="复制 JSON">Copy JSON</button>'
        '<button class="btn btn-sm" type="button" data-row-detail-close '
        'data-en="Close" data-zh="关闭">Close</button>'
        "</div></div>"
        '<div class="dataset-dialog-body" id="row-detail-body"></div></dialog>'
    )


def dashboard_header(title_en: str, title_zh: str, controls: str, github_url: str = "") -> str:
    repo_name = github_url.rstrip("/").rsplit("/", 1)[-1] if github_url else ""
    github_link = (
        f'<a class="header-github" href="{esc(github_url)}" target="_blank" '
        f'rel="noreferrer" aria-label="{esc(repo_name)} on GitHub">'
        '<svg class="github-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
        '<path d="M12 .7C5.7.7.7 5.7.7 12c0 5 3.3 9.2 7.8 10.7.6.1.8-.3.8-.6v-2.2'
        "c-3.2.7-3.9-1.4-3.9-1.4-.5-1.3-1.3-1.6-1.3-1.6-1.1-.7.1-.7.1-.7 1.2.1 "
        "1.8 1.2 1.8 1.2 1.1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.8-1.6-2.6-.3-5.3-1.3-5.3-5.8 "
        "0-1.3.5-2.3 1.2-3.2-.1-.3-.5-1.5.1-3.2 0 0 1-.3 3.3 1.2a11 11 0 0 1 6 0c2.3-1.5 "
        "3.3-1.2 3.3-1.2.6 1.7.2 2.9.1 3.2.8.9 1.2 1.9 1.2 3.2 0 4.5-2.7 5.5-5.3 5.8.4.4.8 "
        "1.1.8 2.2v3.3c0 .3.2.7.8.6 4.5-1.5 7.8-5.7 7.8-10.7C23.3 5.7 18.3.7 12 .7z"
        f'"></path></svg><span>{esc(repo_name)}</span></a>'
        if github_url
        else ""
    )
    return (
        '<header class="top"><div class="header-copy">'
        f"{bi('h1', title_en, title_zh)}{github_link}"
        f'</div><div class="header-controls">{controls}</div></header>'
    )


def section(
    title_en: str,
    title_zh: str,
    body: str,
    note_en: str = "",
    note_zh: str = "",
) -> str:
    note = ""
    if note_en or note_zh:
        note = bi("p", note_en, note_zh, 'class="section-note muted"')
    return f'<div class="section">{bi("h2", title_en, title_zh)}\n{note}\n{body}</div>'


def subsection(
    title_en: str,
    title_zh: str,
    body: str,
    note_en: str = "",
    note_zh: str = "",
) -> str:
    note = ""
    if note_en or note_zh:
        note = bi("p", note_en, note_zh, 'class="section-note muted"')
    return f'<div class="subsection">{bi("h3", title_en, title_zh)}\n{note}\n{body}</div>'


def action_bar(items: list[str]) -> str:
    return '<div class="actions">\n' + "\n".join(items) + "\n</div>"


def instruction_spec_manager(
    spec_text: str,
    source_path: str = "data/instruction-spec.md",
) -> str:
    return (
        '<div class="spec-manager" data-spec-manager '
        'data-spec-storage-key="rtl-instruction-spec">'
        f'<div class="file-source"><code>{esc(source_path)}</code></div>'
        + bi(
            "label",
            "Instruction spec editor",
            "指令规范编辑器",
            'class="muted" for="instruction-spec-editor"',
        )
        + f'<textarea id="instruction-spec-editor" class="spec-editor" '
        f'spellcheck="false">{esc(spec_text)}</textarea>'
        + action_bar(
            [
                button("save spec", "保存规范", 'data-spec-action="save"'),
                button("restore default", "恢复默认", 'data-spec-action="restore"'),
                button("copy spec", "复制规范", 'data-spec-action="copy"'),
                button("download spec", "下载规范", 'data-spec-action="download"'),
            ]
        )
        + bi(
            "p",
            f"Source: {source_path}",
            f"规范源文件：{source_path}",
            'class="muted" data-spec-status',
        )
        + "</div>"
    )


def _fmt_axis(value: float) -> str:
    magnitude = abs(value)
    if magnitude >= 1000:
        return f"{value / 1000:.1f}k"
    if magnitude >= 100:
        return f"{value:.0f}"
    if magnitude >= 10:
        return f"{value:.1f}"
    if magnitude >= 1:
        return f"{value:.2f}"
    if magnitude == 0:
        return "0"
    return f"{value:.3g}"


def sparkline(values: list[float], color: str = "#0969da") -> str:
    if not values:
        return ""
    width, height = 220, 34
    left, right, top, bottom = 2, 2, 4, 4
    low, high = min(values), max(values)
    span = (high - low) or 1.0
    count = max(1, len(values) - 1)
    points = []
    for index, value in enumerate(values):
        x = left + (width - left - right) * index / count
        y = top + (height - top - bottom) * (1 - (value - low) / span)
        points.append(f"{x:.1f},{y:.1f}")
    return (
        f'<svg viewBox="0 0 {width} {height}" preserveAspectRatio="none" '
        f'aria-hidden="true"><polyline fill="none" stroke="{color}" '
        f'stroke-width="2" points="{" ".join(points)}"/></svg>'
    )


def scalar_grid(scalars: list[dict]) -> str:
    cards = []
    for scalar in scalars:
        values = [float(value) for value in scalar.get("values", [])]
        meta = (
            f"min {esc(scalar.get('min', '-'))} | max {esc(scalar.get('max', '-'))} | "
            f"best {esc(scalar.get('best', '-'))}"
        )
        cards.append(
            f'<div class="scalar"><div class="scalar-tag">{esc(scalar["tag"])}</div>'
            f'<div class="scalar-value">{esc(scalar["last"])}'
            f'<span class="kpi-unit">{esc(scalar.get("unit", ""))}</span></div>'
            f'<div class="scalar-meta">{meta}</div>'
            f"{sparkline(values, str(scalar.get('color', '#0969da')))}</div>"
        )
    return '<div class="scalar-grid">\n' + "\n".join(cards) + "\n</div>"


def line_chart(
    title_en: str,
    title_zh: str,
    series: list[dict],
    unit: str = "",
    height: int = 175,
) -> str:
    width = 560
    left, right, top, bottom = 46, 12, 12, 24
    all_values = [float(value) for item in series for value in item.get("values", [])]
    if not all_values:
        return ""
    low, high = min(all_values), max(all_values)
    if low == high:
        low -= 1.0
        high += 1.0
    pad = (high - low) * 0.08
    low -= pad
    high += pad
    plot_w = width - left - right
    plot_h = height - top - bottom
    grid = []
    for tick in range(5):
        y = top + plot_h * tick / 4
        value = high - (high - low) * tick / 4
        grid.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" '
            f'stroke="#eaeef2" stroke-width="1"/>'
            f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end" '
            f'font-size="10" fill="#656d76">{_fmt_axis(value)}</text>'
        )
    lines = []
    legend = []
    for index, item in enumerate(series):
        values = [float(value) for value in item.get("values", [])]
        if not values:
            continue
        color = str(item.get("color", PALETTE[index % len(PALETTE)]))
        count = max(1, len(values) - 1)
        points = []
        point_dots = []
        series_label = str(item.get("label_en", "series"))
        for pos, value in enumerate(values):
            x = left + plot_w * pos / count
            y = top + plot_h * (1 - (value - low) / (high - low))
            points.append(f"{x:.1f},{y:.1f}")
            tip = f"{series_label}: {_fmt_axis(value)}{(' ' + unit) if unit else ''}"
            point_dots.append(
                f'<circle class="chart-point" cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{color}">'
                f"<title>{esc(tip)}</title></circle>"
            )
        lines.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{" ".join(points)}"/>'
        )
        lines.extend(point_dots)
        legend.append(
            f'<span class="legend-item"><span class="dot" style="background:{color}"></span>'
            f"{bi('span', str(item['label_en']), str(item['label_zh']))}</span>"
        )
    unit_text = esc(unit)
    x_labels = (
        f'<text x="{left}" y="{height - 6}" font-size="10" fill="#656d76">'
        f"{esc(series[0].get('x_start', 'start'))}</text>"
        f'<text x="{width - right}" y="{height - 6}" text-anchor="end" '
        f'font-size="10" fill="#656d76">{esc(series[0].get("x_end", "end"))}</text>'
    )
    return (
        f'<figure class="chart">'
        f"<figcaption>{bi('span', title_en, title_zh)}"
        f'<span class="legend">{"".join(legend)}</span></figcaption>'
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title_en)}">'
        f"{''.join(grid)}{''.join(lines)}{x_labels}"
        f'<text x="{left}" y="{top - 2}" font-size="10" fill="#656d76">{unit_text}</text>'
        f"</svg></figure>"
    )


def histogram_chart(
    title_en: str,
    title_zh: str,
    bins: list[dict],
    color: str = "#0969da",
) -> str:
    total = sum(int(item.get("count", 0)) for item in bins) or 1
    peak = max((int(item.get("count", 0)) for item in bins), default=0) or 1
    rows = []
    for item in bins:
        count = int(item.get("count", 0))
        width = 100.0 * count / peak
        share = 100.0 * count / total
        rows.append(
            f'<div class="hist-row"><span>{esc(item.get("label", ""))}</span>'
            f'<div class="hist-track"><div class="hist-fill" '
            f'style="width:{width:.1f}%;background:{color}"></div></div>'
            f'<span class="num">{count:,} | {share:.1f}%</span></div>'
        )
    return (
        f'<figure class="chart"><figcaption>{bi("span", title_en, title_zh)}'
        f'</figcaption><div class="hist">{"".join(rows)}</div></figure>'
    )


def chart_grid(charts: list[str]) -> str:
    return '<div class="chart-grid">\n' + "\n".join(charts) + "\n</div>"


def _dataset_cell(sample: dict, column: dict) -> str:
    key = str(column["key"])
    value = str(sample.get("cells", {}).get(key, ""))
    cell_format = str(column.get("format", "text"))
    if cell_format == "id":
        return (
            f'<button class="link-button" type="button" '
            f'data-dataset-open="{esc(sample["sample_id"])}">{esc(value)}</button>'
        )
    if cell_format == "pill":
        return f'<span class="pill">{esc(value)}</span>'
    if cell_format == "code":
        return f"<code>{esc(value)}</code>"
    return esc(value)


def annotation_platform(platform: dict) -> str:
    key = str(platform.get("key", "annotation"))
    roles = list(platform.get("roles", []))
    annotators = list(platform.get("annotators", []))
    tasks = list(platform.get("tasks", []))
    role_by_value = {str(role["value"]): role for role in roles}
    annotator_by_id = {str(annotator["id"]): annotator for annotator in annotators}

    annotator_options = [
        ('<option value="" data-en="All annotators" data-zh="全部标注人员">All annotators</option>')
    ]
    for annotator in annotators:
        annotator_id = str(annotator["id"])
        annotator_options.append(
            f'<option value="{esc(annotator_id)}" data-en="{esc(annotator["name_en"])}" '
            f'data-zh="{esc(annotator["name_zh"])}">{esc(annotator["name_en"])}</option>'
        )
    role_options = ['<option value="" data-en="All tracks" data-zh="全部分工">All tracks</option>']
    for role in roles:
        role_options.append(
            f'<option value="{esc(role["value"])}" data-en="{esc(role["label_en"])}" '
            f'data-zh="{esc(role["label_zh"])}">{esc(role["label_en"])}</option>'
        )
    annotator_label = bi(
        "label", "Annotator", "标注人员", f'for="annotation-filter-{esc(key)}-annotator"'
    )
    role_label = bi("label", "Track", "标注分工", f'for="annotation-filter-{esc(key)}-role"')
    filters = (
        '<div class="dataset-filters" role="group" aria-label="Annotation platform filters">'
        f'<div class="dataset-filter">{annotator_label}'
        f'<select id="annotation-filter-{esc(key)}-annotator" data-annotation-select="annotator">'
        f"{''.join(annotator_options)}</select></div>"
        f'<div class="dataset-filter">{role_label}'
        f'<select id="annotation-filter-{esc(key)}-role" data-annotation-select="role">'
        f"{''.join(role_options)}</select></div></div>"
    )

    member_rows = []
    for annotator in annotators:
        annotator_id = str(annotator["id"])
        role = role_by_value[str(annotator["role"])]
        member_rows.append(
            f'<tr class="annotation-member-row" data-annotation-member="{esc(annotator_id)}" '
            f'data-annotator="{esc(annotator_id)}" data-role="{esc(annotator["role"])}">'
            f"<td>{bi('span', str(annotator['name_en']), str(annotator['name_zh']))}</td>"
            f"<td>{bi('span', str(role['label_en']), str(role['label_zh']))}</td>"
            f'<td class="num">{esc(annotator["assigned"])}</td>'
            f'<td class="num">{esc(annotator["completed"])}</td>'
            f'<td class="num">{esc(annotator["completion"])}</td>'
            f'<td class="num">{esc(annotator["quality"])}</td>'
            f"<td>{status_badge(str(annotator['status']))}</td></tr>"
        )
    member_header = (
        f"<tr>{bi('th', 'Annotator', '标注人员')}{bi('th', 'Track', '标注分工')}"
        f"{bi('th', 'Assigned', '分配', 'class="num"')}{bi('th', 'Completed', '已完成', 'class="num"')}"
        f"{bi('th', 'Completion', '完成率', 'class="num"')}{bi('th', 'Quality', '质量', 'class="num"')}"
        f"{bi('th', 'Status', '状态')}</tr>"
    )
    roster_table = (
        '<div class="table-wrap">\n<table>\n'
        f"{member_header}\n{''.join(member_rows)}\n</table>\n</div>"
    )

    task_rows = []
    task_dialogs = []
    for task in tasks:
        task_id = str(task["task_id"])
        annotator_id = str(task["annotator"])
        annotator = annotator_by_id[annotator_id]
        role = role_by_value[str(annotator["role"])]
        task_rows.append(
            f'<tr class="annotation-task-row" data-annotation-task="{esc(task_id)}" '
            f'data-annotator="{esc(annotator_id)}" data-role="{esc(annotator["role"])}">'
            f'<td><button class="link-button" type="button" '
            f'data-annotation-open="{esc(task_id)}">{esc(task_id)}</button></td>'
            f"<td>{bi('span', str(task['batch_en']), str(task['batch_zh']))}</td>"
            f"<td>{bi('span', str(annotator['name_en']), str(annotator['name_zh']))}</td>"
            f"<td>{bi('span', str(role['label_en']), str(role['label_zh']))}</td>"
            f'<td class="num">{esc(task["progress"])}</td>'
            f"<td>{esc(task['reviewer'])}</td>"
            f"<td data-annotation-status-cell>{status_badge(str(task['status']))}</td></tr>"
        )
        pre_text = str(
            task.get("pre_annotation")
            or (
                f"Task: {task_id} | {task['batch_en']}\n"
                f"Track: {role['label_en']} | Progress: {task['progress']}\n"
                f"Model pre-annotation: ports/labels aligned, confidence 0.96, ready for human review."
            )
        )
        task_dialogs.append(
            f'<dialog class="annotation-dialog" data-annotation-dialog="{esc(task_id)}" '
            f'aria-label="{esc(task_id)}">'
            f'<div class="dataset-dialog-head"><h3>{esc(task_id)} | '
            f"{bi('span', 'Annotation review', '标注审核')}</h3>"
            f'<div class="dataset-dialog-actions">'
            f'<button class="btn btn-sm" type="button" data-annotation-prev '
            f'data-en="Prev" data-zh="上一条">Prev</button>'
            f'<button class="btn btn-sm" type="button" data-annotation-next '
            f'data-en="Next" data-zh="下一条">Next</button>'
            f'<button class="btn btn-sm" type="button" data-annotation-close '
            f'data-en="Close" data-zh="关闭">Close</button>'
            f"</div></div>"
            f'<div class="dataset-dialog-body">'
            f"<table>"
            f"<tr><th>{bi('span', 'Batch', '批次')}</th><td>{bi('span', str(task['batch_en']), str(task['batch_zh']))}</td></tr>"
            f"<tr><th>{bi('span', 'Annotator', '标注人员')}</th><td>{bi('span', str(annotator['name_en']), str(annotator['name_zh']))}</td></tr>"
            f"<tr><th>{bi('span', 'Track', '标注分工')}</th><td>{bi('span', str(role['label_en']), str(role['label_zh']))}</td></tr>"
            f"<tr><th>{bi('span', 'Reviewer', '审核人员')}</th><td>{esc(task['reviewer'])}</td></tr>"
            f"<tr><th>{bi('span', 'Status', '状态')}</th><td data-annotation-dialog-status>{status_badge(str(task['status']))}</td></tr>"
            f"</table>"
            f'<div class="annotation-heading">{bi("span", "Model pre-annotation", "模型预标注结果")}</div>'
            f'<pre class="annotation-pre">{esc(pre_text)}</pre>'
            f'<div class="annotation-heading">{bi("span", "Review note / correction", "审核批注 / 修正内容")}</div>'
            f'<textarea class="annotation-note-input" data-annotation-note '
            f'data-en-placeholder="Confirm pre-annotation or enter correction..." '
            f'data-zh-placeholder="确认预标注结果，或填写修正意见..."></textarea>'
            f'<div class="annotation-review-bar">'
            f'<button class="btn btn-approve" type="button" data-annotation-approve-next '
            f'data-en="Approve &amp; Next" data-zh="通过并下一条">Approve &amp; Next</button>'
            f'<button class="btn" type="button" data-annotation-approve '
            f'data-en="Approve" data-zh="通过">Approve</button>'
            f'<button class="btn btn-reject" type="button" data-annotation-reject '
            f'data-en="Needs fix" data-zh="退回重标">Needs fix</button>'
            f"</div></div></dialog>"
        )
    task_header = (
        f"<tr>{bi('th', 'Task', '任务')}{bi('th', 'Batch', '批次')}"
        f"{bi('th', 'Annotator', '标注人员')}{bi('th', 'Track', '标注分工')}"
        f"{bi('th', 'Progress', '进度', 'class="num"')}{bi('th', 'Reviewer', '审核人员')}"
        f"{bi('th', 'Status', '状态')}</tr>"
    )
    task_table = (
        f'<div class="table-wrap">\n<table>\n{task_header}\n{"".join(task_rows)}\n</table>\n</div>'
    )

    total = len(tasks)
    count = bi(
        "span",
        f"Showing {total} of {total} annotation tasks",
        f"显示 {total} 个标注任务中的 {total} 个",
        'class="dataset-count" data-annotation-count role="status"',
    )
    controls = (
        f'<div class="dataset-controls">{count}'
        f"{button('Reset annotation filters', '重置标注筛选', 'data-annotation-reset')}</div>"
    )
    empty = bi(
        "p",
        "No annotation tasks match the selected filters.",
        "没有符合当前筛选条件的标注任务。",
        'class="dataset-empty" data-annotation-empty hidden',
    )
    roster_heading = bi("div", "Annotators", "标注人员", 'class="annotation-heading"')
    task_heading = bi("div", "Annotation tasks", "标注任务", 'class="annotation-heading"')
    return (
        f'<div class="annotation-platform" data-annotation-platform="{esc(key)}">'
        f"{filters}{controls}{roster_heading}{roster_table}"
        f"{task_heading}{task_table}{empty}{''.join(task_dialogs)}</div>"
    )


def _dataset_detail_html(value: object) -> str:
    text = str(value)
    if "\n" in text or len(text) > 120:
        return f'<pre class="detail-value">{esc(text)}</pre>'
    return esc(text)


def dataset_browser(browser: dict) -> str:
    key = str(browser.get("key", "dataset"))
    columns = list(browser.get("columns", []))
    samples = list(browser.get("samples", []))
    filter_blocks = []
    for spec in browser.get("filters", []):
        field_key = str(spec["key"])
        field_id = f"dataset-filter-{key}-{field_key}"
        options = ['<option value="" data-en="All" data-zh="全部">All</option>']
        for option in spec.get("options", []):
            value = str(option["value"])
            options.append(
                f'<option value="{esc(value)}" data-en="{esc(option["label_en"])}" '
                f'data-zh="{esc(option["label_zh"])}">{esc(option["label_en"])}</option>'
            )
        filter_blocks.append(
            f'<div class="dataset-filter">'
            f"{bi('label', str(spec['label_en']), str(spec['label_zh']), f'for="{field_id}"')}"
            f'<select id="{field_id}" data-dataset-filter="{esc(field_key)}">'
            f"{''.join(options)}</select></div>"
        )
    head = "".join(
        f"<th{' class="num"' if column.get('format') == 'num' else ''}>"
        f"{bi('span', str(column['label_en']), str(column['label_zh']))}</th>"
        for column in columns
    )
    body_rows = []
    for sample in samples:
        sample_id = str(sample["sample_id"])
        facets = " ".join(
            f'data-facet-{esc(facet_key)}="{esc(facet_value)}"'
            for facet_key, facet_value in sample.get("facets", {}).items()
        )
        cells = []
        for column in columns:
            cls = ' class="num"' if column.get("format") == "num" else ""
            cells.append(f"<td{cls}>{_dataset_cell(sample, column)}</td>")
        body_rows.append(
            f'<tr class="dataset-row" data-dataset-row="{esc(sample_id)}" {facets}>'
            f"{''.join(cells)}</tr>"
        )
    table = (
        f'<div class="table-wrap">\n<table>\n<tr>{head}</tr>\n'
        f"{''.join(body_rows)}\n</table>\n</div>"
    )
    total = len(samples)
    count = bi(
        "span",
        f"Showing {total} of {total} samples",
        f"显示 {total} 条样本中的 {total} 条",
        'class="dataset-count" data-dataset-count role="status"',
    )
    empty = bi(
        "p",
        "No samples match the selected filters.",
        "没有符合当前筛选条件的样本。",
        'class="dataset-empty" data-dataset-empty hidden',
    )
    dialogs = []
    for sample in samples:
        sample_id = str(sample["sample_id"])
        rows = "".join(
            f"<tr><th>{bi('span', str(detail['label_en']), str(detail['label_zh']))}</th>"
            f"<td>{_dataset_detail_html(detail['value'])}</td></tr>"
            for detail in sample.get("details", [])
        )
        dialogs.append(
            f'<dialog class="dataset-dialog" data-dataset-dialog="{esc(sample_id)}" '
            f'aria-label="{esc(sample_id)}">'
            f'<div class="dataset-dialog-head"><h3>{esc(sample_id)} | '
            f"{bi('span', 'Sample details', '样本详情')}</h3>"
            f'<div class="dataset-dialog-actions">'
            f'<button class="btn btn-sm" type="button" data-dataset-prev '
            f'data-en="Prev" data-zh="上一条">Prev</button>'
            f'<button class="btn btn-sm" type="button" data-dataset-next '
            f'data-en="Next" data-zh="下一条">Next</button>'
            f'<button class="btn btn-sm" type="button" data-dataset-copy '
            f'data-en="Copy JSON" data-zh="复制 JSON">Copy JSON</button>'
            f'<button class="btn btn-sm" type="button" data-dataset-close '
            f'data-en="Close" data-zh="关闭">Close</button>'
            f"</div></div>"
            f'<div class="dataset-dialog-body"><table>{rows}</table></div></dialog>'
        )
    search_box = (
        '<input class="dataset-search" type="search" data-dataset-search '
        'aria-label="Search samples" '
        'data-en-placeholder="Search ID, subset, task..." '
        'data-zh-placeholder="搜索编号、子集、任务...">'
    )
    return (
        f'<div class="dataset-browser" data-dataset-browser="{esc(key)}">'
        f'<div class="dataset-filters" role="group" aria-label="Dataset filters">'
        f"{''.join(filter_blocks)}</div>"
        f'<div class="dataset-controls">{count}'
        f'<div class="dataset-controls-right">{search_box}'
        f"{button('Reset filters', '重置筛选', 'data-dataset-reset')}</div></div>"
        f"{table}{empty}{''.join(dialogs)}</div>"
    )


def _role_label(role_key: str) -> tuple[str, str]:
    role = SAMPLE_ROLES.get(role_key, {})
    return str(role.get("label_en", role_key)), str(role.get("label_zh", role_key))


def _role_permission_keys(
    role_key: str,
    tab_names: dict[str, tuple[str, str]],
) -> list[str]:
    role = SAMPLE_ROLES.get(role_key, {})
    permissions = role.get("permissions")
    if not isinstance(permissions, list):
        return list(tab_names)
    allowed = {str(key) for key in permissions}
    return [key for key in tab_names if key in allowed]


def _permission_text(
    keys: list[str],
    tab_names: dict[str, tuple[str, str]],
) -> tuple[str, str]:
    return (
        " | ".join(tab_names[key][0] for key in keys),
        " | ".join(tab_names[key][1] for key in keys),
    )


def _role_select_options(selected_role: str) -> str:
    options = []
    for key, role in SAMPLE_ROLES.items():
        selected = " selected" if key == selected_role else ""
        label_en = str(role["label_en"])
        label_zh = str(role["label_zh"])
        options.append(
            f'<option value="{esc(key)}"{selected} '
            f'data-en="{esc(label_en)}" data-zh="{esc(label_zh)}">'
            f"{esc(label_en)}</option>"
        )
    return "".join(options)


def _user_status_options(selected_status: str) -> str:
    options = []
    for key, label_en, label_zh in (
        ("enabled", "Enabled", "启用"),
        ("disabled", "Disabled", "停用"),
    ):
        selected = " selected" if key == selected_status else ""
        options.append(
            f'<option value="{key}"{selected} '
            f'data-en="{label_en}" data-zh="{label_zh}">'
            f"{label_en}</option>"
        )
    return "".join(options)


def account_switcher() -> str:
    switch_options = []
    for user in SAMPLE_USERS:
        role_en, role_zh = _role_label(str(user["role"]))
        switch_options.append(
            '<button class="account-switch-option" type="button" role="menuitemradio" '
            f'aria-checked="false" data-switch-user="{esc(user["id"])}">'
            '<span class="account-switch-line">'
            + bi(
                "span",
                str(user["name_en"]),
                str(user["name_zh"]),
                'class="account-switch-name"',
            )
            + f'<span class="account-switch-tag">{bi("span", "Current", "当前")}</span>'
            "</span>"
            '<span class="account-switch-meta">'
            f"<code>{esc(user['account'])}</code> | "
            + bi(
                "span",
                role_en,
                role_zh,
                f'data-switch-role="{esc(user["id"])}"',
            )
            + "</span></button>"
        )
    return (
        '<div class="account-switcher">'
        '<button id="account-toggle" class="btn" type="button" aria-haspopup="menu" '
        'aria-expanded="false" aria-label="Account" title="Account">'
        '<svg class="account-icon" viewBox="0 0 24 24" width="18" height="18" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="8" r="4"></circle>'
        '<path d="M4 20c0-3.4 3.6-6 8-6s8 2.6 8 6"></path>'
        "</svg></button>"
        '<div class="account-menu" id="account-menu" role="menu" hidden>'
        '<div class="account-summary">'
        '<span class="account-summary-name" data-account-name></span>'
        '<span class="account-summary-role" data-account-role></span>'
        "</div>"
        '<button class="account-option" id="account-switch" type="button" role="menuitem" '
        'aria-controls="account-switch-list" aria-expanded="false" '
        'data-account-action="switch" hidden>'
        f"{bi('span', 'Switch account', '切换账号')}</button>"
        '<div class="account-switch-list" id="account-switch-list" role="group" '
        'aria-label="Demo accounts" hidden>' + "".join(switch_options) + "</div>"
        '<button class="account-option" id="account-login" type="button" role="menuitem" '
        'data-account-action="login">'
        f"{bi('span', 'Sign in', '登录')}</button>"
        '<button class="account-option" id="account-logout" type="button" role="menuitem" '
        'data-account-action="logout">'
        f"{bi('span', 'Log out', '退出登录')}</button>"
        "</div></div>"
    )


def account_dialog() -> str:
    options = []
    for index, user in enumerate(SAMPLE_USERS):
        role_en, role_zh = _role_label(str(user["role"]))
        checked = " checked" if index == 0 else ""
        options.append(
            '<label class="login-option">'
            f'<input type="radio" name="user_id" value="{esc(user["id"])}"{checked}>'
            '<span class="login-option-text">'
            f"{bi('span', str(user['name_en']), str(user['name_zh']), 'class="login-option-name"')}"
            '<span class="login-option-meta">'
            f"<code>{esc(user['account'])}</code> | {bi('span', role_en, role_zh)}"
            "</span></span></label>"
        )
    return (
        '<dialog class="dataset-dialog login-dialog" id="login-dialog">'
        '<div class="dataset-dialog-head">'
        f"<h3>{bi('span', 'Sign in with a demo account', '选择示例账号登录')}</h3>"
        '<button class="btn" type="button" data-login-close>'
        f"{bi('span', 'Close', '关闭')}</button>"
        "</div>"
        '<form id="login-form">'
        '<div class="login-options" role="radiogroup" aria-label="Demo accounts">'
        + "".join(options)
        + "</div>"
        '<div class="login-actions">'
        '<button class="btn" type="button" data-login-cancel>'
        f"{bi('span', 'Cancel', '取消')}</button>"
        f'<button class="btn" type="submit">{bi("span", "Sign in", "登录")}</button>'
        "</div></form></dialog>"
    )


def signed_out_notice() -> str:
    return (
        '<div class="signed-out" id="signed-out" hidden>'
        f"<h2>{bi('span', 'Sign in required', '请先登录')}</h2>"
        f"{bi('p', 'Use the account icon or sign in with a demo account to load the dashboard.', '使用右上角账号图标或选择一个示例账号登录后查看 dashboard。')}"
        '<button class="btn" type="button" data-account-action="login">'
        f"{bi('span', 'Sign in', '登录')}</button>"
        "</div>"
    )


def no_access_notice() -> str:
    return (
        '<div class="signed-out" id="no-access" hidden>'
        f"<h2>{bi('span', 'No accessible tabs', '当前账号没有可访问的标签')}</h2>"
        f"{bi('p', 'This account has no tab permissions. Grant permissions in People.', '当前账号没有任何标签权限。可在人员管理中授予权限。')}"
        "</div>"
    )


def dashboard_config(session_key: str) -> str:
    payload = {
        "session_key": session_key,
        "default_user_id": str(SAMPLE_USERS[0]["id"]),
        "users": SAMPLE_USERS,
        "roles": SAMPLE_ROLES,
    }
    return (
        '<script type="application/json" id="dashboard-config">'
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + "</script>"
    )


def personnel_management(tab_names: dict[str, tuple[str, str]]) -> str:
    user_rows = []
    for user in SAMPLE_USERS:
        role_key = str(user["role"])
        permission_keys = set(_role_permission_keys(role_key, tab_names))
        raw_overrides = user.get("permission_overrides")
        effective_permissions = (
            {key for key in raw_overrides if isinstance(key, str) and key in tab_names}
            if isinstance(raw_overrides, list)
            else permission_keys
        )
        permission_options = []
        for tab_key, (name_en, name_zh) in tab_names.items():
            checked = tab_key in effective_permissions
            permission_options.append(
                f'<label class="permission-option">'
                f'<input type="checkbox" data-user-permission="{esc(user["id"])}" '
                f'value="{esc(tab_key)}"{" checked" if checked else ""}>'
                f"{bi('span', name_en, name_zh)}</label>"
            )
        user_rows.append(
            [
                (
                    f"<strong>{bi('span', str(user['name_en']), str(user['name_zh']))}</strong>"
                    f'<div class="account-account"><code>{esc(user["account"])}</code></div>'
                ),
                (
                    f'<select class="role-select" data-user-role="{esc(user["id"])}" '
                    f'aria-label="Role for {esc(user["name_en"])}">'
                    f"{_role_select_options(role_key)}</select>"
                ),
                f'<div class="permission-options">{"".join(permission_options)}</div>',
                (
                    f'<select class="role-select" data-user-status="{esc(user["id"])}" '
                    f'aria-label="Status for {esc(user["name_en"])}">'
                    f"{_user_status_options(str(user.get('status') or 'enabled'))}</select>"
                ),
            ]
        )
    user_table = data_table(
        [
            ("User", "用户"),
            ("Role", "身份"),
            ("Permissions", "权限"),
            ("Status", "状态"),
        ],
        user_rows,
    )
    role_rows = []
    for role_key, role in SAMPLE_ROLES.items():
        role_permissions = _role_permission_keys(role_key, tab_names)
        permissions_en, permissions_zh = _permission_text(role_permissions, tab_names)
        role_rows.append(
            [
                bi("strong", str(role["label_en"]), str(role["label_zh"])),
                bi("span", permissions_en, permissions_zh),
                bi("span", str(role["description_en"]), str(role["description_zh"])),
            ]
        )
    role_table = data_table(
        [("Role", "身份"), ("Permissions", "权限"), ("Scope", "范围")],
        role_rows,
    )
    return "\n".join(
        [
            section("Personnel management", "人员管理", user_table),
            section("Role permissions", "身份权限", role_table),
        ]
    )


def task_switcher(
    tasks: list[tuple[str, str, str]],
    active: str | None = None,
) -> str:
    active_key = active if active is not None else (tasks[0][0] if tasks else "")
    options = []
    for key, label_en, label_zh in tasks:
        is_active = key == active_key
        options.append(
            f'<button class="task-option{" active" if is_active else ""}" type="button" '
            f'role="menuitemradio" aria-checked="{"true" if is_active else "false"}" '
            f'data-task-choice="{esc(key)}" data-en="{esc(label_en)}" '
            f'data-zh="{esc(label_zh)}">{esc(label_en)}</button>'
        )
    add_task = (
        '<div class="task-menu-footer">'
        '<button class="task-add-toggle" id="task-add-toggle" type="button" '
        'data-en="Add task" data-zh="添加任务">Add task</button>'
        '<form class="task-add-form" id="task-add-form" hidden>'
        '<input class="task-add-input" id="task-add-input" type="text" maxlength="80" '
        'data-en-placeholder="Task name" data-zh-placeholder="任务名称" '
        'placeholder="Task name" aria-label="Task name">'
        '<button class="task-add-submit" type="submit" '
        'data-en="Add" data-zh="添加">Add</button>'
        "</form></div>"
    )
    return (
        '<div class="task-switcher">'
        '<button id="task-toggle" class="btn" type="button" aria-haspopup="menu" '
        'aria-expanded="false" aria-label="Task" title="Task">'
        '<svg class="task-icon" viewBox="0 0 24 24" width="18" height="18" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">'
        '<path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"></path>'
        "</svg></button>"
        '<div class="task-menu" id="task-menu" role="menu" hidden>'
        + "".join(options)
        + add_task
        + "</div></div>"
    )


def theme_switcher() -> str:
    return (
        '<div class="theme-switcher">'
        '<button id="theme-toggle" class="btn" type="button" '
        'aria-label="Switch to dark mode" title="Switch to dark mode">'
        '<svg class="theme-icon" data-theme-moon viewBox="0 0 24 24" width="18" height="18" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">'
        '<path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8z"></path></svg>'
        '<svg class="theme-icon" data-theme-sun viewBox="0 0 24 24" width="18" height="18" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true" hidden>'
        '<circle cx="12" cy="12" r="4"></circle>'
        '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"></path>'
        "</svg></button></div>"
    )


def language_switcher() -> str:
    return (
        '<div class="lang-switcher">'
        '<button id="lang-toggle" class="btn" type="button" aria-haspopup="menu" '
        'aria-expanded="false" aria-label="Choose language" title="Choose language">'
        '<svg class="globe-icon" viewBox="0 0 24 24" width="18" height="18" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">'
        '<circle cx="12" cy="12" r="9"></circle>'
        '<path d="M3 12h18"></path>'
        '<path d="M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"></path>'
        "</svg></button>"
        '<div class="lang-menu" id="lang-menu" role="menu" hidden>'
        '<button class="lang-option" type="button" role="menuitemradio" '
        'data-lang-choice="en" aria-checked="true">English</button>'
        '<button class="lang-option" type="button" role="menuitemradio" '
        'data-lang-choice="zh" aria-checked="false">中文</button>'
        "</div></div>"
    )


def stage_tabs(
    order: tuple[str, ...],
    names: dict[str, tuple[str, str]],
    break_after: str | None = "ops",
) -> str:
    tabs = []
    for key in order:
        name_en, name_zh = names[key]
        tabs.append(
            f'<button class="stage-tab" id="tab-{key}" type="button" role="tab" '
            f'aria-controls="{key}" aria-selected="false" tabindex="-1" '
            f'data-stage-tab="{key}">'
            f"{bi('span', name_en, name_zh)}"
            f"</button>"
        )
        if break_after and key == break_after:
            tabs.append('<span class="stage-tab-sep" data-stage-sep aria-hidden="true"></span>')
    return '<nav class="stage-tabs" role="tablist">\n' + "\n".join(tabs) + "\n</nav>"


def stage_panel(key: str, body: str, active: bool = False) -> str:
    hidden = "" if active else " hidden"
    return (
        f'<section class="stage-panel" id="{key}" role="tabpanel" '
        f'aria-labelledby="tab-{key}" data-stage-panel="{key}"{hidden}>\n'
        f'<div class="stage-content">\n{body}\n</div>\n</section>'
    )


def task_panel(key: str, body: str, active: bool = False) -> str:
    hidden = "" if active else " hidden"
    return f'<div class="task-panel" data-task-panel="{key}"{hidden}>\n{body}\n</div>'


def feedback_form(
    endpoint: str,
    extra_fields: str = "",
    queue_key: str = "feedback-queue",
    include_audio_note: bool = True,
) -> str:
    stages = (
        ("data", "Data", "数据"),
        ("model", "Model", "模型"),
        ("training", "Training", "训练"),
        ("inference", "Inference", "推理"),
        ("harness", "Harness", "Harness"),
        ("eval", "Eval", "评测"),
        ("safety", "Safety", "安全"),
        ("ops", "Ops", "运维"),
    )
    categories = (
        ("bug", "Bug", "缺陷"),
        ("quality", "Quality", "质量"),
        ("latency", "Latency", "延迟"),
        ("safety", "Safety", "安全"),
        ("usability", "Usability", "可用性"),
        ("data", "Data", "数据"),
        ("other", "Other", "其他"),
    )
    severities = (
        ("low", "Low", "低"),
        ("medium", "Medium", "中"),
        ("high", "High", "高"),
        ("critical", "Critical", "严重"),
    )
    stage_options = "".join(
        f'<option value="{value}" data-en="{en}" data-zh="{zh}">{en}</option>'
        for value, en, zh in stages
    )
    category_options = "".join(
        f'<option value="{value}" data-en="{en}" data-zh="{zh}">{en}</option>'
        for value, en, zh in categories
    )
    severity_options = "".join(
        f'<option value="{value}" data-en="{en}" data-zh="{zh}">{en}</option>'
        for value, en, zh in severities
    )
    consent_en = (
        "I agree that verified feedback may be exported as augmentation and "
        "regression-test candidates."
    )
    consent_zh = "我同意将核验通过的反馈导出为数据增强与回归测试候选。"
    if include_audio_note:
        consent_en += " No audio is collected."
        consent_zh += "本表单不收集音频。"
    return f"""<form class="feedback-panel" id="feedback-form" data-feedback-endpoint="{esc(endpoint)}"
      data-feedback-queue-key="{esc(queue_key)}" novalidate>
  <div class="feedback-grid">
    <div class="feedback-field">
      <label for="fb-category">{bi("span", "Category", "类别")}</label>
      <select id="fb-category" name="category" required>
        <option value="" data-en="Select..." data-zh="请选择...">Select...</option>
        {category_options}
      </select>
    </div>
    <div class="feedback-field">
      <label for="fb-severity">{bi("span", "Severity", "严重程度")}</label>
      <select id="fb-severity" name="severity" required>
        <option value="" data-en="Select..." data-zh="请选择...">Select...</option>
        {severity_options}
      </select>
    </div>
    <div class="feedback-field">
      <label for="fb-stage">{bi("span", "Lifecycle stage", "生命周期阶段")}</label>
      <select id="fb-stage" name="stage" required>
        <option value="" data-en="Select..." data-zh="请选择...">Select...</option>
        {stage_options}
      </select>
    </div>
    {extra_fields}
    <div class="feedback-field wide">
      <label for="fb-summary">{bi("span", "Summary", "摘要")}</label>
      <input id="fb-summary" name="summary" maxlength="240" required
             data-en-placeholder="What happened in one sentence?" data-zh-placeholder="用一句话说明发生了什么？">
    </div>
    <div class="feedback-field wide">
      <label for="fb-details">{bi("span", "Details", "详细描述")}</label>
      <textarea id="fb-details" name="details" maxlength="4000" required
                data-en-placeholder="Steps, expected result, actual result, trace or task reference."
                data-zh-placeholder="复现步骤、期望结果、实际结果、trace 或任务编号。"></textarea>
    </div>
    <div class="feedback-field wide">
      <label for="fb-expected">{bi("span", "Expected result (optional)", "期望结果（可选）")}</label>
      <input id="fb-expected" name="expected" maxlength="1000" data-en-placeholder="What should have happened?"
             data-zh-placeholder="本来应该发生什么？">
    </div>
  </div>
  <label class="feedback-consent" for="fb-consent">
    <input id="fb-consent" type="checkbox" name="include_in_augmentation">
    {bi("span", consent_en, consent_zh)}
  </label>
  <div class="actions">
    <button class="btn" type="submit" data-en="Submit feedback" data-zh="提交反馈">Submit feedback</button>
    <button class="btn" type="button" data-feedback-download
            data-en="Download JSONL fallback" data-zh="下载 JSONL 备用文件">Download JSONL fallback</button>
  </div>
  <div class="feedback-status" data-feedback-status role="status" aria-live="polite"></div>
  <div class="feedback-queue-panel" data-feedback-queue-panel hidden>
    <span data-feedback-queue-count></span>
    <div class="feedback-queue-actions">
      <button class="btn btn-sm" type="button" data-feedback-retry
              data-en="Retry now" data-zh="立即重试">Retry now</button>
      <button class="btn btn-sm" type="button" data-feedback-export-queue
              data-en="Export queued JSONL" data-zh="导出队列 JSONL">Export queued JSONL</button>
      <button class="btn btn-sm" type="button" data-feedback-clear-queue
              data-en="Clear queue" data-zh="清空队列">Clear queue</button>
    </div>
  </div>
</form>"""


_DOC_LINK_TAG = re.compile(r'<a href="([^"]*)"([^>]*)>')


def _split_doc_title(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("# "):
            title = line[2:].strip()
            body = "\n".join(lines[:index] + lines[index + 1 :])
            return title, body
    return "", text


def _resolve_doc_href(
    href: str,
    current_relpath: str,
    slug_by_relpath: dict[str, str],
    repo_url: str,
) -> tuple[str, str, str]:
    if href.startswith(("#", "mailto:")):
        return href, "", ""
    if href.startswith(("http://", "https://")):
        return href, "external", ""
    path_part, _, _fragment = href.partition("#")
    if not path_part:
        return href, "", ""
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(current_relpath), path_part))
    slug = slug_by_relpath.get(resolved)
    if slug is None:
        base_name = posixpath.basename(resolved)
        matches = {
            value for key, value in slug_by_relpath.items() if posixpath.basename(key) == base_name
        }
        if len(matches) == 1:
            slug = next(iter(matches))
    if slug is not None:
        return f"#doc-{slug}", "doc-link", slug
    rel = resolved.lstrip("./").lstrip("/")
    return f"{repo_url.rstrip('/')}/blob/main/{rel}", "external", ""


def markdown_to_html(
    text: str,
    *,
    current_relpath: str,
    slug_by_relpath: dict[str, str],
    repo_url: str,
) -> str:
    from markdown_it import MarkdownIt

    renderer = (
        MarkdownIt(
            "commonmark",
            {"html": False, "linkify": False, "typographer": False},
        )
        .enable("table")
        .enable("strikethrough")
    )
    rendered = renderer.render(text)

    def wrap_mermaid(match: re.Match[str]) -> str:
        code = match.group(1)
        return (
            '<div class="mermaid-diagram" data-mermaid>'
            f'<pre class="mermaid-source" hidden>'
            f'<code class="language-mermaid">{code}</code></pre>'
            "</div>"
        )

    rendered = re.sub(
        r'<pre><code class="language-mermaid">(.*?)</code></pre>',
        wrap_mermaid,
        rendered,
        flags=re.DOTALL,
    )

    def open_heading(match: re.Match[str]) -> str:
        level = min(6, int(match.group(1)) + 2)
        return f"<h{level}{match.group(2)}>"

    def close_heading(match: re.Match[str]) -> str:
        level = min(6, int(match.group(1)) + 2)
        return f"</h{level}>"

    rendered = re.sub(r"<h([1-6])([^>]*)>", open_heading, rendered)
    rendered = re.sub(r"</h([1-6])>", close_heading, rendered)

    def replace_link(match: re.Match[str]) -> str:
        href = match.group(1)
        attrs = match.group(2)
        new_href, kind, slug = _resolve_doc_href(href, current_relpath, slug_by_relpath, repo_url)
        if kind == "doc-link":
            attrs += f' class="doc-link" data-doc-link="{esc(slug)}"'
        elif kind == "external" and "target=" not in attrs:
            attrs += ' target="_blank" rel="noreferrer"'
        return f'<a href="{esc(new_href)}"{attrs}>'

    return _DOC_LINK_TAG.sub(replace_link, rendered)


_DOC_LANGUAGE_HINT_RE = re.compile(r"^\s*>\s*(?:English|中文)\s*[:：].*(?:\n|$)", re.MULTILINE)


def load_docs_sections(
    root: pathlib.Path,
    groups: list[dict],
    repo_url: str,
) -> list[dict]:
    base = pathlib.Path(root)
    specs = []
    for group in groups:
        for slug in group.get("slugs", []):
            slug = str(slug)
            if slug == "readme":
                en_path = base / "README.md"
                zh_path = base / "README.zh.md"
            else:
                en_path = base / "docs" / f"{slug}.md"
                zh_path = base / "docs" / f"{slug}.zh.md"
            specs.append((slug, en_path, zh_path))
    slug_by_relpath: dict[str, str] = {}
    for slug, en_path, zh_path in specs:
        for path in (en_path, zh_path):
            if path.exists():
                slug_by_relpath[path.relative_to(base).as_posix()] = slug
    sections = []
    for slug, en_path, zh_path in specs:
        en_text = en_path.read_text(encoding="utf-8") if en_path.exists() else ""
        zh_text = zh_path.read_text(encoding="utf-8") if zh_path.exists() else ""
        if not en_text and not zh_text:
            continue
        if not en_text:
            en_text = zh_text
        if not zh_text:
            zh_text = en_text
        en_text = _DOC_LANGUAGE_HINT_RE.sub("", en_text).lstrip("\n")
        zh_text = _DOC_LANGUAGE_HINT_RE.sub("", zh_text).lstrip("\n")
        en_title, en_body = _split_doc_title(en_text)
        zh_title, zh_body = _split_doc_title(zh_text)
        en_rel = en_path.relative_to(base).as_posix() if en_path.exists() else ""
        zh_rel = zh_path.relative_to(base).as_posix() if zh_path.exists() else en_rel
        en_html = markdown_to_html(
            en_body,
            current_relpath=en_rel,
            slug_by_relpath=slug_by_relpath,
            repo_url=repo_url,
        )
        zh_html = markdown_to_html(
            zh_body,
            current_relpath=zh_rel,
            slug_by_relpath=slug_by_relpath,
            repo_url=repo_url,
        )
        title_en = en_title or slug
        title_zh = zh_title or title_en
        sections.append(
            {
                "slug": slug,
                "title_en": title_en,
                "title_zh": title_zh,
                "body_en": en_html,
                "body_zh": zh_html,
                "relpath": en_rel or zh_rel,
            }
        )
    return sections


def docs_browser(groups: list[dict], sections: list[dict], repo_url: str) -> str:
    by_slug = {str(section["slug"]): section for section in sections}
    ordered = []
    for group in groups:
        for slug in group.get("slugs", []):
            if str(slug) in by_slug and str(slug) not in ordered:
                ordered.append(str(slug))
    if not ordered:
        return (
            '<p class="muted" data-en="No documentation files found." '
            'data-zh="未找到文档文件。">No documentation files found.</p>'
        )
    first = ordered[0]
    nav_parts = []
    for group in groups:
        slugs = [str(slug) for slug in group.get("slugs", []) if str(slug) in by_slug]
        if not slugs:
            continue
        buttons = []
        for slug in slugs:
            section = by_slug[slug]
            active = " active" if slug == first else ""
            pressed = "true" if slug == first else "false"
            buttons.append(
                f'<button class="docs-nav-btn{active}" type="button" '
                f'data-doc-target="{esc(slug)}" aria-pressed="{pressed}" '
                f'data-en="{esc(section["title_en"])}" '
                f'data-zh="{esc(section["title_zh"])}">'
                f"{esc(section['title_en'])}</button>"
            )
        group_title = bi(
            "div",
            str(group.get("title_en", "")),
            str(group.get("title_zh", "")),
            'class="docs-group-title"',
        )
        nav_parts.append('<div class="docs-group">' + group_title + "\n".join(buttons) + "</div>")
    panel_parts = []
    for slug in ordered:
        section = by_slug[slug]
        hidden = "" if slug == first else " hidden"
        source = (
            f'<a class="doc-source-link" href="{esc(repo_url.rstrip("/"))}/blob/main/'
            f'{esc(section["relpath"])}" target="_blank" rel="noreferrer" '
            'data-en="View source" data-zh="查看源文件">View source</a>'
        )
        panel_parts.append(
            f'<article class="doc-panel" id="doc-{esc(slug)}" '
            f'data-doc-panel="{esc(slug)}"{hidden}>'
            '<header class="doc-panel-head">'
            + bi("h3", str(section["title_en"]), str(section["title_zh"]), 'class="doc-title"')
            + source
            + "</header>"
            f'<div class="doc-body doc-lang" lang="en">{section["body_en"]}</div>'
            f'<div class="doc-body doc-lang" lang="zh">{section["body_zh"]}</div>'
            "</article>"
        )
    return (
        '<div class="docs-browser" data-docs-root>'
        '<aside class="docs-nav" aria-label="Documentation">' + "".join(nav_parts) + "</aside>"
        '<div class="docs-content">' + "".join(panel_parts) + "</div></div>"
    )
