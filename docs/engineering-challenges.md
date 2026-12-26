# Engineering challenges

> 中文版: [engineering-challenges.zh.md](engineering-challenges.zh.md)

The repository defines an open lifecycle for RTL / IC design agents: it turns
open RTL corpora and open EDA flows into a chip-design agent — specification in, synthesizable RTL and verified
testbenches out, with PPA and signoff-style evidence attached. The coverage
center of gravity is DE / DV with SYN / STA through the open flow; DFT, PD,
K-library and IP-custom tasks are catalogued with explicit readiness states.

This doc records, for each lifecycle stage (data -> model -> training ->
inference -> harness -> eval -> safety -> ops), five things: the engineering
difficulties and pain points, the key design judgments we made against them,
how work splits between humans and AI, the expected outcome with acceptance
criteria, and where each item lives in the repo. Thresholds stated here are
contracts the first runs must report against, not results already achieved.

## 1 / DATA - a funnel where every label is expensive

### Challenges and pain points

- **Small, narrow public corpora.** Public RTL datasets are hundreds-to-
  thousands scale with heavy stylistic overlap; module families cluster
  (arithmetic, FSM, bus, memory) and benchmark suites double as eval — any
  leak inflates pass@k and silently kills the model's real value.
- **Labeling costs compute.** Correctness needs simulation; PPA needs
  synthesis + STA; equivalence needs a second simulator. A "cheap" sample
  that claims verification is either unverified or a lie.
- **Alignment is fiddly.** Spec paragraphs, RTL ports and testbench signals
  must agree on names, widths and semantics; one misaligned port meta poisons
  both SFT demonstrations and RL verifiable rewards.
- **Difficulty distribution is the real gap.** pass@k saturates on easy tasks;
  a pool without difficulty stratification trains a model that only does easy
  tasks. Diversity (module families, spec styles), accuracy (verified vs
  claimed), difficulty distribution and task coverage must be measured per
  release — not assumed.
- **SFT and RL want different slices.** SFT wants plain spec-to-RTL pairs plus
  rejection-sampled teacher trajectories; RL wants a verifiable task pool with
  difficulty spread. One pool serving both starves one of them.

### Key design judgments

- **Seven funnel stages with counters**: `ingest -> normalize -> deduplicate
  -> annotate -> align_ports -> verify_dual_sim_equivalence -> split`, with
  `funnel_counters.py` making every published rate recomputable.
- **Dual-sim equivalence is a data gate.** A sample is marked
  verified only when two independent simulators agree (`verify_dual_sim_equivalence.py`);
  disagreement quarantines the sample and increments a `DISAGREE` counter.
- **Teacher-generated annotations are proposals.** `annotate.py` lets a
  teacher LLM draft specs and testbenches; deterministic simulators decide
  whether the draft is true.
- **One normalized pool, generated views**: `build_sft_views.py` (plain and
  rejection-sampled trajectory views), `build_sft_train_set.py` (SFT training
  set), and `build_rl_task_pool.py` (RL contract) — all traceable to a
  release, none hand-edited.
- **TB reliability is a gate, not a sample filter**: a testbench enters the pool
  only after dual-sim agreement on the reference RTL, Verilator branch/toggle
  coverage, and operator-mutant kill rate (`tb_reliability.py`).
- **Module scope and empirical difficulty are separate fields**: `module_scope`
  comes from RTL module declarations; `difficulty` is derived from model pass
  rate or reward distribution (`task_difficulty.py`), never from structure or
  timing labels. `task_split.py` freezes one task-level train/val/test manifest
  shared by SFT, OPD and RL (`docs/data-splits.md`).
- **Data value is a measured four-tuple per release**: diversity (module-
  family and style spread), accuracy (dual-sim verified rate), difficulty
  distribution (empirical buckets from rollout evidence), task coverage (task
  type x direction matrix from the task taxonomy).

### Human / AI split

- **Human owns** corpus admission and licensing (`rtlcodingagent/data/sources.yaml`),
  the task taxonomy slices, and the difficulty rubric sign-off.
- **Automation owns** funnel stages, dedup, dual-sim verification and
  counters; the teacher LLM proposes annotations, deterministic tools decide.

### Expected outcomes and acceptance criteria

- Zero benchmark leakage into any training pool (contamination gate before
  training); every pool row traces to a release version.
- Per-stage kept/dropped counters reproduce every published rate
  (`docs/scale-and-units.md` doctrine).
- SFT rows are dual-sim verified before admission; RL rows carry verifiable
  correctness criteria; the four-tuple (diversity / accuracy / difficulty /
  coverage) is reported per release.
