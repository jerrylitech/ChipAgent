# Dataset budget

> 中文版: [dataset-budget.zh.md](dataset-budget.zh.md)

This doc estimates dataset statistics per subset (rows, tokens, storage, per-sample
sizes) and defines how training pools are mixed. All numbers are planning estimates
derived from published corpus sizes and the constants in `docs/scale-and-units.md`;
the first measured funnel run replaces them with counters. Machine-readable form:
`data/dataset-budget.yaml`.

## Units and conversion

- code text ~3.5 chars/token; 1 GB of text ~= 2.5-3e8 tokens.
- one curated RTL sample (spec + RTL + TB) ~= 2-4k tokens.
- mixing ratios below are token shares of one training epoch; sample counts are
  reported alongside, never mixed with token shares (`docs/scale-and-units.md`).

## Subset statistics: open instruction pool

Published row counts (2025-2026 LLM-for-Verilog survey figures), token and storage
estimates per row:

| subset | rows | tok/row (est) | tokens | storage (est) | kind |
|---|---|---|---|---|---|
| CodeV | 1.65e5 | 1.8e3 | 3.0e8 | ~1.0 GB | instruction |
| ScaleRTL | 6.2e4 | 1.7e3 | 1.1e8 | ~0.4 GB | instruction |
| Mistral-Verilog | 6.8e4 | 1.5e3 | 1.0e8 | ~0.35 GB | instruction |
| RTLCoder | 2.7e4 | 2.0e3 | 5.4e7 | ~0.2 GB | instruction |
| VeriThoughts | 2.0e4 | 4.0e3 | 8.0e7 | ~0.3 GB | reasoning traces |
| RTLRepo | 2.9e3 | 8.0e3 | 2.3e7 | ~0.08 GB | repo-level |
| expanded_rtlcoder | 1.5e4 | 1.5e3 | 2.3e7 | ~0.08 GB | derived expansion |
| **merge total** | **3.6e5** | ~1.9e3 | **~7e8** | **~2.5 GB** | pre-dedup |

Funnel stages after the merge (15-20% dedup drop, alignment filter, dual-sim
verification down to 2-5e4 curated samples) are sized in `docs/scale-and-units.md`.

## Per-sample size profile

| row class | length | tokens | storage/row | note |
|---|---|---|---|---|
| ingest file (raw slice) | 0.1-3e3 lines | 0.3-3e3 | 1-10 KB | The Stack v2 / repo clones |
| instruction row | 0.5-1.4e4 chars | 1-4e3 (p50 ~1.8e3) | 3.5-14 KB | prompt + completion |
| reasoning trace | 0.7-2.8e4 chars | 2-8e3 | 7-28 KB | VeriThoughts class |
| curated sample | spec + RTL + TB | 2-4e3 | 7-14 KB | dual-sim verified |
| RL task row | TB + port_meta + PPA JSON | - | 5-50 KB (~2e1 KB avg) | pool 1-3e3 tasks ~= 50 MB |
| rollout trace | 1-3e3 turns | 2e8-8e8 per run | traces ~GB | `docs/scale-and-units.md` |

## Eval pools

| suite | tasks | role |
|---|---|---|
| VerilogEval | 156 | held-out eval only |
| CVDP | 783 | held-out eval only |
| RTLLM | open split, count pinned at ingest | held-out eval only |

Eval rows never enter training pools (`rtlcodingagent/data/sources.yaml`,
`docs/safety-playbook.md` contamination gate).

## Mixing (数据配比)

Method first, then starting values. Ratios are token shares of one epoch; the
ablation plan in `docs/training-objectives.md` replaces them.

1. **Quality tiers decide eligibility.** dual-sim verified: weight 1.0.
   parser-aligned but unverified: weight 0.3. raw ingest rows: excluded from SFT,
   kept only as the ingest view.
2. **Form composition (SFT):** plain / rejection-sampled trajectory token shares 50 / 50
   (starting value). One `agent_name` per row, forms mixed within an epoch
   (`docs/training-objectives.md`).
3. **Source caps and floors.** no single subset exceeds 40% of SFT tokens (CodeV
   at 1.65e5 rows is capped from its natural ~43%); every subset with >= 2e4 rows
   gets a 5% floor. Caps and floors are applied by downsampling / repetition,
   repetition capped at 10 epochs per row.
4. **Curated upsample.** the 2-5e4 dual-sim verified samples are raised to 20-30%
   of SFT tokens; these rows carry the executable testbench supervision that the
   open instruction sets mostly lack.
5. **SFT trajectory view.** rejection-sampled teacher trajectories (dual-sim verified only)
   enter the SFT training set as the second view; kept share is the mix knob, not a new source
   (`rtlcodingagent/data/build_sft_views.py`).
6. **RL task mix.** task counts by taxonomy bucket (`docs/ic-task-taxonomy.md`),
   starting values: DE 60% / DV 20% / SYN+STA 15% / other buckets 5%; every
   admitted bucket keeps a 5% floor. Rollout groups G=8 per prompt; reward
   shaping follows `docs/reward-design.md`.
7. **Hard-case re-weighting.** mined human-reviewed tasks join the RL pool at 2x
   sampling weight for one training cycle, then decay to 1x
   (`docs/ops-runbook.md`, bad-case response ladder).
8. **Contamination holds above all mixes.** every pool passes the 8-gram overlap
   gate against VerilogEval / RTLLM / CVDP before training
   (`docs/safety-playbook.md`).

## Known gaps

- Row counts are published-corpus figures, not measured; the first ingest run
  records actuals in the funnel counters and updates this doc and
  `data/dataset-budget.yaml` together.
- tok/row estimates assume the 3.5 chars/token constant; RTLRepo repo-level rows
  vary by repository and dominate the variance.
- Mix shares are starting ablation points. No ablation has run; the SFT form
  composition and RL bucket shares are the first knobs the training logs revisit.
