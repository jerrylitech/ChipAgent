"""HTML, CSS and SVG components shared by the self-contained smoke dashboard."""

from __future__ import annotations

import html
import json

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
            "smoke",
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
            "smoke",
        ],
        "description_en": "Operations monitoring, feedback handling and smoke checks.",
        "description_zh": "查看运行指标、处理反馈与执行 smoke 检查。",
    },
    "reviewer": {
        "label_en": "Reviewer",
        "label_zh": "审核员",
        "permissions": ["data", "annotation", "eval"],
        "description_en": "Review annotation results and spot-check data.",
        "description_zh": "复核标注结果与抽检数据。",
    },
    "annotator": {
        "label_en": "Annotator",
        "label_zh": "标注员",
        "permissions": ["data", "annotation"],
        "description_en": "Dataset browsing and annotation platform.",
        "description_zh": "数据集浏览与标注平台。",
    },
    "experiencer": {
        "label_en": "Experiencer",
        "label_zh": "体验官",
        "permissions": ["feedback"],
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
        "permission_overrides": None,
    },
    {
        "id": "u-researcher",
        "name_en": "Zhou Tao",
        "name_zh": "周涛",
        "account": "zhou.tao@demo.local",
        "role": "researcher",
        "permission_overrides": None,
    },
    {
        "id": "u-operator",
        "name_en": "Wu Lei",
        "name_zh": "吴磊",
        "account": "wu.lei@demo.local",
        "role": "operator",
        "permission_overrides": None,
    },
    {
        "id": "u-annotator",
        "name_en": "Lin Yu",
        "name_zh": "林雨",
        "account": "lin.yu@demo.local",
        "role": "annotator",
        "permission_overrides": None,
    },
    {
        "id": "u-syn-annotator",
        "name_en": "Sun Wei",
        "name_zh": "孙伟",
        "account": "sun.wei@demo.local",
        "role": "annotator",
        "permission_overrides": None,
    },
    {
        "id": "u-reviewer",
        "name_en": "Zhao Min",
        "name_zh": "赵敏",
        "account": "zhao.min@demo.local",
        "role": "reviewer",
        "permission_overrides": None,
    },
    {
        "id": "u-experience",
        "name_en": "Wang Hao",
        "name_zh": "王浩",
        "account": "wang.hao@demo.local",
        "role": "experiencer",
        "permission_overrides": None,
    },
]