- SFT / RL views generated, never hand-edited.

### Related docs and code

`docs/data-spec.md`, `docs/scale-and-units.md`, `docs/ic-task-taxonomy.md`;
`rtlcodingagent/data/` (funnel stages, `build_sft_views.py`,
`build_rl_task_pool.py`, `tb_reliability.py`, `funnel_counters.py`, `sources.yaml`).

## 2 / MODEL - HDL semantics

### Challenges and pain points

- **Code LLMs are software-native, HDL-fluent only after training.** Blocking
  vs non-blocking assignment, clock domains, reset semantics and timing
  closure reasoning are not what pretraining rewarded; a fluent wrong Verilog
  is worse than a clumsy right one because it compiles.
- **Thinking on/off is a real trade.** Multi-step verification reasoning
  benefits from a thinking mode; latency and trace readability suffer. The
  switch must be an ablation dimension.
- **On-policy distillation can inherit the teacher's sins.** Teacher traces
  that pass one simulator but fail the other must never be distilled;
  otherwise the student learns the disagreement.

### Key design judgments

- **Pinned open bases with ablation switches** (MiMo-V2.6-Flash / Pro
  strategy in `docs/model-selection.md`): name, revision and license recorded;
  thinking-mode and scale are first-class ablation axes.
- **OPD is a gated ladder rung**: `on_policy_distillation.py`
  distills only verified traces; KL math unit-tested.
- **Tool input goes through contracts.** All model outputs that reach EDA tools go
  through `tool_call_schema.py` (`ToolCall` / `ToolReturn` / `EpisodeTrace`);
  a model never speaks directly to a shell.

### Human / AI split

- **Human owns** base + license decisions, the ablation switch matrix and
  scale/unit budgets. **AI owns** generating RTL, testbencks and fixes;
  deterministic compile / sim / STA decide truth.

### Expected outcomes and acceptance criteria

- Every model carries name, revision, license and SHA-256 in configs.
- OPD runs only on verified traces; KL and gate behavior unit-tested
  (`tests/test_on_policy_distillation.py`).
- pass@k on recordable baselines is non-regressive when a base or switch
  changes (`gate()` contract).

### Related docs and code

`docs/model-selection.md`, `docs/scale-and-units.md`;
`rtlcodingagent/train/on_policy_distillation.py`, `rtlcodingagent/harness/tool_call_schema.py`.

## 3 / TRAINING - verifiable but gameable rewards

### Challenges and pain points

- **RTL reward hacking is concrete**: hard-coding the expected testbench
  output, overfitting to the visible TB, lint-gaming, PPA tuning that breaks
  function. Simulation is ground truth but slow; the temptation is to trust
  proxies.
- **Credit assignment over long tool episodes.** A typical episode loops
  compile -> lint -> sim -> fix many times; the final reward alone never says
  which loop step earned or lost the task.
- **PPA is meaningless without function.** A faster design that computes the
  wrong thing is worthless; PPA rewards must be gated behind function passes
  or the policy will buy PPA with correctness.
- **Stage-differentiated data.** SFT takes clean verified demonstrations and
  rejection-sampled teacher trajectories; RLVR takes verifiable tasks with
  empirical difficulty spread; each consumes its own view from the same release
  and split manifest.

### Key design judgments

- **A progressive reward ladder**: syntax (iverilog / verilator-lint pass
  average) -> function (dual-sim pass-fraction mean, including disagreement)
  -> PPA (Yosys / OpenSTA, target-relative, gated behind both simulators
  passing, cached). Layered score `R = 0.2 * S_syn + 0.5 * S_fun + 0.3 * S_ppa`,
  weights via `REWARD_W_*`.
- **Disagreement is a safety tripwire**: dual-sim verdict mismatch keeps the
  averaged function score but sets stage `disagree`, blocks PPA and the OPD
  KL bonus, and increments `DISAGREE` (`rtlcodingagent/train/reward.py`); the
  disagreement rate is watched as a reward-hacking alarm (< 1% target).
- **Ladder of training stages**: SFT (including the rejection-sampled trajectory
  view) -> OPD -> RLVR (GRPO / DAPO configs), with a pre-registered ablation matrix
  holding data, harness and eval constant (`docs/training-objectives.md`).
- **Process credit at the segment level**: tool_feedback and
  engineer_corrections segments carry the evidence for process rewards;
  outcome rewards alone are not enough for multi-step debugging episodes.

### Human / AI split

