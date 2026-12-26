# Smoke test

> 中文版: [smoke-test.zh.md](smoke-test.zh.md)

Local smoke runs one small RTL task through the episode path to validate wiring
and latency magnitude. It does not validate quality gates: pass@k and reward
calibration need corpus scale and compute (`docs/eval-signoff.md`). Three
commands: `make smoke` (golden-patch tier), `make smoke-open100` (the offline
data stage runs 100 real open-source RTL samples), and
`SMOKE_WITH_MODEL=1 make smoke` (one 7B rollout).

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
- Open-source data tier: `make smoke-open100` uses
  `data/smoke/open100_profile.yaml`. The data stage loads 100 real
  SystemVerilog modules from Cores-VeeR-EH1 (Apache-2.0) and pulp-platform/axi
  (Solderpad-0.51), then runs normalize, exact/near dedup, the shared
  deterministic group split and plain SFT views: `100 -> 100 -> 100 ->
  train 96 / val 2 / test 2`. `data/smoke/open100/manifest.json` records source
  URLs, commits, licenses, selection counts and excluded eval benchmarks
  (VerilogEval, RTLLM, CVDP, internal-rtl). This offline tier stops before
  teacher annotation, port alignment, dual-sim verification with the TB
  reliability gate, the rejection-sampled trajectory view and live reward
  checks.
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
- `make smoke-open100` exits 0 offline with the same episode acceptance as
  `make smoke`; its data stage reports
  `raw=100 -> norm=100 -> dedup=100 -> train=96/val=2/test=2` and writes
  `normalized.jsonl`, `deduped.jsonl`, `split-manifest.json` and
  `sft/{train,val,test}.jsonl` under
  `artifacts/smoke-open100/stage_runs/data/`. `tests/test_open100_smoke.py`
  asserts the counts, provenance fields and split manifest.
- `artifacts/smoke/dashboard.html` is a temporary dashboard rendered from the
  run with the fixed title "RTL Coding Agent Dashboard" and the eight-stage
  layout (data / model / training / inference / harness / eval / safety / ops)
  plus ANNOTATION, FEEDBACK, PEOPLE, DOCS and TEST tabs as horizontal clickable tabs
  without stage numbers (one panel visible at a time), a globe icon language menu
  that selects English or 中文, and a person icon account button to the right of
  the globe whose menu carries sign in, switch account with a user list,
  and log out actions. The sign-in dialog
  lists three demo users: Chen Jie (admin), Lin Yu (annotator) and Wang Hao
  (Experiencer). Sessions, role overrides, per-user permissions, user status
  and language choice persist in browser `localStorage`; the static dashboard
  has no server database. The active tab is written to the URL hash and restored on reload;
  sticky tab navigation keeps the active tab in view and aligns the stage panel
  below the tab bar. Role
  defaults: admin lists every tab explicitly; researcher: data, model, training,
  inference, harness, eval, safety, test, docs; operator: inference, harness, eval,
  safety, ops, feedback, test, docs; reviewer: data, annotation, eval, docs;
  annotator: data, annotation, docs; Experiencer: feedback, docs. Personnel management renders one
  editable checkbox per permission per user; role defaults start checked and
  every checkbox can be toggled independently. Each user status is an
  Enabled / Disabled select option; there are no other status values.
  Signing out hides the tabs and shows a sign-in notice; an account whose
  permissions are all removed shows a no-access notice;
  keyboard tab navigation (ArrowLeft / ArrowRight / Home / End).
  The DATA tab shows this run's local data pipeline read from `artifacts/`
  (stage counts, split counts, verified samples), the five-element instruction
  spec manager (`data/instruction-spec.md`), five distribution charts
  (module scope, spec length, design code length, rejection-sampling difficulty and
  tool turns per train task), a filterable sample browser over the verified
  corpus (scope, split and testbench filters with clickable row detail
  dialogs), the mixing table, training data views, the split manifest, the SFT
  train set rows and the RL train pool rows rendered inline. The MODEL tab
  shows YAML training configs plus local OPSD and Model Studio run status, with
  the local OPSD report and training config files rendered inline. The TRAINING
  tab shows the local OPSD smoke report (`artifacts/opd/local/opsd_report.json`). The INFERENCE tab shows serving script defaults, OPD
  rollout settings, launch scripts, the throughput benchmark and the smoke
  report inline. The HARNESS tab shows episode turns, the harness registry,
  tool schemas, episode trace JSON, smoke report and harness source inline. The
  EVAL tab shows baseline suites, the frozen internal benchmark, smoke report
  and eval artifacts inline. The SAFETY tab shows probe values, the
  contamination policy, smoke report and internal benchmark manifest inline.
  The OPS tab shows stage timings, trace spans, verified feedback, telemetry
  services, alert rules, and inline report/telemetry/feedback/Grafana/Prometheus/
  alerts/compose files. Data, model, inference, harness, eval, safety and ops
  panels render artifact and config contents directly in place instead of
  external "open" links.
  The ANNOTATION tab shows this run's annotated and port-aligned tasks. The DOCS
  tab renders `README.md` and `docs/*.md` as grouped bilingual sub-documents
  under System Design and the eight lifecycle stages, with sidebar navigation,
  English / 中文 panels switched by the language menu, and per-document source
  links; it does not embed an iframe or `site/docs.html`.
  The PEOPLE tab (admin only) manages demo user roles with a user table (role
  selector, permissions, status) and a role permission matrix; no account
  switch or logout actions live in PEOPLE. Action buttons copy rerun commands
  and show / hide final RTL and trace JSON.
  The TEST tab renders unit tests as a table with stage, description, test and
  result columns. Each test button is a single `Test` button that copies the
  command and creates a task named `yyyymmdd-hhmm-test`; each result cell is a
  `View` button that opens the matching lifecycle stage view. The initial smoke
  task uses the same timestamp format. The CLI prints its `file://` link to the
  terminal, clickable in modern terminals. The page is regenerated each run and
  git-ignored.
