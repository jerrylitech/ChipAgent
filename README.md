# RTL Coding Agent

[![CI](https://github.com/jerrylitech/RTLCodingAgent/actions/workflows/ci.yml/badge.svg)](https://github.com/jerrylitech/RTLCodingAgent/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)

English | [中文](README.zh.md)

**A [Coding Agent](https://github.com/jerrylitech/CodingAgent) subproject: an open eight-stage lifecycle for RTL (Verilog / SystemVerilog) code models.**

RTL Coding Agent turns open RTL corpora into verified code models. Every lifecycle stage has
scripts, configs, bilingual design docs, and acceptance criteria in this repository, with
telemetry-first operations.

data -> model -> training -> inference -> harness -> evaluation -> safety -> operations

| Stage | Module | Stack |
|---|---|---|
| Data | `rtlcodingagent/data/` | HF datasets, git, DuckDB + Parquet, MinHash, slang/verible, dual-sim verification; Ray Data distributed funnel |
| Model | `docs/model-selection.md` | MiMo-V2.6-Flash (iteration) / MiMo-V2.6-Pro (production), MIT open weights |
| Training | `rtlcodingagent/train/` | XiaomiMiMo/verl (Ray + FSDP multi-node, Megatron TP/PP/EP for Pro), SFT training set, rejection sampling, on-policy distillation (OPD), GRPO / DAPO, progressive dense rewards (syntax -> function -> PPA) |
| Inference | `rtlcodingagent/serve/` | vLLM OpenAI-compatible server (TP / PP / DP + expert parallel, mp or ray executor), shared by rollout / eval / consumers |
| Harness | `rtlcodingagent/harness/`, `rtlcodingagent/sandbox/` | multi-harness registry (our loop, mimoagent, pi, mini-swe-agent) over one EpisodeTrace, Docker EDA sandbox (Icarus + Verilator + cocotb + Yosys + OpenSTA) |
| Evaluation | `rtlcodingagent/eval/` | VerilogEval, RTLLM, CVDP (open split), pass@k reporter with failure attribution |
| Safety | `docs/safety-playbook.md` | pre-release red/blue gates: reward hacking, verifier loopholes, hardware Trojans, contamination checks; layered gates, every attack becomes a regression test |
| Operations | `rtlcodingagent/telemetry/`, `rtlcodingagent/dashboard/` | OpenTelemetry, Prometheus, Grafana, trace store, eight-stage smoke dashboard with annotation / feedback / smoke tabs, local feedback collector, data / eval kanban, release gates |

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make sandbox-build     # build the EDA sandbox image
SANDBOX_REPLICAS=4 make sandbox-up   # verification replica pool
make telemetry-up      # collector + prometheus + pushgateway + grafana
make serve             # vLLM endpoint on :8000 (TENSOR_PARALLEL_SIZE / ENABLE_EXPERT_PARALLEL)
make data              # single-node funnel: ingest -> ... -> split -> distilled views
make cluster-up        # KubeRay cluster (or deploy/ray/node.sh on each VM)
make data-ray          # distributed funnel on Ray Data
make train-sft         # verl SFT on the SFT training set (plain + rejection-sampled trajectory); make ray-sft for multi-node
make serve-teacher     # OPD teacher endpoint on :8001
make opd-audit         # student-teacher KL gap: decide whether OPD is worth compute
make train-opd         # on-policy distillation: dense teacher KL + progressive outcome reward
make train-grpo        # verl GRPO with verifiable rewards (2 nodes); train-grpo-pro: Megatron 8 nodes
make eval              # pass@k suites + reporter + regression gate
make dashboard         # Streamlit kanban: data funnel, eval leaderboard, bad cases
make smoke             # CPU smoke episode + eight-stage dashboard with annotation / feedback tabs (golden tier)
make smoke-open100     # offline data-stage smoke on 100 real open-source RTL samples
make internal-benchmark   # regenerate the frozen internal benchmark manifest
SMOKE_WITH_MODEL=1 make smoke   # opt-in model tier
make test lint typecheck   # CPU-only checks: lint, types, unit tests
```

`make test lint typecheck` and `make smoke` run on CPU. The smoke runner writes
`artifacts/smoke/dashboard.html` (eight-stage bilingual dashboard with ANNOTATION,
FEEDBACK, PEOPLE, SMOKE and DOCS tabs, an account menu with demo sign-in, account switching
and role-based tab access, this run's local telemetry, and bilingual documentation sub-documents); the FEEDBACK tab posts to the local
feedback collector
(`python -m rtlcodingagent.harness.user_feedback_collector serve`,
`http://127.0.0.1:8787/feedback`). Verified consenting submissions export as augmentation
candidates. Training and serving configs are plan artifacts; CI runs CPU tests only.

Step-by-step walkthrough with checks and troubleshooting: `docs/tutorial.md` and the
project homepage. Cluster topology and sizing: `docs/distributed.md`.

None of the commands above require commercial EDA licenses. Commercial tools (VCS / Design
Compiler / PrimeTime / UVM simulators) are supported through the adapter contract in
`docs/eda-semantic-delta.md`.

## Design docs

- `docs/engineering-challenges.md` - per-stage engineering difficulties and
  pain points, key design judgments, human/AI split, acceptance criteria
- `docs/architecture.md` - components, rollout/verification/training decoupling, sync vs async
- `docs/distributed.md` - Ray cluster topology, parallelism axes, sizing math, failure modes
- `docs/tutorial.md` - full walkthrough: clone -> sandbox -> data -> SFT/OPD/RL -> eval -> ops
- `docs/model-selection.md` - two-line bases, teacher tiers, distillation legality, Pro/Flash relationship
- `docs/training-objectives.md` - SFT / OPD / RLVR ladder, KL formulation, multi-harness
  RLVR, MiMo component stack, ablations
- `docs/reward-design.md` - progressive dense reward ladder, anti-hacking, calibration
- `docs/data-spec.md` - sample schema, port metadata, PPA constraints, splits, SFT distilled views
- `docs/data-splits.md` - task split manifest, difficulty and module fields, dataset reuse rules
- `docs/scale-and-units.md` - units doctrine and per-stage volume targets
- `docs/dataset-budget.md` - subset statistics estimates (rows, tokens, storage, per-sample sizes) and mixing ratios
- `docs/eda-semantic-delta.md` - open vs commercial EDA semantics, adapter contract
- `docs/ops-runbook.md` - telemetry, SLOs, retention, bad-case mining and response ladder, feedback collection, pre-launch checklist, release gates
- `docs/safety-playbook.md` - pre-release red/blue gates, reward-hacking probes, release gates
- `docs/ic-task-taxonomy.md` - flow-to-task method and the DE/DV/DFT/SYN/STA/PD/K-lib/IP catalog
- `docs/context-ontology.md` - ontology, context packs, skill registry, tool contracts
- `docs/eval-signoff.md` - coverage instrumentation and the open-flow signoff proxy gate
- `docs/trajectory-schema.md` - six-segment trajectories incl. engineer corrections
- `docs/smoke-test.md` - local smoke episode: seeded counter task, golden vs 7B rollout tiers, acceptance criteria

Every doc has a Chinese counterpart (`*.zh.md`).

## References

- Xiaomi LLM-Core Team. "MiMo-V2.6: Scaling Reinforcement Learning Towards
  Self-Improvement." arXiv:2610.11959 (2026). Cited for groupwise agentic grading,
  multi-layer reward-hacking defense and async RL topology
  (`docs/reward-design.md`, `docs/distributed.md`).
- Xiaomi LLM-Core Team. "MiMo-V2-Flash Technical Report." arXiv:2601.02780 (2026).
  Cited for MOPD (multi-teacher on-policy distillation) objectives
  (`docs/training-objectives.md`).
- [XiaomiMiMo/mimoagent](https://github.com/XiaomiMiMo/mimoagent). Cited for the
  multi-harness rollout design: white-box loops and black-box coding CLIs composed over one
  task / environment contract (`rtlcodingagent/harness/harness_registry.py`).
- [XiaomiMiMo/MiMo-V2.6-RL-oss](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss)
  (Apache-2.0). Cited for the RL row contract (`agent_name`, `reward_model`, `instance_json`),
  per-instance Docker environments and rule-style verifiers (`docs/data-spec.md`);
  the dataset itself has no RTL tasks.

The red/blue safety playbook (`docs/safety-playbook.md`) passes before release; canary and
rollback gates then run in Ops.

## Consumers

Third-party coding agents consume the served endpoint as ordinary clients:

- `consumers/pi-demo/` — [Pi](https://github.com/earendil-works/pi) (MIT): OpenAI-compatible provider config
- `consumers/codex-demo/` — [Codex](https://github.com/openai/codex) (Apache-2.0): custom `model_providers` config
- `consumers/claude-code-demo/` — [Claude Code](https://github.com/anthropics/claude-code): Anthropic Messages route on the same endpoint
- `consumers/mimo-code-demo/` — [MiMo Code](https://github.com/XiaomiMiMo/MiMo-Code): Custom Provider config
- `consumers/deepseek-harness-demo/` — [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (MIT): custom OpenAI-compatible provider in `cordis.patch.yml`

Pi is also one optional black-box harness among several in multi-harness RL
(`rtlcodingagent/harness/harness_registry.py`); no component depends on a single consumer.

## License

MIT - see [LICENSE](LICENSE). Referenced model weights keep their own licenses
(see `docs/model-selection.md`).
