# Training objectives

> 中文版: [training-objectives.zh.md](training-objectives.zh.md)

## The ladder: SFT -> RFT -> OPD -> RLVR

| Stage | Data distribution | Supervision | Density | Repo entry |
|---|---|---|---|---|
| SFT (plain / CoT-IFT / TIR-IFT) | static teacher corpus | token cross-entropy on teacher text | dense but off-policy | `make train-sft` |
| RFT (rejection fine-tuning) | static, sim-verified teacher samples | cross-entropy on kept samples | dense but off-policy | `make train-rft` |
| OPD (on-policy distillation) | **student's own rollouts** | teacher logprobs -> per-token reverse-KL reward + gated outcome reward | dense and on-policy | `make train-opd` |
| RLVR (GRPO / DAPO) | student's own rollouts | progressive syntax -> function -> PPA reward | dense per layer, one scalar per trajectory | `make train-grpo` / `make train-dapo` |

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
syntax -> function -> PPA, with continuous partial credit per layer. Stages `parse`, `elab`,
`compile` and `disagree` return the pure outcome reward with **no KL bonus**, so malformed
code and dual-simulator disagreement (reward-hacking signal) are never rewarded by the
distillation term. `kl_coef` in `rtlcodingagent/train/configs/opd.yaml` is 0: the teacher KL in the
reward replaces the reference-model KL penalty.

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

Honest boundary: MiMo-V2.6-RL-oss has no RTL tasks — we borrow its row schema, per-instance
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

SFT / SFT+RFT / SFT+OPD / SFT+RL / SFT+OPD+RL, all on the same data, harness and eval gate.
Reward-shape ablation on the RL row: progressive dense ladder (default) vs sparse binary gate
vs PPA-off, same data and budget (`docs/reward-design.md`).
Promotion rule unchanged: any objective or teacher swap must rerun `make eval` and beat the
recorded baseline (`rtlcodingagent/eval/pass_at_k_reporter.py`).