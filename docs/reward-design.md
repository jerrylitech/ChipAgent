# Reward design: progressive gated verification reward

`rtlcodingagent/train/reward.py` scores every rollout with a three-layer ladder — **syntax -> function ->
PPA**. Each layer gates the next. Syntax is the average of the Icarus compile and Verilator lint
checks; function is always the average of both simulators' pass fractions; PPA runs only after both
simulators pass all tests. The old binary/sign/linear mode taxonomy is gone; there is one principled
reward with ablation knobs.

## Why a ladder

With hard gates (compile fail = -1, sim fail = -0.5), a GRPO group of G=8 rollouts on a hard
task frequently lands on the same gate value for all 8 samples: zero within-group variance,
zero advantage, zero gradient. Credit assignment over thousands of RTL tokens then rests on
the few groups that happen to straddle a gate. The ladder keeps within-group variance alive
at every skill level: syntax separates 0, 0.5, and 1.0 by how many syntax tools accept the
design; function decomposes per test across both simulators; PPA decays continuously against
the task targets.

## The ladder

| Layer | Signal source | Score | Stage labels |
|---|---|---|---|
| L0 syntax | Icarus compile + `verilator --lint-only` | `S_syn = (Icarus pass + Verilator pass)/2`, each tool check is 1 or 0 | `syntax` |
| L1 function | dual sim (Icarus 4-state + Verilator 2-state, same cocotb TB), per-test pass fraction | `S_fun = (frac_icarus + frac_verilator)/2`; always averaged, including verdict disagreement | `disagree`, `sim_partial`, `sim_pass` |
| L2 PPA | Yosys + OpenSTA, target-relative | `S_ppa = mean(timing, area, power)`; timing `1` if WNS >= 0 else `clip(1+WNS/clock)`; area/power `clip(target/value)` | `ppa` |

```
R = w_syn * S_syn + w_fun * S_fun + w_ppa * S_ppa      # R in [0, 1]
defaults: w_syn=0.2, w_fun=0.5, w_ppa=0.3              # REWARD_W_SYN / _FUN / _PPA
REWARD_USE_PPA=0: w_ppa=0, R caps at 0.7 (no renormalization; GRPO normalizes
advantages within each prompt group, so the absolute scale is immaterial)
```

Layer gating: L1 runs only when `S_syn == 1`; L2 runs only when both simulators pass all tests
(and PPA is enabled). Worked values at default weights:

| Sample | Stage | R |
|---|---|---|
| both syntax tools fail | `syntax` | 0.000 |
| one syntax tool passes | `syntax` | 0.100 |
| both syntax tools pass, 3 of 4 tests pass on both sims | `sim_partial` | 0.575 |
| both syntax tools pass, Icarus 4/4, Verilator 3/4 | `disagree` | 0.638 |
| all tests pass, PPA off (ablation) | `sim_pass` | 0.700 |
| all tests pass, PPA score 0.967 | `ppa` | 0.990 |

## Anti-hacking guarantees

- **Disagreement is flagged and PPA-gated, not zeroed**: a verdict mismatch keeps the averaged
  function score but sets stage `disagree`, increments `reward_dual_sim_disagree_total`, and
  pushes to the pushgateway; Alertmanager raises a ticket and the ops SLO keeps the rate < 1%
  (`docs/ops-runbook.md`). PPA never runs on disagreement because both simulators must pass all
  tests first.
- **PPA cannot trade correctness for area**: synthesis/STA only run after both simulators pass,
  so a smaller-but-wrong design never reaches L2.
- **One syntax tool is not enough to reach function**: a single passing syntax check scores
  `S_syn = 0.5` (0.1 total) and L1 stays closed; both checks must pass.
- Results cached by `(sha256(code), weights, ppa constraints, TB prefix)`; a cached verdict
  is reused, never recomputed with different weights.

## Verification cost

L0 is two cheap compiler/lint runs (seconds). L1 (two sims) only for syntax-clean samples; L2
(yosys + STA, minutes) only for functionally correct ones. Expected cost per rollout is
dominated by L1, and cache hits are free — the same cost-bounding property as before, with a
denser functional signal.

## Telemetry and bad-case mining

Every scored rollout emits a `reward` span carrying `s_syn`, `s_fun`, `s_ppa`, `use_ppa` and
the stage label. The kanban bad-case tab clusters everything with
`gate NOT IN ('sim_pass','ppa')`; Grafana shows per-stage rates and reward mean/std.

## Ablation and calibration

- Knobs: `REWARD_W_SYN`, `REWARD_W_FUN`, `REWARD_W_PPA`, `REWARD_USE_PPA`. The sparse
  binary-gate baseline remains an ablation row (`docs/training-objectives.md`), not a mode.
- Known gaps: the coarse syntax average and default PPA targets (1000 um2, 10 mW) are
  heuristics. Before production RL, calibrate on the val split: reward must rank-order
  pass@k and PPA quality monotonically; adjust weights/targets until it does.
- OPD interaction: the dense teacher-KL bonus is blocked on `syntax` and `disagree` stages,
  so distillation never pays for malformed or inconsistent trajectories.

## Public reference: MiMo-V2.6 RL report

The public MiMo-V2.6 report ([arXiv:2610.11959](https://arxiv.org/abs/2610.11959),
"Scaling Reinforcement Learning Towards Self-Improvement") documents reward practices we
align with, at our much smaller scale:

- **Groupwise agentic grading.** MiMo grades agentic trajectories groupwise instead of a
  single scalar judge. Our per-test dual-simulator partial credit is the same idea in the
  RTL domain: the reward decomposes per verification unit, so a group that fails at
  different stages still produces a usable advantage signal.
- **Multi-layer reward-hacking defense.** The report stacks defenses rather than trusting
  one gate. Ours: syntax gate on both tools, dual-simulator disagreement flagged and PPA-gated,
  PPA only counted on `sim_pass`, and the OPD bonus blocked on `syntax`/`disagree`.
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
