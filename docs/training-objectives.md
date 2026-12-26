# Training objectives

> 中文版: [training-objectives.zh.md](training-objectives.zh.md)

## The ladder: SFT -> OPD -> RLVR

| Stage | Data distribution | Supervision | Density | Repo entry |
|---|---|---|---|---|
| SFT (plain / rejection-sampled trajectory) | static teacher corpus | token cross-entropy on teacher text | dense but off-policy | `make train-sft` |
| OPD (on-policy distillation) | **student's own rollouts** | teacher logprobs -> per-token reverse-KL reward + gated outcome reward | dense and on-policy | `make train-opd` |
| RLVR (GRPO / DAPO) | student's own rollouts | progressive syntax -> function -> PPA reward | dense per layer, one scalar per trajectory | `make train-grpo` / `make train-dapo` |

Rejection sampling is embedded in the SFT trajectory view (`artifacts/sft/trajectories/train.jsonl`):
each task is sampled G times and only dual-sim verified trajectories are kept. It is part of the
single SFT training set and has no separate training stage or checkpoint.

Why OPD sits between SFT and RL:

- SFT is bounded by the static teacher distribution: the student never gets supervision on
  the states it actually visits at inference (exposure bias / coverage limit).
- RLVR's outcome reward is still one scalar per trajectory: even with the progressive ladder
  (`docs/reward-design.md`), credit assignment over thousands of RTL tokens is noisy and slow.
- OPD gives dense token-level supervision **on the student's own distribution**, transferring
  teacher behavior faster per token and reducing the see-saw effect (gaining one skill while
  regressing another) when merging multiple domain teachers.

