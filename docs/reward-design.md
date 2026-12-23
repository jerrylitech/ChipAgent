# Reward design: progressive dense verification reward

`rtlcodingagent/train/reward.py` scores every rollout with a three-layer ladder — **syntax -> function ->
PPA** — where each layer is gated by the previous one but emits *continuous partial credit*
inside the deepest level the sample reaches. The old binary/sign/linear mode taxonomy is
gone; there is one principled reward with ablation knobs.

## Why progressive instead of one gated scalar

With hard gates (compile fail = -1, sim fail = -0.5), a GRPO group of G=8 rollouts on a hard
task frequently lands on the same gate value for all 8 samples: zero within-group variance,
zero advantage, zero gradient. Credit assignment over thousands of RTL tokens then rests on
the few groups that happen to straddle a gate. The ladder keeps within-group variance alive
at every skill level: two broken samples differ by how far they got and by how many errors
remain, so the group still produces a usable advantage ordering.

## The ladder

| Layer | Signal source | Score | Stage labels |
|---|---|---|---|
| L0 syntax | iverilog parse/compile + `verilator --lint-only` elaboration | milestones 0.25 / 0.5 / 0.75 / 1.0, shaped by `1/(1+errors)` inside the failing stage | `parse`, `elab`, `compile`, `syntax` |
| L1 function | dual sim (Icarus 4-state + Verilator 2-state, same cocotb TB), per-test pass fraction | `S_fun = (frac_icarus + frac_verilator)/2`; verdict disagreement forces `S_fun = 0` | `disagree`, `sim_partial`, `sim_pass` |
| L2 PPA | Yosys + OpenSTA, target-relative | `S_ppa = mean(timing, area, power)`; timing `1` if WNS >= 0 else `clip(1+WNS/clock)`; area/power `clip(target/value)` | `ppa` |

```
R = w_syn * S_syn + w_fun * S_fun + w_ppa * S_ppa      # R in [0, 1]
defaults: w_syn=0.2, w_fun=0.5, w_ppa=0.3              # REWARD_W_SYN / _FUN / _PPA
REWARD_USE_PPA=0: w_ppa=0, R caps at 0.7 (no renormalization; GRPO normalizes
advantages within each prompt group, so the absolute scale is immaterial)
```

Layer gating: L1 runs only when `S_syn == 1`; L2 runs only when the sample is `sim_pass`
(and PPA enabled). Worked values at default weights:

| Sample | Stage | R |
|---|---|---|
| 2 syntax errors, no parse | `parse` | 0.017 |
| parses, 3 elaboration errors | `elab` | 0.063 |
| elaborates, 1 compile error | `compile` | 0.125 |
| compiles, simulators disagree | `disagree` | 0.200 |
| 3 of 4 tests pass on both sims | `sim_partial` | 0.575 |
| all tests pass, PPA off | `sim_pass` | 0.700 |
| all tests pass, PPA score 0.967 | `ppa` | 0.990 |

## Anti-hacking guarantees

- **Disagreement is never rewarded beyond syntax**: `disagree` caps R at `w_syn` (0.2), below
  any sample with even one genuinely passing test. It increments
  `reward_dual_sim_disagree_total`, pushed to the pushgateway; Alertmanager raises a ticket
  and the ops SLO keeps the rate < 1% (`docs/ops-runbook.md`).
- **PPA cannot trade correctness for area**: synthesis/STA only run after full functional
  pass, so a smaller-but-wrong design never reaches L2.
- **Lint-clean garbage cannot farm reward**: the whole syntax layer is capped at 0.2.
- Results cached by `(sha256(code), weights, ppa constraints, TB prefix)`; a cached verdict
  is reused, never recomputed with different weights.

## Verification cost

L0 is two cheap compiler runs (seconds). L1 (two sims) only for syntax-clean samples; L2
(yosys + STA, minutes) only for functionally correct ones. Expected cost per rollout is
dominated by L1, and cache hits are free — the same cost-bounding property as before, now
with a denser signal.

## Telemetry and bad-case mining

Every scored rollout emits a `reward` span carrying `s_syn`, `s_fun`, `s_ppa`, `use_ppa` and
the stage label. The kanban bad-case tab clusters everything with
`gate NOT IN ('sim_pass','ppa')`; Grafana shows per-stage rates and reward mean/std.

## Ablation and calibration

- Knobs: `REWARD_W_SYN`, `REWARD_W_FUN`, `REWARD_W_PPA`, `REWARD_USE_PPA`. The sparse
  binary-gate baseline remains an ablation row (`docs/training-objectives.md`), not a mode.
- Honest gaps: the `1/(1+errors)` shaping and the default PPA targets (1000 um2, 10 mW) are
  heuristics. Before production RL, calibrate on the val split: reward must rank-order
  pass@k and PPA quality monotonically; adjust weights/targets until it does.
- OPD interaction: the dense teacher-KL bonus is blocked on `parse`, `elab`, `compile` and
  `disagree` stages, so distillation never pays for malformed or hacking trajectories.

## Public reference: MiMo-V2.6 RL report

The public MiMo-V2.6 report ([arXiv:2610.11959](https://arxiv.org/abs/2610.11959),
"Scaling Reinforcement Learning Towards Self-Improvement") documents reward practices we
align with, at our much smaller scale:

- **Groupwise agentic grading.** MiMo grades agentic trajectories groupwise instead of a
  single scalar judge. Our per-test dual-simulator partial credit is the same idea in the
  RTL domain: the reward decomposes per verification unit, so a group that fails at
  different stages still produces a usable advantage signal.
- **Multi-layer reward-hacking defense.** The report stacks defenses rather than trusting
  one gate. Ours: stage gates (`parse`/`elab`/`compile`), dual-simulator disagreement cap
  (0.2), PPA only counted on `sim_pass`, and the OPD bonus blocked on malformed stages.
- **MoE router freeze during RL.** Reported as a training stabilizer. Candidate ablation
  for our MoE bases (`docs/model-selection.md`), not yet a config knob.

The open environments dataset
([XiaomiMiMo/MiMo-V2.6-RL-oss](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss),
Apache-2.0) pins the row contract `artifacts/rl/*.parquet` follows: rule-style verifiers
(`reward_model.style: rule`), per-instance Docker images inside `extra_info.instance_json`,
and anti-hack preprocessing baked into the released images — keep `anti_hack_cleanup: true`
as in the provided configs. Our three-layer ladder is the RTL instance of the same
rule-verifier discipline; the dataset itself has no RTL tasks (see `docs/data-spec.md`).

Differences we keep deliberately: no reward renormalization when PPA is off (raw weights,
cap 0.7), and no async 1M-context scale — our sizing lives in `docs/distributed.md`.