STYLE = """
* { box-sizing: border-box; }
html { min-height: 100%; background:
  radial-gradient(1000px 480px at 10% -8%, #dce9ff 0, rgba(220,233,255,0) 64%),
  radial-gradient(840px 420px at 92% -4%, #d9f3f6 0, rgba(217,243,246,0) 60%),
  linear-gradient(180deg, #f8fbff 0%, #f1f5fa 52%, #edf2f8 100%);
  background-attachment: fixed; }
body { margin: 0 auto; max-width: 1240px; padding: 28px 22px 56px;
       color: #0b1b2f; background: transparent;
       font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI",
                    "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei",
                    Helvetica, Arial, sans-serif;
       font-size: 14px; line-height: 1.5; -webkit-font-smoothing: antialiased; }
[hidden] { display: none !important; }
header.top { position: relative; z-index: 50; display: flex; justify-content: space-between;
             align-items: center; gap: 16px; padding: 22px 24px;
             border: 1px solid rgba(190, 206, 230, .82); border-radius: 18px;
             background:
               radial-gradient(520px 180px at 100% 0%, rgba(138, 187, 255, .34), transparent 70%),
               linear-gradient(135deg, #fff 0%, #f7faff 56%, #eaf3ff 100%);
             box-shadow: 0 1px 2px rgba(15, 23, 42, .04),
                         0 14px 36px -18px rgba(20, 62, 128, .32);
             overflow: visible; }
header.top::after { position: absolute; top: 0; bottom: 0; left: 0; width: 5px;
                    content: ""; border-radius: 18px 0 0 18px;
                    background: linear-gradient(180deg, #1d6fff, #0c9ab0); }
h1 { margin: 0; color: #0a1d36; font-size: clamp(21px, 2.4vw, 27px);
     font-weight: 750; line-height: 1.2; letter-spacing: -.025em; }
.header-controls { position: relative; z-index: 1; display: flex; flex: 0 0 auto;
                   align-items: center; gap: 8px; }
.lang-switcher, .account-switcher, .theme-switcher { position: relative; flex: 0 0 auto; }
#theme-toggle, #lang-toggle, #account-toggle { width: 38px; height: 38px; padding: 0; color: #123a6d;
                                               border-color: #c4d7ef; background: #fff; }
.theme-icon, .globe-icon, .account-icon { display: block; flex: 0 0 auto; }
.lang-menu, .account-menu { position: absolute; top: calc(100% + 6px); right: 0; z-index: 60;
             display: flex; min-width: 120px; padding: 5px; flex-direction: column;
             gap: 3px; border: 1px solid #cbd9ec; border-radius: 11px;
             background: #fff; box-shadow: 0 14px 30px -18px rgba(15, 23, 42, .45); }
.account-menu { min-width: 252px; }
.account-summary { display: flex; flex-direction: column; gap: 2px; margin-bottom: 3px;
                   padding: 7px 10px 8px; border-bottom: 1px solid #edf2f8; }
.account-summary-name { color: #10243d; font-size: 12.5px; font-weight: 700; }
.account-summary-role { color: #63748a; font-size: 11.5px; }
.account-switch-list { display: flex; flex-direction: column; gap: 3px; margin-bottom: 3px;
                       padding: 4px; border: 1px solid #e1ebf7; border-radius: 9px;
                       background: #f7faff; }
.account-switch-option { display: flex; width: 100%; padding: 6px 8px; border: 0;
                         border-radius: 7px; background: transparent; color: #31465f;
                         font: inherit; text-align: left; cursor: pointer;
                         flex-direction: column; gap: 2px; }
.account-switch-option:hover { background: #eaf2ff; color: #123b73; }
.account-switch-option.active { background: #e3efff; color: #1459c7; }
.account-switch-line { display: flex; align-items: center; justify-content: space-between;
                       gap: 8px; }
.account-switch-name { font-size: 12px; font-weight: 700; }
.account-switch-tag { display: none; padding: 1px 6px; border: 1px solid #bfd6f6;
                      border-radius: 999px; background: #fff; color: #1459c7;
                      font-size: 10px; font-weight: 650; white-space: nowrap; }
.account-switch-option.active .account-switch-tag { display: inline-flex; }
.account-switch-meta { color: #63748a; font-size: 11px; }
.account-switch-meta code { font-size: 10.5px; }
.lang-option, .account-option { padding: 7px 10px; border: 0; border-radius: 7px;
               background: transparent; color: #31465f; font: inherit; font-size: 12px;
               font-weight: 600; text-align: left; cursor: pointer; }
.lang-option:hover, .account-option:hover { background: #edf4ff; color: #123b73; }
.lang-option.active, .account-option.active { background: #e3efff; color: #1459c7; }
.account-option[data-account-action="logout"] { color: #b42318; }
.account-option[data-account-action="logout"]:hover { background: #fff1f0; color: #8f1d13; }
.pill { display: inline-flex; align-items: center; padding: 2px 9px;
        border: 1px solid #cddcf2; border-radius: 999px; background: #edf4ff;
        color: #1a4f9e; font-size: 11px; font-weight: 650; white-space: nowrap; }
.pill.pass { border-color: #bfe5cc; background: #eaf8ef; color: #0c7040; }
.stage-tabs { position: sticky; top: 0; z-index: 20; display: flex; gap: 6px;
              margin: 14px -4px 16px; padding: 10px 4px 8px; overflow-x: auto;
              overscroll-behavior-x: contain; scroll-padding: 4px;
              scrollbar-width: thin; scrollbar-color: #b9cbe2 transparent;
              border-bottom: 1px solid #d9e4f1;
              background: rgba(240, 245, 251, .9);
              -webkit-backdrop-filter: blur(16px); backdrop-filter: blur(16px); }
.stage-tabs::-webkit-scrollbar { height: 6px; }
.stage-tabs::-webkit-scrollbar-thumb { border-radius: 99px; background: #b9cbe2; }
.stage-tabs::-webkit-scrollbar-track { background: transparent; }
.stage-tab { flex: 0 0 auto; min-height: 36px; padding: 7px 13px;
             display: inline-flex; align-items: center; justify-content: center;
             border: 1px solid #d3deec; border-radius: 10px;
             background: rgba(255, 255, 255, .88); color: #42536a;
             font: inherit; font-size: 11.5px; font-weight: 650;
             letter-spacing: .045em; white-space: nowrap; cursor: pointer;
             transition: background 160ms ease, color 160ms ease,
                         border-color 160ms ease, box-shadow 160ms ease,
                         transform 160ms ease; }
.stage-tab:hover { transform: translateY(-1px); border-color: #9bbce8;
                   background: #fff; color: #123b73; }
.stage-tab.active { border-color: #165fdb; color: #fff;
                    background: linear-gradient(135deg, #2474ff 0%, #1355c9 100%);
                    box-shadow: 0 8px 16px -8px rgba(20, 95, 219, .75),
                                inset 0 1px 0 rgba(255, 255, 255, .22); }
.stage-panel { margin-top: 2px; animation: panel-in 180ms ease both; }
.section-jump { display: flex; flex-wrap: wrap; align-items: center; gap: 6px;
                margin: 0 0 12px; padding: 8px 12px; border: 1px solid #e0e8f2;
                border-radius: 12px; background: rgba(255, 255, 255, .78); }
.section-jump-label { color: #5d6d82; font-size: 11px; font-weight: 700;
                      letter-spacing: .03em; text-transform: uppercase; margin-right: 2px; }
.section-jump-btn { padding: 4px 10px; border: 1px solid #d5e1f0; border-radius: 999px;
                    background: #fff; color: #31465f; font: inherit; font-size: 11.5px;
                    font-weight: 600; cursor: pointer;
                    transition: background 140ms ease, border-color 140ms ease, color 140ms ease; }
.section-jump-btn:hover { border-color: #9bbce8; background: #edf4ff; color: #1459c7; }
.back-to-top { position: fixed; right: 22px; bottom: 22px; z-index: 40;
               padding: 8px 13px; border: 1px solid #bfd3ed; border-radius: 999px;
               background: rgba(255, 255, 255, .96); color: #123a6d; font: inherit;
               font-size: 12px; font-weight: 650; cursor: pointer;
               box-shadow: 0 10px 24px -12px rgba(15, 23, 42, .45);
               transition: transform 150ms ease, background 150ms ease; }
.back-to-top:hover { transform: translateY(-2px); background: #fff; color: #0e4fbf; }
@keyframes panel-in { from { opacity: 0; transform: translateY(4px); }
                      to { opacity: 1; transform: none; } }
.section { margin: 16px 0; padding: 20px 22px; border: 1px solid #dbe4f0;
           border-radius: 16px; background: rgba(255, 255, 255, .95);
           box-shadow: 0 1px 3px rgba(15, 23, 42, .03),
                       0 12px 32px -24px rgba(15, 23, 42, .25); }
.section h2 { display: flex; align-items: center; gap: 9px; margin: 0 0 8px;
              color: #0e223b; font-size: 15.5px; font-weight: 720;
              letter-spacing: -.012em; scroll-margin-top: 76px; }
.section h2::before { flex: 0 0 auto; width: 4px; height: 15px; content: "";
                      border-radius: 99px;
                      background: linear-gradient(180deg, #2b78ff, #0b9cb2); }
.section-note { margin: -2px 0 10px 13px; line-height: 1.55; }
.subsection { margin-top: 14px; }
.subsection:first-child { margin-top: 0; }
.subsection h3 { margin: 0 0 8px; color: #10243d; font-size: 14px; font-weight: 700; }
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
            gap: 10px; margin: 10px 0 14px; }
.kpi { position: relative; min-width: 0; padding: 12px 13px 11px;
       border: 1px solid #e0e8f2; border-radius: 12px;
       background: linear-gradient(180deg, #fff 0%, #f9fbff 100%);
       box-shadow: 0 1px 2px rgba(15, 23, 42, .025);
       transition: transform 160ms ease, box-shadow 160ms ease, border-color 160ms ease; }
.kpi:hover { transform: translateY(-1px); border-color: #c5d6ec;
             box-shadow: 0 8px 20px -16px rgba(15, 23, 42, .45); }
.kpi-label { color: #63748a; font-size: 11px; font-weight: 600;
             line-height: 1.35; letter-spacing: .01em; }
.kpi-value { margin-top: 5px; color: #0d213b; font-size: 22px; font-weight: 750;
             line-height: 1.15; letter-spacing: -.025em;
             font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.kpi-unit { margin-left: 4px; color: #5d6d82; font-size: 11px;
            font-weight: 500; letter-spacing: 0; }
.kpi-sub { margin-top: 4px; color: #5d6d82; font-size: 11px; line-height: 1.4; }
.kpi.ok { border-left: 3px solid #1a8f52;
          background: linear-gradient(180deg, #fff 0%, #f6fcf8 100%); }
.kpi.warn { border-left: 3px solid #c07a00;
            background: linear-gradient(180deg, #fff 0%, #fffaf0 100%); }
.kpi.bad { border-left: 3px solid #d13b3b;
           background: linear-gradient(180deg, #fff 0%, #fff7f7 100%); }
.kpi.info { border-left: 3px solid #246bdd;
            background: linear-gradient(180deg, #fff 0%, #f6f9ff 100%); }
.table-wrap { margin: 8px 0 12px; overflow: auto; max-height: 540px;
              border: 1px solid #dce5f1; border-radius: 12px; background: #fff;
              box-shadow: inset 0 1px 0 rgba(255, 255, 255, .8); }
table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 12.5px; }
th, td { padding: 9px 13px; border-bottom: 1px solid #edf2f8; text-align: left;
         vertical-align: middle; line-height: 1.45; }
th { position: sticky; top: 0; z-index: 2; border-bottom: 1px solid #d9e4f1;
     background: #f3f7fc; color: #475b75; font-size: 11px; font-weight: 700;
     letter-spacing: .035em; text-transform: uppercase; white-space: nowrap; }
th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
tr:nth-child(even) td { background: #fafcff; }
tr:last-child td, tr:last-child th { border-bottom: 0; }
tr:hover td { background: #eef5ff; }
.pass { color: #0c7040; font-weight: 650; }
.fail { color: #bf2f2f; font-weight: 650; }
.warn { color: #996000; font-weight: 650; }
span.pass, span.fail, span.warn { display: inline-flex; align-items: center;
  padding: 1px 8px; border-radius: 999px; font-size: 11px; line-height: 1.65;
  white-space: nowrap; }
span.pass { background: #e9f8ef; box-shadow: inset 0 0 0 1px #bfe8cf; }
span.fail { background: #fdeeee; box-shadow: inset 0 0 0 1px #f2c5c5; }
span.warn { background: #fff6e3; box-shadow: inset 0 0 0 1px #efd7a4; }
.muted { color: #5d6d82; font-size: 12px; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 11.5px; }
code { padding: 1.5px 5px; border-radius: 5px; background: #eef4fb; color: #174273;
       font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
       font-size: 11.5px; box-shadow: inset 0 0 0 1px #dbe7f5; }
.bar { display: inline-block; height: 8px; margin-right: 6px; vertical-align: middle;
       border-radius: 99px; background: #2da44e; }
.bar.drop { background: #d64545; }
.funnel-bar { display: inline-flex; align-items: center; white-space: nowrap; }
.bar.track { width: 120px; background: #e9eff7; }
.bar-fill { display: inline-block; height: 8px; vertical-align: middle;
            border-radius: 99px; background: linear-gradient(90deg, #2b78ff, #0b9cb2); }
.chart-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr));
              gap: 12px; margin: 10px 0 14px; }
figure.chart { min-width: 0; margin: 0; padding: 12px 13px 10px;
               border: 1px solid #e0e8f2; border-radius: 12px;
               background: linear-gradient(180deg, #fff 0%, #fbfdff 100%);
               box-shadow: 0 1px 2px rgba(15, 23, 42, .025); }
figure.chart figcaption { display: flex; justify-content: space-between;
                          align-items: baseline; gap: 8px; flex-wrap: wrap;
                          margin-bottom: 8px; color: #203650;
                          font-size: 12px; font-weight: 700; }
.legend { display: flex; flex-wrap: wrap; gap: 10px; color: #5d6d82;
          font-size: 11px; font-weight: 500; }
.legend-item { display: inline-flex; align-items: center; gap: 5px; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%;
       box-shadow: 0 0 0 2px rgba(255, 255, 255, .9); }
figure.chart svg { display: block; width: 100%; height: auto; border-radius: 6px; }
.chart-point { cursor: pointer; transition: r 120ms ease, stroke-width 120ms ease; }
.chart-point:hover { r: 5; stroke: rgba(255, 255, 255, .95); stroke-width: 2; }
.hist { display: grid; gap: 7px; }
.hist-row { display: grid; grid-template-columns: 88px 1fr 88px; gap: 8px;
            align-items: center; font-size: 11.5px; }
.hist-row > span:first-child { color: #52637a; }
.hist-row .num { color: #30445e; text-align: right; white-space: nowrap;
                 font-variant-numeric: tabular-nums; }
.hist-track { height: 11px; overflow: hidden; border-radius: 99px; background: #edf2f8; }
.hist-fill { height: 11px; border-radius: 99px;
             background-image: linear-gradient(90deg, rgba(255,255,255,.2), rgba(255,255,255,0)); }
.scalar-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(215px, 1fr));
               gap: 10px; margin: 10px 0 14px; }
.scalar { min-width: 0; padding: 11px 12px 8px; border: 1px solid #e0e8f2;
          border-radius: 12px; background: linear-gradient(180deg, #fff, #f9fbff);
          box-shadow: 0 1px 2px rgba(15, 23, 42, .025); }
.scalar-tag { color: #5f7188; font-family: ui-monospace, SFMono-Regular, Menlo,
              Consolas, monospace; font-size: 11px; overflow-wrap: anywhere; }
.scalar-value { margin: 4px 0 2px; color: #0f2440; font-size: 20px; font-weight: 750;
                line-height: 1.15; letter-spacing: -.02em;
                font-variant-numeric: tabular-nums; }
.scalar-meta { color: #5d6d82; font-size: 11px; }
.scalar svg { display: block; width: 100%; height: 36px; margin-top: 6px; }
.actions { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0; }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px;
       padding: 7px 12px; border: 1px solid #cddbed; border-radius: 9px;
       background: linear-gradient(180deg, #fff 0%, #f4f8fd 100%); color: #173a66;
       font: inherit; font-size: 12px; font-weight: 650; line-height: 1.2;
       text-decoration: none; cursor: pointer;
       box-shadow: 0 1px 2px rgba(15, 23, 42, .04);
       transition: background 160ms ease, border-color 160ms ease,
                   color 160ms ease, transform 150ms ease, box-shadow 150ms ease; }
.btn:hover { transform: translateY(-1px); border-color: #9abbe8; background: #fff;
             color: #0e4fbf; box-shadow: 0 6px 14px -10px rgba(20, 80, 170, .55); }
#feedback-form button[type="submit"] { border-color: #165fdb; color: #fff;
  background: linear-gradient(135deg, #2b78ff, #1456c9);
  box-shadow: 0 8px 16px -10px rgba(20, 95, 219, .8); }
#feedback-form button[type="submit"]:hover { border-color: #104eb8; color: #fff;
  background: linear-gradient(135deg, #3a83ff, #155bd5); }
pre { padding: 14px; overflow-x: auto; border: 1px solid #d9e5f3;
      border-radius: 10px; background: #0e2138; color: #dce8f7;
      font-size: 11.5px; line-height: 1.55; }
audio { height: 34px; vertical-align: middle; }
details { margin: 10px 0; padding: 10px 12px; border: 1px solid #e0e8f2;
          border-radius: 10px; background: #fbfdff; }
summary { color: #314862; font-size: 12px; font-weight: 650; cursor: pointer; }
.stage-tab:focus-visible, .btn:focus-visible, .link-button:focus-visible,
.lang-option:focus-visible, .account-option:focus-visible,
.account-switch-option:focus-visible, input:focus-visible, select:focus-visible,
textarea:focus-visible, summary:focus-visible {
  outline: 2px solid #2b78ff; outline-offset: 2px; }
.link-button { padding: 0; border: 0; background: none; color: #155ed1;
               font: inherit; font-size: 12px; text-decoration: underline;
               text-underline-offset: 2px; cursor: pointer; }
.dataset-filters { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                   gap: 10px; align-items: end; margin: 8px 0 10px; padding: 12px;
                   border: 1px solid #e0e8f2; border-radius: 11px; background: #f8fbff; }
.dataset-filter { display: flex; flex-direction: column; gap: 5px; font-size: 11.5px; }
.dataset-filter label { color: #3c506a; font-weight: 650; }
.dataset-filter select { height: 34px; padding: 5px 9px; border: 1px solid #cddbed;
                         border-radius: 8px; background: #fff; color: #10243d;
                         font: inherit; font-size: 12px; }
.dataset-controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
                    justify-content: space-between; margin: 10px 0; }
.dataset-controls-right { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.dataset-search { height: 34px; min-width: 220px; padding: 5px 10px; border: 1px solid #cddbed;
                  border-radius: 8px; background: #fff; color: #10243d;
                  font: inherit; font-size: 12px; }
.ui-toast { position: fixed; left: 50%; bottom: 24px; z-index: 90;
            transform: translateX(-50%) translateY(8px); opacity: 0; pointer-events: none;
            padding: 8px 15px; border-radius: 999px; background: #0d213b; color: #fff;
            font-size: 12px; font-weight: 600;
            box-shadow: 0 12px 28px -10px rgba(10, 25, 48, .55);
            transition: opacity 160ms ease, transform 160ms ease; }
.ui-toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
.dataset-count { color: #5f7188; font-size: 12px; font-weight: 550; }
.dataset-empty { margin: 10px 0; padding: 14px; border: 1px dashed #cbd9ea;
                 border-radius: 10px; background: #fafcff; color: #5d6d82;
                 font-size: 12px; text-align: center; }
.dataset-row { cursor: pointer; }
.dataset-row:hover { background: #f4f8ff; }
.annotation-heading { margin: 12px 0 6px; color: #30445e; font-size: 12.5px; font-weight: 700; }
.annotation-task-row { cursor: pointer; }
.annotation-task-row:hover, .annotation-member-row:hover { background: #f4f8ff; }
.annotation-pre { margin: 8px 0; padding: 10px 12px; border: 1px solid #dce6f3;
                  border-radius: 9px; background: #f7faff; color: #10243d;
                  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
                  font-size: 11.5px; line-height: 1.5; white-space: pre-wrap; }
.annotation-note-input { width: 100%; min-height: 68px; margin-top: 6px; padding: 8px 10px;
                         border: 1px solid #cddbed; border-radius: 8px; background: #fff;
                         color: #10243d; font: inherit; font-size: 12px; resize: vertical; }
.annotation-review-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px;
                         padding-top: 12px; border-top: 1px solid #edf2f8; }
.btn-approve { border-color: #1a8f52; background: linear-gradient(135deg, #22a05e, #157a45);
               color: #fff; }
.btn-approve:hover { border-color: #136d3d; background: linear-gradient(135deg, #27b36a, #178a4e);
                     color: #fff; }
.btn-reject { border-color: #d98282; background: #fff5f5; color: #b42318; }
.btn-reject:hover { border-color: #c95858; background: #ffe8e8; color: #8f1d13; }
.dataset-dialog, .annotation-dialog { width: min(700px, calc(100vw - 32px)); max-height: 85vh; padding: 0;
                  border: 1px solid #cfdeef; border-radius: 16px; background: #fff;
                  color: #10243d;
                  box-shadow: 0 24px 64px -18px rgba(10, 30, 60, .45); }
.dataset-dialog::backdrop, .annotation-dialog::backdrop { background: rgba(9, 24, 44, .42);
                            -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); }
.dataset-dialog-head { display: flex; justify-content: space-between; align-items: center;
                       gap: 12px; padding: 14px 16px; border-bottom: 1px solid #e7eef7;
                       background: linear-gradient(180deg, #fff, #f8fbff); }
.dataset-dialog-head h3 { margin: 0; color: #10243d; font-size: 15px; font-weight: 700; }
.dataset-dialog-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.btn-sm { padding: 5px 9px; font-size: 11.5px; }
.dataset-dialog-body { max-height: 66vh; overflow-y: auto; padding: 6px 16px 14px; }
.dataset-dialog-body table { font-size: 12px; }
.dataset-dialog-body th { width: 34%; border-bottom-color: #edf2f8;
                          background: transparent; color: #65768c; font-size: 11px;
                          letter-spacing: 0; text-transform: none; white-space: nowrap; }
.login-dialog { width: min(520px, calc(100vw - 32px)); }
.login-options { display: flex; flex-direction: column; gap: 8px; padding: 14px 16px; }
.login-option { display: flex; align-items: center; gap: 10px; padding: 10px 12px;
                border: 1px solid #dce7f4; border-radius: 11px; background: #fff;
                cursor: pointer; }
.login-option:hover { border-color: #9bbce8; background: #f7faff; }
.login-option input { margin: 0; }
.login-option-name { display: block; color: #10243d; font-size: 13px; font-weight: 700; }
.login-option-meta { display: block; margin-top: 2px; color: #63748a; font-size: 11.5px; }
.login-actions { display: flex; justify-content: flex-end; gap: 8px; padding: 12px 16px 16px;
                 border-top: 1px solid #edf2f8; }
.login-dialog button[type="submit"] { border-color: #165fdb; color: #fff;
  background: linear-gradient(135deg, #2b78ff, #1456c9);
  box-shadow: 0 8px 16px -10px rgba(20, 95, 219, .8); }
.login-dialog button[type="submit"]:hover { border-color: #104eb8; color: #fff;
  background: linear-gradient(135deg, #3a83ff, #155bd5); }
.signed-out { margin: 18px 0; padding: 24px; border: 1px dashed #bfd3ed; border-radius: 15px;
              background: rgba(255, 255, 255, .9); text-align: center; }
.signed-out h2 { margin: 0 0 8px; color: #10243d; font-size: 18px; }
.signed-out p { margin: 0 0 14px; color: #63748a; }
.role-select { padding: 6px 9px; border: 1px solid #cddbed; border-radius: 8px;
               background: #fff; color: #10243d; font: inherit; font-size: 12px; }
.account-account { margin-top: 2px; color: #63748a; font-size: 11px; }
.permission-options { display: flex; flex-wrap: wrap; gap: 4px 10px; }
.permission-option { display: inline-flex; align-items: center; gap: 4px;
                     color: #31465f; font-size: 11px; }
.permission-option input { margin: 0; }
.feedback-panel { margin: 10px 0; padding: 16px; border: 1px solid #dbe6f3;
                  border-radius: 12px;
                  background: linear-gradient(180deg, #fbfdff 0%, #f5f9ff 100%); }
.feedback-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
                 gap: 12px; }
.feedback-field { display: flex; flex-direction: column; gap: 5px; font-size: 11.5px; }
.feedback-field.wide { grid-column: 1 / -1; }
.feedback-field label { color: #3c506a; font-weight: 650; }
.feedback-field input, .feedback-field select, .feedback-field textarea {
  padding: 7px 9px; border: 1px solid #cddbed; border-radius: 8px;
  background: #fff; color: #10243d; font: inherit; font-size: 12.5px; }
.feedback-field textarea { min-height: 78px; resize: vertical; }
.feedback-consent { display: flex; gap: 8px; align-items: flex-start; margin: 12px 0;
                    color: #53657c; font-size: 11.5px; line-height: 1.5; }
.feedback-status { min-height: 18px; margin-top: 8px; color: #5f7188; font-size: 11.5px; }
.feedback-status.ok { color: #0c7040; }
.feedback-status.warn { color: #996000; }
.feedback-status.fail { color: #bf2f2f; }
.feedback-queue-panel { display: flex; flex-wrap: wrap; align-items: center;
                        justify-content: space-between; gap: 10px; margin-top: 12px;
                        padding: 10px 12px; border: 1px solid #ecd5a2; border-radius: 10px;
                        background: #fffaf0; color: #7a4c00; font-size: 12px; }
.feedback-queue-actions { display: flex; flex-wrap: wrap; gap: 6px; }
@media (max-width: 720px) {
  body { padding: 14px 12px 36px; }
  header.top { padding: 18px; border-radius: 14px; }
  header.top::after { border-radius: 14px 0 0 14px; }
  .header-controls { gap: 6px; }
  .dataset-search { width: 100%; }
  .section { padding: 14px; border-radius: 12px; }
  .hist-row { grid-template-columns: 72px 1fr 86px; }
  .stage-tab { padding: 6px 10px; font-size: 11px; }
  .dataset-filters { padding: 10px; }
  .feedback-panel { padding: 12px; }
}
@media (max-width: 480px) {
  header.top { flex-wrap: wrap; gap: 12px; }
  .header-controls { margin-left: auto; }
  .account-menu { max-width: calc(100vw - 24px); }
}
@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
}
html[data-theme="dark"] {
  background: radial-gradient(960px 460px at 10% -8%, #162a4a 0, rgba(22,42,74,0) 62%),
              radial-gradient(840px 420px at 92% -4%, #103344 0, rgba(16,51,68,0) 58%),
              linear-gradient(180deg, #0b1220 0%, #0f172a 55%, #111b2e 100%);
}
html[data-theme="dark"] body { color: #e2e8f0; }
html[data-theme="dark"] header.top {
  border-color: #293850;
  background: radial-gradient(520px 180px at 100% 0%, rgba(56, 139, 253, .18), transparent 70%),
              linear-gradient(135deg, #131e33 0%, #16233b 58%, #182a48 100%);
}
html[data-theme="dark"] h1,
html[data-theme="dark"] .section h2,
html[data-theme="dark"] .subsection h3,
html[data-theme="dark"] .kpi-value,
html[data-theme="dark"] .scalar-value,
html[data-theme="dark"] figure.chart figcaption,
html[data-theme="dark"] .dataset-dialog-head h3,
html[data-theme="dark"] .account-summary-name,
html[data-theme="dark"] .login-option-name,
html[data-theme="dark"] .annotation-heading,
html[data-theme="dark"] .signed-out h2 { color: #f1f5f9; }
html[data-theme="dark"] .muted,
html[data-theme="dark"] .kpi-label,
html[data-theme="dark"] .kpi-sub,
html[data-theme="dark"] .kpi-unit,
html[data-theme="dark"] .scalar-tag,
html[data-theme="dark"] .scalar-meta,
html[data-theme="dark"] .dataset-count,
html[data-theme="dark"] .account-summary-role,
html[data-theme="dark"] .account-account,
html[data-theme="dark"] .login-option-meta { color: #94a3b8; }
html[data-theme="dark"] .stage-tabs {
  border-bottom-color: #26344b; background: rgba(15, 23, 42, .88);
}
html[data-theme="dark"] .stage-tab {
  border-color: #2d3e58; background: rgba(23, 34, 54, .92); color: #cbd5e1;
}
html[data-theme="dark"] .stage-tab:hover { border-color: #4b74b5; background: #1e2d48; color: #fff; }
html[data-theme="dark"] .section,
html[data-theme="dark"] .signed-out {
  border-color: #25344b; background: rgba(19, 29, 48, .92);
}
html[data-theme="dark"] .kpi,
html[data-theme="dark"] .scalar,
html[data-theme="dark"] figure.chart,
html[data-theme="dark"] .dataset-filters,
html[data-theme="dark"] .feedback-panel,
html[data-theme="dark"] .section-jump,
html[data-theme="dark"] details,
html[data-theme="dark"] .login-option {
  border-color: #283851; background: #152136;
}
html[data-theme="dark"] .table-wrap,
html[data-theme="dark"] .dataset-dialog,
html[data-theme="dark"] .annotation-dialog,
html[data-theme="dark"] .lang-menu,
html[data-theme="dark"] .account-menu {
  border-color: #2a3a54; background: #131e32; color: #e2e8f0;
}
html[data-theme="dark"] .dataset-dialog-head {
  border-bottom-color: #26364f; background: #16233a;
}
html[data-theme="dark"] th {
  border-bottom-color: #2b3c57; background: #192740; color: #cbd5e1;
}
html[data-theme="dark"] td { border-bottom-color: #213048; }
html[data-theme="dark"] tr:nth-child(even) td { background: #162238; }
html[data-theme="dark"] tr:hover td,
html[data-theme="dark"] .dataset-row:hover,
html[data-theme="dark"] .annotation-task-row:hover { background: #1d2d4a; }
html[data-theme="dark"] .btn,
html[data-theme="dark"] #theme-toggle,
html[data-theme="dark"] #lang-toggle,
html[data-theme="dark"] #account-toggle,
html[data-theme="dark"] .section-jump-btn,
html[data-theme="dark"] .back-to-top,
html[data-theme="dark"] .dataset-filter select,
html[data-theme="dark"] .dataset-search,
html[data-theme="dark"] .role-select,
html[data-theme="dark"] .feedback-field input,
html[data-theme="dark"] .feedback-field select,
html[data-theme="dark"] .feedback-field textarea,
html[data-theme="dark"] .annotation-note-input {
  border-color: #324666; background: #18263e; color: #e2e8f0;
}
html[data-theme="dark"] .btn:hover,
html[data-theme="dark"] .section-jump-btn:hover {
  border-color: #5483cc; background: #203252; color: #93c5fd;
}
html[data-theme="dark"] code {
  background: #1d2d47; color: #93c5fd; box-shadow: inset 0 0 0 1px #2f4568;
}
html[data-theme="dark"] .pill {
  border-color: #324b73; background: #1b2c48; color: #93c5fd;
}
html[data-theme="dark"] .pill.pass {
  border-color: #1f5c3e; background: #123324; color: #6ee7b7;
}
html[data-theme="dark"] .annotation-pre {
  border-color: #2d405f; background: #0f1829; color: #e2e8f0;
}
html[data-theme="dark"] .hist-track { background: #22324d; }
html[data-theme="dark"] .account-switch-list {
  border-color: #283851; background: #10192a;
}
html[data-theme="dark"] .lang-option,
html[data-theme="dark"] .account-option,
html[data-theme="dark"] .account-switch-option { color: #cbd5e1; }
html[data-theme="dark"] .lang-option:hover,
html[data-theme="dark"] .account-option:hover,
html[data-theme="dark"] .account-switch-option:hover {
  background: #1e2f4d; color: #fff;
}
html[data-theme="dark"] .link-button { color: #60a5fa; }
html[data-theme="dark"] .ui-toast { background: #2474ff; }
"""

