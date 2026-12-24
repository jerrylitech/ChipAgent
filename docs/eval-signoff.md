# Coverage and signoff gates

Simulation pass/fail alone cannot rank RTL quality. This doc adds the two engineering
signals the eval gate was missing: **coverage** and a **signoff proxy** for the open flow.

## Coverage instrumentation

- Line + toggle: Verilator `--coverage` (line, toggle, user) per sim run; the eval reporter
  contract carries per-module coverage fields, and the parser lands with the coverage
  instrumentation revision.
- Functional: cocotb covergroups / bin counters emitted by the TB; bins are declared in the
  task contract (`docs/ic-task-taxonomy.md`), so "coverage" always means coverage of a
  declared intent, not of incidental code.
- Deltas, not absolutes, drive rewards: a candidate must close targeted bins without
  regressing others; the eval gate records both numbers per run.

| Gate metric | Threshold (DV tasks) | Source |
|---|---|---|
| Line coverage | >= 90% | Verilator |
| Toggle coverage | >= 80% | Verilator |
| Declared functional bins | >= 95% closed | cocotb covergroups |
| Coverage regression | 0 bins lost vs baseline | eval reporter diff |

## Signoff proxy (open flow)

Commercial signoff (DRC/LVS/ERC, golden STA) is not reproducible with open tools; we do not
pretend otherwise. The open-flow proxy gate is:

1. Lint clean: Verilator `--lint-only` zero warnings at the agreed waiver list.
2. STA clean: OpenSTA setup/hold slack >= 0 on the pinned SDC.
3. Coverage thresholds above met.
4. Dual-simulator agreement (Icarus vs Verilator) on the full TB suite.
5. PPA within the declared envelope when `REWARD_USE_PPA` is on (`docs/reward-design.md`).

A checkpoint that passes the proxy is promotable **within the open flow only**; the model
card states exactly which checks ran.

## Adapter slots, currently empty

The tool contract reserves `drc`, `lvs`, `atpg`, `spice` slots with typed contracts and
adapter-missing feedback (`docs/context-ontology.md`); `rtlcodingagent/sandbox/server.py` implements only
the open sim/syn/sta path today. Commercial or missing-open adapters (OpenROAD for PD,
ngspice for K库) plug in there; until then those tasks stay `roadmap` in the taxonomy and
their criteria are reviewable but not executable.

## Automated failure analysis and repair routing

Failure analysis follows the AutoFA pattern. Every failed rollout passes a
preflight cheating check before judging; flagged rollouts are counted
separately and never train. The judge labels one failure mode per failed
rollout at the earliest non-recovered step and attributes the outcome cause to
model, harness or grader. Each label carries an evidence receipt: `trace`,
`verifier`, `artifacts` and `raw_outcome` are each marked included or absent;
missing evidence is recorded as absent, never guessed, and an under-evidenced
failure makes the judge abstain with `outcome_cause_unavailable`.

Repair suggestions map each fault to the incremental ladder in
`docs/ops-runbook.md`: Rung 1 harness / verifier / data-rule repair with no
training, Rung 2 incremental SFT, Rung 3 on-policy distillation (OPD), Rung 4
RLVR GRPO / DAPO. Unattributed failures never enter training.

A failure detector is promotable only when it covers more than 1% of failures,
reaches `ppv_at_pi0` >= 70%, keeps judge adherence >= 90% in completed
review, and comes from at least 5 distinct source tasks; repeated rollouts of
one task count once. Dashboard EVAL renders automated failure analysis (KPIs,
failure modes with evidence receipts and repair routes) and failure detector
quality separately from pass@k trends.

## Gate pipeline

`make eval` → coverage + signoff proxy → regression slicing → release gate
(`docs/ops-runbook.md`). Coverage and signoff results are trajectory segments, so bad-case
mining can cluster "passed sim but lost bins" separately from functional failures.