- **Human owns** reward weights, baseline sign-off, the ablation matrix and
  acceptance of every mined bad case. **AI owns** rollouts and candidate
  generation; deterministic simulators and `gate()` decide promotion.

### Expected outcomes and acceptance criteria

- Reward arithmetic unit-tested: syntax two-tool mean, dual-sim disagreement
  averaging with PPA blocked, PPA gating, cache behavior (`tests/test_reward.py`).
- No promotion without `pass_at_k_reporter.gate()` non-regression vs the
  recorded baseline; zero regression is a hard gate.
- Dual-sim disagreement rate under threshold; every disagreement trace lands
  in the bad-case kanban, not deleted.

### Related docs and code

`docs/training-objectives.md`, `docs/reward-design.md`;
`rtlcodingagent/train/reward.py`, `rtlcodingagent/train/configs/` (sft / opd /
grpo / grpo_pro / dapo), `rtlcodingagent/eval/pass_at_k_reporter.py`.

## 4 / INFERENCE - EDA wall-clock dominates

### Challenges and pain points

- **Tool latency dominates.** Compile / sim / PPA runs eat
  the wall clock; an agent rollout is only as fast as its slowest sandbox
  call, and timeouts masquerade as model failures.
- **Cluster and license reality.** Rollouts need a compute cluster; commercial
  EDA licenses (if any) serialize what the cluster could parallelize; the
  open flow (Icarus / Verilator / Yosys / OpenSTA) must stay the reproducible
  default.
- **Semantic drift between open and commercial EDA.** The same RTL can score
  differently under different tool semantics; silently mixing them poisons
  every number.

### Key design judgments

- **Sandbox as a closed HTTP contract**: `sandbox/server.py` exposes only
  `/compile`, `/sim`, `/ppa`; it writes and runs `sta.tcl` itself (Tcl lives
  in the tool layer; the agent never free-form shells).
- **Explicit semantic mode**: `docs/eda-semantic-delta.md` defines the open
  vs commercial semantic delta and the adapter contract (`semantic_mode`),
  so tool identity is recorded with every score.
- **Serving topology is plan-first**: Ray / verl / vLLM rollout-trainer split
  with a sandbox pool (`docs/distributed.md`, `deploy/ray/`); throughput
  targets counted in the scale-and-units doctrine, not guessed.

### Human / AI split

- **Human owns** the tier/topology decision, cluster and license accounting,
  timeout budgets. **AI owns** making tool calls inside the contract; the
  sandbox decides what actually ran.

### Expected outcomes and acceptance criteria

- Sandbox endpoints deterministic and side-effect-bounded; arbitrary shell
  impossible by construction.
- Every score records tool identity + `semantic_mode`; semantic-delta
  expectations tested.
- Rollout throughput and cost reported per the `docs/scale-and-units.md`
  units.

### Related docs and code

`docs/distributed.md`, `docs/eda-semantic-delta.md`, `docs/scale-and-units.md`;
`rtlcodingagent/sandbox/` (server / client / Dockerfile / `Makefile.cocotb` /
`pdk/`), `rtlcodingagent/serve/`, `deploy/ray/`.

## 5 / HARNESS - turning tacit engineering into contracts

### Challenges and pain points

- **Tacit knowledge is the bottleneck.** What a DE / DV engineer "just knows"
  — which checks matter, what a spec implies, when a failing TB means the DUT
  is wrong — must become explicit task definitions: one input, one output,
  one correctness criterion per task, selected for being high-frequency,
  high-valuable and verifiable.
- **Context is versioned state.** Spec, design stage, data
  versions, flow dependencies and historical issues change over a project;
  a context architecture (ontology / context-pack / memory / MCP gateway /
  skill-registry / tool-contract) must track them or the agent reasons over
  stale truth.
- **The trajectory chain must be one contract.** Task — Context — agent
  actions — tool feedback — engineer corrections — engineering outcome must be
  the same serialization for simulated episodes and real corrections, or
  mining and training read different worlds.
- **Framework churn must not move the contract.** Agent loops change fashion
  (own loop, mimoagent, pi, mini-swe-agent); the episode contract must survive
  all of them.

### Key design judgments

- **Six-segment trajectory as the single contract**
  (`docs/trajectory-schema.md`): `task`, `context_snapshot`, `actions`,
  `tool_feedback`, `engineer_corrections`, `outcome`, with `EpisodeTrace`
  (`rtlcodingagent/harness/tool_call_schema.py`) as the code-side carrier.
  `engineer_corrections` is a first-class segment — cross-team knowledge
  lands in the data, not in a chat log.