Public precedent: MiMo-V2-Flash's post-training paradigm is Multi-Teacher On-Policy
Distillation (MOPD, [arXiv 2601.02780](https://arxiv.org/abs/2601.02780) §4.1/§4.4): general
SFT -> domain-specialized teachers (RL/SFT) -> student on-policy rollouts supervised by
token-level KL rewards from teachers **plus** a verifiable outcome reward. MiMo-V2.6 extends
this to MOPD2 with prefix-conditioned rollouts. On-policy distillation with reverse KL is
also the Thinking Machines formulation; GKD (Agarwal et al., 2023) is the co-located
full-logits variant.

## Formulation

For prompt x and student rollout y ~ pi_S:

```
r_t     = logp_T(y_t | x, y_<t) - logp_S(y_t | x, y_<t)     # single-sample reverse-KL estimate
R       = w_out * R_gated(y) + w_kl * mean_t(r_t)           # OPD_W_OUT=1.0, OPD_W_KL=0.5
```

`R_gated` is the progressive dense reward (`rtlcodingagent/train/reward.py`, `docs/reward-design.md`):
syntax -> function -> PPA, with syntax and function averaged across their two tools. Stages
`syntax` and `disagree` return the pure outcome reward with **no KL bonus**, so malformed
code and dual-simulator disagreement are never rewarded by the distillation term. `kl_coef` in
`rtlcodingagent/train/configs/opd.yaml` is 0: the teacher KL in the reward replaces the
reference-model KL penalty.

## Multi-harness RLVR

RL rollouts are not tied to one agent harness. Each RL row carries an `agent_name` (the
[MiMo-V2.6-RL-oss](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss) row contract)
and `rtlcodingagent/harness/harness_registry.py` dispatches the episode to that harness's adapter.
Every adapter returns the same `EpisodeTrace`, so one reward and one trainer read every
trajectory:

| `agent_name` | Kind | What runs |
|---|---|---|
| `rtlcodingagent` | white-box | our tool-call loop (`rtlcodingagent/harness/agent_loop.py`) |
| `mimoagent` | white-box | [mimoagent](https://github.com/XiaomiMiMo/mimoagent) default agent loop over the same task / environment contract |
| `pi` | black-box | upstream Pi CLI inside the task sandbox; we supply the task and grade the repository |
| `mini-swe-agent` | black-box | upstream mini-swe-agent CLI in the sandbox (mimoagent's upstream) |

Why train across harnesses: a policy tuned on one loop overfits that loop's tool cadence,
prompt framing and error style. Harness mixing (one `agent_name` per row, mixed within the
same batch) is the same robustness move as mimoagent's multi-config assignment — several `-c`
profiles are randomized across instances for A/B — and it matches the released RL data, which
binds each row to a harness via `agent_name` instead of baking one harness into the task.
Black-box adapters keep mimoagent's division of labor: the upstream CLI runs inside the task
environment; we own the task and the grading.

## MiMo team components

Wherever the MiMo team publishes a component for this stage, RTL Coding Agent uses it:

| Stage | Component | Source |
|---|---|---|
| base + teacher models | MiMo-V2.6-Flash / Pro | `docs/model-selection.md` |
| RL training | verl fork | [github.com/XiaomiMiMo/verl](https://github.com/XiaomiMiMo/verl) |
| rollout framework | mimoagent | [github.com/XiaomiMiMo/mimoagent](https://github.com/XiaomiMiMo/mimoagent) |
| RL task / environment contract | MiMo-V2.6-RL-oss | [HF dataset](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss) |
| environment images | `xiaomimimo/mimo-v2.6-rl-oss` | [Docker Hub](https://hub.docker.com/r/xiaomimimo/mimo-v2.6-rl-oss) |

Scope boundary: MiMo-V2.6-RL-oss has no RTL tasks — we borrow its row schema, per-instance
Docker contract and verifier discipline, not its data, and our RTL images carry their own
preprocessing. Keep `anti_hack_cleanup: true` as in the provided configs (dataset update
2026-10-19): the released images ship with anti-hack preprocessing applied, and our funnel +
`docs/safety-playbook.md` hold the equivalent rules on the RTL side.

## Teacher choice

| Teacher | License | Role |
|---|---|---|
| `XiaomiMiMo/MiMo-V2.6-Pro` (default) | MIT | family self-distillation Pro -> Flash; general + agentic behavior |
| `Qwen/Qwen3-Coder-480B-A35B-Instruct` | Apache-2.0 | RTL domain teacher; optionally domain-specialized first (SFT/RL on our verified corpus), mirroring MOPD stage 2 |
| `deepseek-ai/DeepSeek-R1-0528` | MIT | CoT-heavy reasoning teacher for thinking-mode traces |
| closed frontier | API terms | excluded from training supervision by default (see `docs/model-selection.md`) |

Pro and Flash are siblings, not an official parent-child distillation lineage (see
`docs/model-selection.md`); Pro -> Flash self-distillation is our post-training choice and is
MIT-clean on both weights and outputs.

## Serving modes

1. **Remote teacher logprobs (default, production)**: teacher on its own vLLM endpoint
   (`OPD_TEACHER_BASE_URL`, `:8001`); `prompt_logprobs=0` returns the logprob of each actual
   prompt token, so the teacher scores the student's continuation without generating.
   Caveats pinned at kickoff: chat-template/tokenizer alignment between student rollout and
   teacher scoring prompt; top-k truncation means this is a sampled reverse-KL estimate, not
   the exact full-vocabulary KL.
2. **Co-located full-logits GKD (smoke profile)**: when the teacher fits alongside the
   student (e.g. Qwen2.5-Coder-32B teacher / 7B student), use exact token-level KL/JSD on the
   full vocabulary (TRL `GKDTrainer`-style). No truncation, no template mismatch.

Multi-turn extension (MOPD2-style, planned): for TIR trajectories, each assistant-turn
boundary yields a history prefix; the student regenerates one turn from that prefix and the
teacher scores it. This provides dense supervision exactly where outcome rewards are hardest
to design (long tool-use chains).

## Cloud OPD plan

Two cloud tracks are kept ready; PyTRIO is tried first and Alibaba Cloud Model Studio is the
fallback. Both consume the same verified RTL prompt pool and are judged by the same held-out
eval gate.

Status snapshot:

- Offline data pipeline: complete on the 16-task self-contained RTL corpus (10 single-module,
  6 multi-module). 16/16 records pass Icarus + Verilator verification; split is 13 train /
  2 val / 1 test; the SFT training set has 35 rows (13 plain + 22 verified rejection-sampled
  trajectories); the RL pool has 16 rows in Parquet and ms-swift JSONL.
- Local training: a one-step OPSD smoke has executed on the cached
  `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` MLX model; no full SFT, OPD or RLVR run
  has executed yet. The CPU smoke path, lint, typecheck and unit tests pass.
- Local OPSD: `rtlcodingagent/train/opsd_local.py` uses one initial model as Student and
  fixed privileged Teacher. On Apple M5 (10 CPU cores, 10-core integrated Apple GPU,
  24 GB unified memory; no discrete NVIDIA GPUs), the 1-step smoke sampled 24 completion
  tokens on task `sc-10`, produced mean reverse KL `0.5257`, loss `0.2629`, step wall
  `0.929 s`, total wall `81.76 s` including model load, and peak memory `5.081 GB`.
  The report is `artifacts/opd/local/opsd_report.json`; the LoRA adapter is
  `artifacts/opd/local/adapter.safetensors`.
- PyTRIO: `pytrio-skill`, `pytrio==0.2.13` and `swanlab==0.10.7` are installed in `.venv`;
  workspace authentication is still pending (`trio status` requires `trio login` or
  `PYTRIO_API_KEY`).
- Model Studio: template and validation helper are configured at
  `rtlcodingagent/train/configs/bailian_opd.yaml` and `rtlcodingagent/train/bailian_opd.py`;
  `make bailian-opd-plan` passes validation. `DASHSCOPE_API_KEY` is not set, so no job has
  been submitted.

Track 1: PyTRIO (first)

1. Authenticate with `trio login` or `PYTRIO_API_KEY`, confirm the workspace with
   `trio status`, and list available teacher/student models; pick a pair with the same
   tokenizer and chat template.
2. Reuse `artifacts/rl/train.parquet` prompts as the OPD stream. Keep val/test out of
   training. Inputs are prompt-only; the student samples on-policy.
3. Add a PyTRIO adapter to `rtlcodingagent/train/on_policy_distillation.py` (or a sibling
   script) using `trio.ServiceClient()`, a student `TrainingClient`, a student sampler and a
   teacher `SamplingClient`.
4. Per step: sample student completions with old logprobs; compute teacher logprobs on
   `prompt_tokens + completion_tokens`; align only the completion slice; compute
   `reverse_kl = student_logprob - teacher_logprob` and
   `advantage = -kl_penalty_coef * reverse_kl`; train with `loss_fn="importance_sampling"`;
   save sampler weights with `save_weights_for_sampler()`.
5. Log `opd/reverse_kl_mean`, `opd/reverse_kl_std`, completion length/token throughput and
   trainer metrics to SwanLab.
6. Run a small smoke job on the train split before scaling. Acceptance: teacher/student
   tokenizer alignment checks pass; reverse KL is finite and logged; sampler weights are
   saved; `make eval` records a val/test baseline with no regression; val/test never enter
   training.
7. Fallback trigger: if authentication, compatible model availability, quota or OPD API
   behavior blocks the smoke job, switch to Track 2 without changing the dataset or eval
   gate.

Local OPSD details:

- Local hardware check: this workspace is Apple M5 with 10 CPU cores, a 10-core integrated
  Apple GPU and 24 GB unified memory (`sysctl hw.memsize` = 25769803776 bytes). It is not
  10 discrete GPUs and has no NVIDIA VRAM. A 7B 4bit model fits comfortably, which is why
  the local smoke uses OPSD with one model instead of serving separate student and teacher
  models.
- Objective: sample a Student completion from the problem prompt only, score those exact
  completion tokens with the Teacher using the SFT reference RTL as privileged context,
  compute `reverse_kl = student_logprob - teacher_logprob`, set
  `advantage = -kl_coef * reverse_kl`, and update LoRA with a completion-only
  importance-sampling loss. This is sampled-token reverse KL, not full-vocabulary JSD.
- Run: `make train-opsd-local` reads `artifacts/rl/train.parquet` and
  `artifacts/sft/train.jsonl`, pairs all 13 train prompts by exact user content, and limits
  the smoke to 1 task, 1 step, 24 completion tokens and 4 LoRA layers (rank 8). The
  dashboard TRAINING tab reads the report; the DATA tab reads this run's local pipeline
  artifacts rather than reference-scale planning numbers.
- Scope limit: the local smoke validates sampling, Teacher alignment, reverse-KL advantage,
  gradient update and adapter saving. It does not yet include verifier rewards, held-out
  evaluation, multi-step training or a second teacher checkpoint.

Track 2: Alibaba Cloud Model Studio OPD (second)

1. Configure DashScope credentials and Model Studio access; confirm a teacher/student pair
   in the same model family with aligned tokenizers. The teacher must be a Model Studio
   model ID, not a HuggingFace weight path, and should be stronger than the student.
2. Resolve and validate the repo template with `make bailian-opd-plan`; submit through the
   Python SDK `AgenticRL().run(...)`, a YAML config, or
   `make bailian-opd-submit` / `dashscope rl jobs create --config config.yaml`. Setting
   `teacher_model` enables OPD; `training.type` selects full-parameter `pg_opd` or
   `pg_opd_lora`. The template keeps `functions: null` for pure Model OPD, places LoRA
   fields under `training.hyper_parameters` only for `pg_opd_lora`, and prunes them for
   `pg_opd`. `make bailian-opd-submit` requires `DASHSCOPE_API_KEY` and the `dashscope`
   CLI; the key stays in the local shell/.env and is never written to the resolved YAML.
3. Start with pure Model OPD (`functions=None`) on the same prompt pool. If tool-use
   supervision is needed, evaluate Agentic OPD with custom Rollout and/or Reward components
   on Function Compute.
4. Record the constraints: `kl_loss_coef` is not consumed in OPD mode; continuing from a
   saved checkpoint currently requires account-manager enablement.
5. Acceptance mirrors Track 1: the smoke job finishes, distillation metrics are visible,
   the held-out eval gate runs, and cost/metrics are compared with PyTRIO before scale-up.

Selection rule: keep both tracks on the same RL pool, teacher/student family constraints
and eval gate; choose the track that first completes a clean smoke run and shows a
measurable held-out improvement within the same compute budget.

## Data, compute, telemetry

- No new corpus: OPD reuses the RL pool prompts (`artifacts/rl/*.parquet`, 1-3k tasks). The
  student generates on-policy; the teacher only scores.
- Teacher serving: Pro (42B active) ~16x H100 or MXFP4 on 8x H100; Qwen3-Coder-480B (A35B)
  ~8x H100. An OPD run is ~1-2k H100-hours, cheaper per supervised token than RLVR because
  the KL path needs no simulator; the outcome term still pays gated verification.
- `make opd-audit` (`python -m rtlcodingagent.train.on_policy_distillation`) samples student rollouts, measures the mean
  reverse KL to the teacher and writes `artifacts/opd/audit.parquet`. Large gap -> OPD worth
  running; small gap -> skip to RLVR.
- Every scored rollout emits an `opd` span (teacher, mean_reverse_kl, gate, reward) into the
  trace store; KL curves and gate rates are rtlcodingagent/dashboard/Alertmanager inputs like any other
  reward span (`docs/ops-runbook.md`).

## Ablation matrix

SFT / SFT+OPD / SFT+RL / SFT+OPD+RL, all on the same data, harness and eval gate. SFT uses the
training set assembled from both views; the trajectory view (with its rejection filter) is
ablated by removing it from that training set.
Reward-shape ablation on the RL row: progressive dense ladder (default) vs sparse binary gate
vs PPA-off, same data and budget (`docs/reward-design.md`).
Promotion rule unchanged: any objective or teacher swap must rerun `make eval` and beat the
recorded baseline (`rtlcodingagent/eval/pass_at_k_reporter.py`).