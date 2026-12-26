# Model selection

> 中文版: [model-selection.zh.md](model-selection.zh.md)

## Two-line base strategy

Industry post-training runs a fast validation line and a formal production line on the same
data and harness. This repository mirrors that with one open family:

| Line | Base | Specs | License | Role |
|---|---|---|---|---|
| iteration | `XiaomiMiMo/MiMo-V2.6-Flash` | 310B MoE / 15B active, 1M ctx, hybrid thinking | MIT | smoke tests, config search, reward ablations |
| production | `XiaomiMiMo/MiMo-V2.6-Pro` | 1.02T MoE / 42B active, 1M ctx, omnimodal | MIT | formal SFT/OPD/RL deliverable; OPD teacher for the Flash line |

Rationale: agentic-focused family with native tool-use and hybrid thinking; MIT weights make
both bases and their outputs distillation-clean; MoE active-parameter counts keep rollout
cost proportional to active params, not total params. Exact HF revisions are pinned at
kickoff; `model.path` / `actor_rollout_ref.model.path` switch lines without code changes.

## Pro <-> Flash relationship

Siblings in one family, **not** an official parent-child distillation lineage:

- Shared V2.6 backbone: hybrid SWA/global attention (window 128, 5:1 ratio), sparse MoE FFN
  without shared experts (Flash 256 experts / 8 active, Pro 384 / 8), MTP-style speculative
  decoder, 1M context after mid-training (V2.6 technical report).
- Independently pre-trained: V2.6-Flash on 48T tokens (26T text + 22T omnimodal), V2.6-Pro on
  30T (27T + 3T); the earlier MiMo-V2-Flash report describes its own 27T run at 309B/15B.
  Both then go through agent-centric mid-training and large-scale async RL in parallel.
- Official capability fusion is MOPD / MOPD2: domain-specialized teachers supervise student
  on-policy rollouts with token-level KL rewards. The official outward-distillation example
  is `MiMo-V2.6-Distill-Qwen-9B` (SFT on 77.4B MiMo-generated tokens, 27.2B loss tokens).
- Our Pro -> Flash self-distillation is therefore a deliberate post-training choice, not a
  claim about official lineage: offline views (spec/TB/TIR/CoT) plus on-policy OPD
  (`docs/training-objectives.md`). MIT on both weights makes it license-clean.

## Teacher tiers (distillation-permissive by construction)

| Tier | Model | License | Used for |
|---|---|---|---|
| family flagship | `MiMo-V2.6-Pro` | MIT | self-distillation Pro -> Flash: offline spec/TB/TIR views **and** on-policy OPD teacher (`rtlcodingagent/train/on_policy_distillation.py`) |
| cross-family code frontier | `Qwen/Qwen3-Coder-480B-A35B-Instruct` | Apache-2.0 | spec reverse-generation, TB forward-generation |
| cross-family reasoning frontier | `deepseek-ai/DeepSeek-R1-0528` | MIT | thinking-enabled trajectory teacher (`COT_TEACHER_MODEL`) |
| reasoning alternate | `Qwen/Qwen3-235B-A22B-Thinking-2507` | Apache-2.0 | trajectory teacher ablation |
| closed frontier (GPT-5.x / Claude Opus 4.x / Gemini 3 Pro) | API terms | **not distillation-permissive by default** | eval judge / spec critic only, or training-data teacher **only under an enterprise distillation agreement** |

Closed-API terms generally forbid using outputs to train competing models, so they are
excluded from training-data generation by default; companies that use them as teachers do so
under signed agreements. Open-weights frontier models above are commercial-grade and
license-clean, which is why they are the default teachers.

## Thinking mode

- MiMo V2 family supports hybrid thinking (documented for Flash): thinking can be toggled at
  rollout. Trajectory distillation therefore captures **domain reasoning depth and trace
  quality** from a frontier reasoner, not the capability itself; a thinking-on/off rollout
  ablation isolates the contribution.
- The smoke profile base (Qwen2.5-Coder-7B-Instruct) has no thinking mode; there the
  trajectory view injects the capability. Qwen3-Coder / Qwen3-Coder-Next are non-thinking-only,
  so they serve as annotation teachers, not as the thinking trajectory teacher.

## Profiles

- **production profile (default)**: bases and teachers above; cluster assumption below.
- **smoke profile (optional real runs)**: `MODEL=Qwen/Qwen2.5-Coder-7B-Instruct`,
  `TEACHER_MODEL=Qwen/Qwen2.5-Coder-32B-Instruct`, `COT_TEACHER_MODEL=Qwen/Qwen3-32B`
  (with `enable_thinking`); single-node friendly, used only for CPU/GPU smoke validation.

## Cluster and budget assumption (paper plan, not executed)

- Flash line: 16x H100-80G (2 nodes) FSDP/EP rollout+train; teachers on 8x H100 vLLM each or API.
- Pro line: 64x H100-80G (8 nodes) Megatron EP/TP/PP; RL 2-3 runs at ~2-4k H100-hours each.
- OPD: teacher served separately (Pro ~16x H100 or MXFP4 8x H100); ~1-2k H100-hours per run.
- Rollout budget 1e8-1e9 tokens (see `docs/scale-and-units.md`); verification cost bounded by
  the progressive reward and (code hash, constraints) caching.

## Checkpoint and model management

Every completed training or optimization run registers a checkpoint record:
checkpoint id, base model, stage, optimizer step, data release, eval gate
result, artifact path and SHA-256 digest, and status. Dashboard statuses are
`superseded`, `kept`, `promoted` and `canary`. Promotion requires the eval gate
to beat the recorded baseline and the signoff proxy in `docs/eval-signoff.md`
to pass; `canary` stays on a slice until traffic gates clear. The registry
retains the current promoted checkpoint plus prior promoted checkpoints for
one-step rollback (`docs/ops-runbook.md`).

Model management is one table with one row per checkpoint: status, base model
and license, intended use, training data release, eval evidence, limitations,
safety gates, artifact digest, and owner / status. A smoke checkpoint is
labelled wiring only and is not a quality gate. The row records exactly which
checks ran: the open-flow proxy covers Verilator lint, OpenSTA, coverage and
dual-simulator agreement; commercial DRC/LVS/ERC and golden STA are not
claimed. Dashboard Model renders the checkpoint registry as this model
management table, with no separate card layout.

## Ablation switches

- Base scale/line: Flash <-> Pro via config path.
- Thinking base ablation: thinking-on vs thinking-off rollout on Flash.
- TIR teacher upgrade/alternate: `Kimi-K2-Instruct` (Modified MIT) via `TEACHER_MODEL`.
- CoT teacher alternate: Qwen3-235B-A22B-Thinking-2507 via `COT_TEACHER_MODEL`.
- OPD on/off and teacher swap: `make train-opd` vs `make train-grpo`; `OPD_TEACHER_MODEL`
  Pro <-> Qwen3-Coder-480B; `make opd-audit` measures the KL gap before committing compute.
- Smoke profile for cheap real validation (above).
- MoE router freeze during RL: reported stabilizer in the MiMo-V2.6 report
  ([arXiv:2610.11959](https://arxiv.org/abs/2610.11959)); candidate ablation, not yet a
  config knob.

Selection is re-validated by the eval gate: any base or teacher swap must rerun `make eval`
and beat the recorded baseline before promotion.