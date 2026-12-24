# Smoke test

> 中文版: [smoke-test.zh.md](smoke-test.zh.md)

Local smoke runs one small RTL task through the episode path to validate wiring
and latency magnitude. It does not validate quality gates: pass@k and reward
calibration need corpus scale and compute (`docs/eval-signoff.md`). Two
commands: `make smoke` (golden-patch tier) and `SMOKE_WITH_MODEL=1 make smoke`
(one 7B rollout).

## Challenges and pain points

- The episode path spans the agent loop, the tool-call contract, the sandbox
  (Icarus / Verilator / Yosys) and the reward ladder. A fresh clone cannot
  verify all of it without Docker and a model server.
- Quality (pass@k) needs corpus scale and compute; one task cannot speak for it.
- The reward ladder has a fixed contract: task top module, dual-simulator
  agreement, PPA targets. A wiring regression there is silent unless something
  replays a known-good patch.
- Model rollouts are slow and nondeterministic. Mixing them into CI makes CI
  flaky.

## Key design judgments

- Golden tier by default: the recorded golden patch runs through the real
  reward ladder (syntax -> dual-sim function -> PPA) with recorded sandbox
  results (`data/smoke/counter8/recorded_tool_results.json`). Pure CPU, no
  Docker, no downloads. The recording is fixture data, not measurements.
- Model tier opt-in: `SMOKE_WITH_MODEL=1 make smoke` runs one rollout of
  Qwen2.5-Coder-7B-Instruct 4bit through the real agent loop against an
  OpenAI-compatible endpoint (`SMOKE_MODEL_BASE_URL`); tool calls then hit the
  live sandbox (`make sandbox-up`). 15 min budget
  (`data/smoke/smoke_profile.yaml`).
- Smoke task: an 8-bit counter (`data/smoke/counter8/`). The task carries its
  top module (`extra_info.top`) and the reward ladder forwards it to the
  sandbox; the cocotb 2.0 testbench is the task ground truth and exercises both
  simulators.
- The EpisodeTrace JSON is the wiring contract: `task_id`, `turns`, `final_rtl`,
  `reward`, `gate`. Acceptance asserts the ladder reached the `ppa` gate and
  the golden reward (1.0 with the recorded fixtures).
- Quality thresholds never gate a smoke run; pass@k stays in the eval suites.

## Human / AI split

- Human: run `make smoke` on a fresh clone; in the model tier, read the
  generated RTL and decide whether the rollout is worth the real eval suites;
  refresh the recorded fixtures after intentional reward-ladder changes.
- AI: maintain the smoke task, the recorded fixtures and the acceptance
  assertions; keep the profile aligned with public model specs.

## Expected outcomes and acceptance criteria

- `make smoke` exits 0 offline: reward 1.0, gate `ppa`, tool calls recorded with
  `top == counter8`. The test suite (`tests/test_smoke_episode_runner.py`)
  asserts the same set on every `make qa`.
- `artifacts/smoke/` contains `episode-trace.json` and `smoke-report.json` with
  wall-clock duration and the tool-call log.
- `artifacts/smoke/dashboard.html` is a temporary dashboard rendered from the
  run with the fixed title "RTL Coding Agent Dashboard" and the eight-stage
  layout (data / model / training / inference / harness / eval / safety / ops)
  plus ANNOTATION, FEEDBACK, PEOPLE and SMOKE tabs as horizontal clickable tabs
  without stage numbers (one panel visible at a time), a globe icon language menu
  that selects English or 中文, and a person icon account button to the right of
  the globe whose menu carries sign in, switch account with a user list,
  log out, and reset demo roles and permissions actions. The sign-in dialog
  lists three demo users: Chen Jie (admin), Lin Yu (annotator) and Wang Hao
  (Experiencer). Sessions, role overrides, per-user permissions and language
  choice persist in browser `localStorage`; the static dashboard has no server
  database. The active tab is written to the URL hash and restored on reload;
  sticky tab navigation keeps the active tab in view and aligns the stage panel
  below the tab bar. Role
  defaults: admin lists every tab explicitly; researcher: data, model, training,
  inference, harness, eval, safety, smoke; operator: inference, harness, eval,
  safety, ops, feedback, smoke; reviewer: data, annotation, eval; annotator:
  data, annotation; Experiencer: feedback. Personnel management renders one
  editable checkbox per permission per user; role defaults start checked and
  every checkbox can be toggled independently.
  Signing out hides the tabs and shows a sign-in notice; an account whose
  permissions are all removed shows a no-access notice with a reset button;
  keyboard tab navigation (ArrowLeft / ArrowRight / Home / End).
  The DATA tab carries the dataset profile, filterable sample browser with
  reviewer filter, reviewer / review metadata and clickable row detail dialogs.
  The ANNOTATION tab carries the annotation platform where selecting an annotator
  or role shows annotation members and task completion. The OPS tab carries the
  feedback dashboard and operations metrics. The PEOPLE tab (admin only) manages
  demo user roles with a user table (role selector, permissions, status) and a
  role permission matrix; no account switch or logout actions live in PEOPLE. Action buttons copy rerun commands, open
  artifacts, and show / hide final RTL and trace JSON.
  The SMOKE tab aggregates each stage's single-run smoke result and carries one
  run button per stage. The CLI prints its `file://` link to the terminal,
  clickable in modern terminals. The page is regenerated each run and
  git-ignored.