- **IC Task definition is the unit of everything**: every task in
  `docs/ic-task-taxonomy.md` carries explicit input / output / correctness
  criterion across the DE / DV / DFT / SYN / STA / PD / K-library / IP
  directions, each with a readiness state and known gaps.
- **Context and tools**
  (`docs/context-ontology.md`): ontology for project entities (spec, design
  stage, data versions, flow deps, historical issues), context-packs for
  retrieval, five memory stores with engineer signoff, an MCP gateway with
  scoped servers and pinned schemas, a skill registry including the
  `phamcuong21478/rtl-skills` (Apache-2.0) RTL/EDA workflow skills, and
  tool-contracts for every callable.
- **Multi-harness registry**: `harness_registry.py` runs the same contract
  under several agent loops; `pass_at_k_runner.py` treats the harness as a
  measurable component.
- **Platform integration is wiring.** The IC agent product sits
  on top of ordinary engineering systems:

| Platform | Where it is wired |
|---|---|
| Project management | bad-case kanban `rtlcodingagent/dashboard/app.py`, issue links in trajectories |
| EDA flow | `rtlcodingagent/sandbox/` (`/compile` `/sim` `/ppa`), `Makefile.cocotb` |
| Compute clusters | `deploy/ray/` (cluster.yaml / node.sh / job.sh) |
| License | `sources.yaml` corpus terms, model licenses, PDK liberty provenance |
| Git | release-tag pinning (`docs/ops-runbook.md`) |
| Quality checks | dual-sim equivalence, coverage + signoff gates |
| Data platform | Parquet views, `funnel_counters.py` rates |

### Human / AI split

- **Human owns** which tasks get defined (frequency / value / verifiability
  triage), ontology changes, sandbox isolation, and every
  `engineer_corrections` entry. **AI owns** planning, tool selection and
  recovery inside the contract; its episodes are review candidates, never
  verified by default.

### Expected outcomes and acceptance criteria

- Every catalogued task has explicit input / output / correctness criterion and
  a readiness state; roadmap tasks say so.
- Every episode serializes to the six segments regardless of harness;
  corrections land in `engineer_corrections` of the same schema.
- Every score is attributable to a `context_snapshot` — no reasoning over
  unversioned state.

### Related docs and code

`docs/ic-task-taxonomy.md`, `docs/trajectory-schema.md`,
`docs/context-ontology.md`, `docs/architecture.md`;
`rtlcodingagent/harness/` (agent_loop, harness_registry, tool_call_schema,
tool_registry, pass_at_k_runner).

## 6 / EVAL - correctness at multiple layers

### Challenges and pain points

- **"Correct" is layered**: it compiles != it functions != it meets timing.
  A benchmark score that mixes layers hides the failure mode you needed to
  see; pass@k alone saturates and leaks.
- **PPA is node-relative.** Absolute area / frequency numbers are
  meaningless across targets; only target-relative scoring with caching is
  comparable — and cache invalidation bugs look like model regressions.
- **Coverage is a quality standard.** Line / toggle /
  functional-bin coverage of the verification collateral is what a signoff
  engineer reads first; an agent that ships untested RTL is worse than one
  that refuses.
- **Signoff has no public oracle.** True signoff needs commercial flows and a
  real PDK; a proxy (lint-clean + STA setup/hold >= 0) is valid only if it
  is labelled a proxy.

### Key design judgments

- **Benchmark adapters clone fresh at eval time**: VerilogEval, RTLLM, CVDP
  (`eval_only`) via `benchmark_adapters.py`; training pools never contain
  benchmark rows (contamination gate in the data stage).
- **Three-level quality bar**: `pass@k` for comparability, coverage gates for
  verification quality (line >= 90%, toggle >= 80%, bins >= 95%, zero
  regression), and an explicitly-labelled signoff proxy (lint-clean + STA
  setup/hold >= 0) in `docs/eval-signoff.md`.
- **Failure attribution ships with the numbers**: `pass_at_k_reporter.py`
  attributes failures (syntax / function / PPA / timeout) so the flywheel
  mines from structure.
- **`gate()` is the release contract**: non-regression vs recorded baselines
  blocks promotion; the report format is pinned so numbers recomputed on any
  CPU match.

### Human / AI split

- **Human owns** baseline sign-off, gate thresholds and the interpretation of
  proxy-vs-real signoff. **AI owns** producing attempts and failure evidence;
  it never grades itself.

### Expected outcomes and acceptance criteria

- pass@k tables reproducible from recorded runs; every failure bucketed by
  attribution.