- `site/index.html` and `site/dashboard.html` are committed publishes of the same
  dashboard; `site/docs.html` preserves the previous project homepage as a
  standalone page. Refresh them with `make site-dashboard` after dashboard,
  telemetry, data or training artifact changes.
- The FEEDBACK tab embeds a feedback form that posts to the local collector at
  `http://127.0.0.1:8787/feedback` (`docs/ops-runbook.md`), queues unsent
  submissions in `localStorage` (`rtl-feedback-queue`) for retry, and can
  download the current queue as JSONL; the OPS tab renders verified feedback
  and augmentation state. The form never collects repository credentials; it
  records category, severity, stage, summary, details, expected behavior and
  explicit augmentation consent.
- Alongside the page, `artifacts/smoke/scale-telemetry.json` stores this run's
  local dashboard telemetry (`meta.kind = "actual_local_run"`). Every tab reads
  local artifacts and repository configs: verified corpus and split counts,
  data profile charts, verified-corpus sample browser, mixing table, annotated
  and port-aligned tasks, YAML training configs, local OPSD report, serving
  script defaults and OPD rollout config, smoke episode turns and harness
  registry, baseline suites and frozen internal benchmark, safety probes and
  contamination policy, and ops traces, feedback, stage timings, telemetry
  services and alert rules. No tab uses a fixed-seed reference snapshot or a
  simulation warning.
- Telemetry tables use a standardized keyed schema (`scale-telemetry.json`
  `meta.schema_version = 1`): each table carries `columns` and `rows`, keys
  stay stable across runs while values vary, bilingual cells use `<key>_en` /
  `<key>_zh`, and the renderer enforces the same cell count per row. Table
  content matches the local pipeline, training, evaluation and ops artifacts
  written by the run.
- `SMOKE_WITH_MODEL=1 make smoke` completes within the profile budget (15 min)
  with `SMOKE_MODEL_BASE_URL` set and the sandbox up. First measured local run
  (Apple Silicon, MLX 4bit) finished in 9.9 s: one answer with fenced Verilog,
  no tool calls, live compile + dual-sim reward 0.7 at gate `sim_pass`.
- `--live-sandbox` replays the golden patch against the real tools
  (Icarus / Verilator sim, Yosys synth + STA) instead of the recording.
- Smoke reports wiring success; EVAL baseline suites come from local eval
  artifacts under `artifacts/smoke/stage_runs/eval/`. The dashboard does not
  invent pass@k or reward calibration numbers.

## Docs and code

- `data/smoke/counter8/` - smoke task: `task.json`, `golden_counter8.v`,
  `test_counter8.py` (cocotb ground truth), `recorded_tool_results.json`
- `data/smoke/open100/` - 100 real open-source RTL samples (`raw.jsonl`) with
  source, commit and license metadata (`manifest.json`)
- `data/smoke/smoke_profile.yaml` - default smoke profile
- `data/smoke/open100_profile.yaml` - 100-sample open-source data smoke profile
- `rtlcodingagent/harness/smoke_episode_runner.py` - episode runner
- `rtlcodingagent/harness/smoke_dashboard.py` - HTML dashboard renderer
- `rtlcodingagent/harness/dashboard_visual_components.py` - shared bilingual dashboard components
- `rtlcodingagent/harness/dashboard_actuals.py` - this run's local dashboard telemetry snapshots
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
- `make smoke-open100` exercises only the deterministic half of the data flow.
  `annotate`, `align_ports`, `verify_dual_sim_equivalence`, the
  rejection-sampled trajectory view and the RL task pool need `TEACHER_BASE_URL`
  and a live sandbox.
