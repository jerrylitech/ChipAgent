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
- `SMOKE_WITH_MODEL=1 make smoke` completes within the profile budget (15 min)
  with `SMOKE_MODEL_BASE_URL` set and the sandbox up.
- `--live-sandbox` replays the golden patch against the real tools
  (Icarus / Verilator sim, Yosys synth + STA) instead of the recording.
- Smoke reports wiring success. It never reports pass@k or reward calibration.

## Docs and code

- `data/smoke/counter8/` - smoke task: `task.json`, `golden_counter8.v`,
  `test_counter8.py` (cocotb ground truth), `recorded_tool_results.json`
- `data/smoke/smoke_profile.yaml` - smoke profile
- `rtlcodingagent/harness/smoke_episode_runner.py` - episode runner
- `tests/test_smoke_episode_runner.py` - golden-tier acceptance tests
- `docs/reward-design.md` (reward ladder contract), `docs/eval-signoff.md`
  (what smoke does not measure), `docs/model-selection.md` (smoke model tier)

## Known gaps

- The model tier is planned until the first measured run; its endpoint and
  rollout path are unexercised by CI.
- Recorded tool results are fixtures, not measurements. The live-sandbox tier
  measures the real toolchain but needs Docker.
- One task (counter8) only. Coverage lives in the eval suites.