SCRIPT = """
(() => {
  const root = document.documentElement;
  const themeToggle = document.getElementById("theme-toggle");
  const toggle = document.getElementById("lang-toggle");
  const langMenu = document.getElementById("lang-menu");
  const langChoices = [...document.querySelectorAll("[data-lang-choice]")];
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
  const languageKey = sessionKey + "-language";
  const themeKey = sessionKey + "-theme";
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
  let currentUserId = null;
  let feedbackStatusKey = "";
  let feedbackStatusClass = "";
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
        sun.hidden = theme !== "dark";
      }
      if (moon) {
        moon.hidden = theme === "dark";
      }
      const label = theme === "dark"
        ? uiText("Switch to light mode", "切换浅色模式")
        : uiText("Switch to dark mode", "切换深色模式");
      themeToggle.setAttribute("aria-label", label);
      themeToggle.setAttribute("title", label);
    }
  }
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      theme = theme === "dark" ? "light" : "dark";
      saveTheme();
      applyTheme();
    });
  }
  function resetDemoData() {
    try {
      localStorage.removeItem(roleOverrideKey);
      localStorage.removeItem(permissionOverrideKey);
    } catch (error) {
      return;
    }
    const originals = config.users || [];
    for (const user of users) {
      const original = originals.find((item) => item.id === user.id);
      if (!original) {
        continue;
      }
      user.role = original.role;
      user.permission_overrides = Array.isArray(original.permission_overrides)
        ? [...original.permission_overrides]
        : null;
    }
    if (currentUserId && !users.some((user) => user.id === currentUserId)) {
      currentUserId = defaultUserId || (users[0] && users[0].id) || null;
    }
    saveCurrentUser();
    setAccountMenu(false);
    applyAccess();
    showToast(uiText("Demo roles and permissions reset", "已重置示例角色与权限"));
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
    for (const badge of document.querySelectorAll("[data-user-status]")) {
      const targetUser = users.find((item) => item.id === badge.dataset.userStatus);
      const isCurrent = badge.dataset.userStatus === currentUserId;
      const isCustom = targetUser ? !permissionsMatchRole(targetUser) : false;
      const baseText = isCurrent
        ? uiText("Signed in", "已登录")
        : uiText("Available", "可登录");
      badge.textContent = isCustom
        ? baseText + uiText(" | Custom", " | 已自定义")
        : baseText;
      badge.className = "pill" + (isCurrent ? " pass" : "");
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
    const backBtn = document.getElementById("back-to-top");
    if (backBtn) {
      backBtn.textContent = uiText("Back to top", "返回顶部");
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
      } else if (action.dataset.accountAction === "reset") {
        resetDemoData();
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
      let label;
      try {
        await navigator.clipboard.writeText(btn.dataset.copy);
        label = lang === "en" ? "copied" : "已复制";
        showToast(uiText("Copied to clipboard", "已复制到剪贴板"));
      } catch (error) {
        label = lang === "en" ? "copy failed" : "复制失败";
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
    try {
      history.replaceState(null, "", "#" + name);
    } catch (error) {
      window.location.hash = name;
    }
  }
  function ensureSectionJump(panel) {
    if (!panel || panel.querySelector(".section-jump")) {
      return;
    }
    const headings = [...panel.querySelectorAll(".section > h2")];
    if (headings.length < 3) {
      return;
    }
    const jump = document.createElement("div");
    jump.className = "section-jump";
    jump.setAttribute("role", "navigation");
    jump.setAttribute("aria-label", "Section navigation");
    const nav = document.querySelector(".stage-tabs");
    for (const h2 of headings) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "section-jump-btn";
      btn.dataset.en = h2.dataset.en || h2.textContent || "";
      btn.dataset.zh = h2.dataset.zh || h2.textContent || "";
      btn.textContent = lang === "en" ? btn.dataset.en : btn.dataset.zh;
      btn.addEventListener("click", () => {
        const offset = (nav ? nav.offsetHeight : 0) + 14;
        const top = h2.getBoundingClientRect().top + window.scrollY - offset;
        window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
      });
      jump.appendChild(btn);
    }
    panel.prepend(jump);
  }
  const backToTopBtn = document.createElement("button");
  backToTopBtn.id = "back-to-top";
  backToTopBtn.type = "button";
  backToTopBtn.className = "back-to-top";
  backToTopBtn.hidden = true;
  backToTopBtn.textContent = uiText("Back to top", "返回顶部");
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
  loadLanguage();
  loadTheme();
  applyTheme();
  loadRoleOverrides();
  loadPermissionOverrides();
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


def doc_link(label_en: str, label_zh: str, doc: str) -> str:
    en_href = f"../../docs/{doc}.md"
    zh_href = f"../../docs/{doc}.zh.md"
    return link(
        label_en,
        label_zh,
        en_href,
        f'data-en-href="{esc(en_href)}" data-zh-href="{esc(zh_href)}"',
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


def data_table(headers: list[tuple[str, str]], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{bi('span', en, zh)}</th>" for en, zh in headers)
    body = "\n".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="table-wrap">\n<table>\n<tr>{head}</tr>\n{body}\n</table>\n</div>'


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
    return data_table(headers, body)


def render_table(table: dict) -> str:
    columns = list(table["columns"])
    headers = [(str(column["label_en"]), str(column["label_zh"])) for column in columns]
    body = [[_format_table_cell(dict(row), column) for column in columns] for row in table["rows"]]
    return data_table(headers, body)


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
        f"{bi('th', 'Assigned', '分配', 'class=\"num\"')}{bi('th', 'Completed', '已完成', 'class=\"num\"')}"
        f"{bi('th', 'Completion', '完成率', 'class=\"num\"')}{bi('th', 'Quality', '质量', 'class=\"num\"')}"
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
            f'<td data-annotation-status-cell>{status_badge(str(task["status"]))}</td></tr>'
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
        f"{bi('th', 'Progress', '进度', 'class=\"num\"')}{bi('th', 'Reviewer', '审核人员')}"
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
        f"<th{' class=\"num\"' if column.get('format') == 'num' else ''}>"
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
            f"<td>{esc(detail['value'])}</td></tr>"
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
            f'</div></div>'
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
        '<button class="account-option" id="account-reset" type="button" role="menuitem" '
        'data-account-action="reset">'
        f"{bi('span', 'Reset demo roles and permissions', '重置示例角色与权限')}</button>"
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
        f"{bi('p', 'This account has no tab permissions. Grant permissions in People or reset the demo roles and permissions.', '当前账号没有任何标签权限。可在人员管理中授予权限，或重置示例角色与权限。')}"
        '<button class="btn" type="button" data-account-action="reset">'
        f"{bi('span', 'Reset demo roles and permissions', '重置示例角色与权限')}</button>"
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
                f'<span class="pill" data-user-status="{esc(user["id"])}">Available</span>',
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
            section(
                "Personnel management",
                "人员管理",
                user_table,
                "Demo accounts, role assignments and per-user permissions are stored "
                "in browser localStorage; this static dashboard has no server database. "
                "Changes only affect the local demo session.",
                "示例账号、身份分配与人员权限保存在浏览器 localStorage；当前静态 "
                "dashboard 未接入服务端数据库，变更只影响本地示例会话。",
            ),
            section("Role permissions", "身份权限", role_table),
            action_bar(
                [
                    button(
                        "Reset demo roles and permissions",
                        "重置示例角色与权限",
                        'data-account-action="reset"',
                    )
                ]
            ),
        ]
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
    return '<nav class="stage-tabs" role="tablist">\n' + "\n".join(tabs) + "\n</nav>"


def stage_panel(key: str, body: str, active: bool = False) -> str:
    hidden = "" if active else " hidden"
    return (
        f'<section class="stage-panel" id="{key}" role="tabpanel" '
        f'aria-labelledby="tab-{key}" data-stage-panel="{key}"{hidden}>\n'
        f"{body}\n</section>"
    )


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