- `site/dashboard.html` is a committed demo snapshot of the same dashboard
  linked from the Dashboard tab on the project site; refresh it with
  `make site-dashboard` after dashboard or telemetry changes.
- The FEEDBACK tab embeds a feedback form that posts to the local collector at
  `http://127.0.0.1:8787/feedback` (`docs/ops-runbook.md`), queues unsent
  submissions in `localStorage` (`rtl-feedback-queue`) for retry, and can
  download the current queue as JSONL; the OPS tab renders the feedback
  dashboard with submission, verification and augmentation counts. The form
  never collects repository credentials; it records category, severity, stage,
  summary, details, expected behavior and explicit augmentation consent.
- Alongside the page, `artifacts/smoke/scale-telemetry.json` is written as a
  deterministic reference-scale snapshot (seed `20261224`, 60,000 sampled
  episodes, 24 h window) grounded in `data/dataset-budget.yaml` and the docs.
  Each tab renders its reference metrics, and the SMOKE tab renders the local
  run evidence separately:
  data subsets/multi-distribution profile/filterable sample browser with
  reviewer filter/funnel/mixing (token length, task type, difficulty, subset
  kind; clickable sample metadata dialogs; funnel stages render green kept bars
  and red dropped bars, each followed by its numeric count, with kept counts
  decreasing layer by layer), annotation platform, model
  management table (one row per checkpoint: status, base / license, intended
  use, training, eval evidence, limitations, safety gates, artifact, owner /
  status), training TensorBoard scalar cards (SFT loss, LR, grad norm,
  tokens/s, MFU, GPU utilization/memory; GRPO reward, policy loss, KL, clip
  ratio, entropy, response length, pass rate, rollout tokens/s, sandbox p95)
  with sparklines and checkpoints, inference p50/p95/p99/max latency tables
  (TTFT, sandbox sim walltime, queue wait, episode duration), histograms and
  24 h series, harness orchestration/tools (tool metrics and tool-call
  contract)/memory (static memory specs and checklists plus dynamic memory
  stores)/MCP/Skill/bad-case clusters, eval pass@k and
  pass@1 trends, automated failure analysis (preflight flags, fault split,
  failure modes, evidence receipts, repair routes) and failure detector
  quality, coverage/signoff and PPA, safety gates and red-team suites, and ops
  SLIs/SLOs, alerts with owners, flywheel operations, service health,
  resources, 24 h charts, retention and rollback.
- Telemetry tables use a standardized keyed schema (`scale-telemetry.json`
  `meta.schema_version = "1"`): each table carries `columns` and `rows`, keys
  stay stable across runs while values vary, bilingual cells use `<key>_en` /
  `<key>_zh`, and the renderer enforces the same cell count per row. Table
  content is aligned with `docs/engineering-challenges.md` per stage: the seven
  documented funnel stages and data four-tuple, pinned model manifest and
  tool-call contract, dual-sim tripwire and pre-registered ablation matrix,
  sandbox HTTP contract and semantic mode, six-segment trajectory and
  memory/MCP/skill registry/tool contract layers, fresh benchmark clones and labelled signoff proxy,
  provenance and accepted-attack regression episodes, alert ownership, user
  feedback counts with verification status, and one full loop trace.
- `SMOKE_WITH_MODEL=1 make smoke` completes within the profile budget (15 min)
  with `SMOKE_MODEL_BASE_URL` set and the sandbox up. First measured local run
  (Apple Silicon, MLX 4bit) finished in 9.9 s: one answer with fenced Verilog,
  no tool calls, live compile + dual-sim reward 0.7 at gate `sim_pass`.
- `--live-sandbox` replays the golden patch against the real tools
  (Icarus / Verilator sim, Yosys synth + STA) instead of the recording.
- Smoke reports wiring success. It never reports pass@k or reward calibration;
  those appear only in the deterministic reference-scale snapshot, which is
  planning evidence, not a production run.

## Docs and code

- `data/smoke/counter8/` - smoke task: `task.json`, `golden_counter8.v`,
  `test_counter8.py` (cocotb ground truth), `recorded_tool_results.json`
- `data/smoke/smoke_profile.yaml` - smoke profile
- `rtlcodingagent/harness/smoke_episode_runner.py` - episode runner
- `rtlcodingagent/harness/smoke_dashboard.py` - HTML dashboard renderer
- `rtlcodingagent/harness/dashboard_visual_components.py` - shared bilingual dashboard components
- `rtlcodingagent/harness/dashboard_telemetry.py` - deterministic reference-scale telemetry
- `rtlcodingagent/harness/user_feedback_collector.py` - local feedback HTTP collector, verification CLI and augmentation export
- `tests/test_smoke_episode_runner.py` - golden-tier acceptance tests
- `docs/reward-design.md` (reward ladder contract), `docs/eval-signoff.md`
  (what smoke does not measure), `docs/model-selection.md` (smoke model tier),
  `docs/context-ontology.md` (memory, MCP, skills and tool contract)

## Known gaps

- The model tier endpoint and rollout path are unexercised by CI. A measured
  run may take no tool-call turns; reward still executes compile + dual sim
  live. PPA is off by default (`REWARD_USE_PPA=0`) in the model tier.
- Recorded tool results are fixtures, not measurements. The live-sandbox tier
  measures the real toolchain but needs Docker.
- One task (counter8) only. Coverage lives in the eval suites.