- Coverage gates pass on the harness collateral itself; signoff proxy
  explicit and zero-slack.
- `gate()` blocks any regressing change; zero-regression is enforced, not
  advisory.

### Related docs and code

`docs/eval-signoff.md`; `rtlcodingagent/eval/` (benchmark_adapters,
pass_at_k_reporter), `rtlcodingagent/harness/pass_at_k_runner.py`.

## 7 / SAFETY - hacking, IP and provenance

### Challenges and pain points

- **Reward hacking is the safety story.** Hard-coded TB answers, test
  overfitting and disagreement-masking are integrity attacks on the training
  loop; the dual-sim disagreement rate is the standing tripwire.
- **Chip designs are crown jewels.** Even in an open-source factory, traces
  can carry sensitive RTL or specs from wherever the agent is later pointed;
  the trajectory contract must make provenance auditable.
- **Provenance everywhere.** Corpus licenses (`sources.yaml`), model weights
  licenses, PDK liberty file provenance — one missing record and a downstream
  user inherits a legal problem.

### Key design judgments

- **Red/blue gates before release** (`docs/safety-playbook.md`): reward-hacking
  probes, disagreement-watch checks and regression-episode requirements sit in
  the release path, not in a wiki page.
- **Disagreement watch as a standing watchdog** (target < 1%): a rising rate
  alarms ops before it poisons rewards.
- **License orchestration is a contract**: admitted sources
  and models are recorded with terms; what cannot be recorded does not enter.

### Human / AI split

- **Human owns** the playbook, license admission and release veto. Red-team
  **automation generates attacks** (hacking probes, poisoned tasks);
  deterministic gates judge them — never the model itself.

### Expected outcomes and acceptance criteria

- Playbook passes pre-release; every accepted attack exists as a regression
  episode.
- Disagreement rate under threshold with alerting; zero proprietary rows in
  public artifacts; every corpus / model / PDK file has a provenance record.

### Related docs and code

`docs/safety-playbook.md`; `rtlcodingagent/train/reward.py`,
`rtlcodingagent/data/sources.yaml`, `rtlcodingagent/dashboard/app.py`.

## 8 / OPS - flywheel operations

### Challenges and pain points

- **Bad cases are the asset.** A mining loop (traces -> Parquet SQL -> kanban
  -> task pool) is the difference between a benchmark-chasing demo and a
  factory; if nobody works the kanban, the loop is decoration.
- **SLOs watch tail latency.** Sandbox timeouts, cluster saturation and license
  queues show up as p99 pain; SLOs must cover the tool wall-clock, not just
  tokens.
- **Reproducibility is an ops feature.** Release-tag pinning of Git state and
  data platform versions is what makes a six-month-old score re-derivable.

### Key design judgments

- **Telemetry first**: OTel traces per episode + Prometheus / Grafana
  dashboards (`rtlcodingagent/telemetry/`); disagreement rate, gate status and
  tool latency are first-class series.
- **Canary + rollback, one step**: `docs/ops-runbook.md` defines release
  gates, error budgets and a one-step rollback; big-bang releases forbidden.
- **Human acceptance at the mining step**: mined issues need engineer
  sign-off before entering the RL pool — automation clusters, humans accept.

### Human / AI split

- **Human owns** on-call, SLO definitions, issue acceptance and
  promote/rollback. **Automation owns** clustering, routing, counters and
  dashboard upkeep.

### Expected outcomes and acceptance criteria

- Live dashboards for disagreement rate, gate status and tool latency; alerts
  route to owners.
- One-step rollback exercised; release tags re-derive recorded scores.
- At least one full loop trace (mined bad case -> fix -> release) documented
  per release cycle.

### Related docs and code

`docs/ops-runbook.md`, `docs/tutorial.md`; `rtlcodingagent/telemetry/`,
`rtlcodingagent/dashboard/app.py`, `deploy/`.

## Known gaps

- The funnel and reward system are specified and unit-tested on CPU; corpus-
  scale runs and real cluster rollouts have not happened — every threshold
  above is a contract the first runs must report against.
- True signoff needs commercial flows and a real PDK; the signoff proxy is
  labelled a proxy on purpose. Tapeout, package and test stages are roadmap
  rows in the task taxonomy, not claims.
- Log analysis / auto-debug exists as structured failure attribution and
  bad-case mining; there is no dedicated auto-debug agent module yet.
- License orchestration is a recorded contract with no automated checkout
  system; data-to-model attribution rests on same-data ablations, not causal
  proofs.
