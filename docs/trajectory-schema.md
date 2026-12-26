# Trajectory schema

Reward quality depends on the record behind it. Every rollout writes one trajectory
with six linked segments, so "task — context — agent action — tool feedback — engineer
correction — engineering outcome" stays joinable forever.

```yaml
trace_id: tr-901
task: {id: rtl-repair, taxonomy_rev: v4, criterion: failing test passes, no regression}
context_snapshot: {hash: sha256:..., spec: sp-12@v3, stage: st-rtl, data_version: dv-2026-12,
                   flow_deps: [sdc-v2], issues: [is-88]}
actions: [{step: 3, skill: rtl-repair, tool: edit, args_hash: ..., tokens: 412}]
tool_feedback: [{step: 3, tool: sim, exit: 1, digest: sha256:..., coverage_delta: -2,
                 sta: null, license_class: open}]
engineer_corrections: [{step: 5, type: fix, diff_hash: ..., rationale: "reset polarity",
                        author_role: dv-engineer}]
outcome: {gate: sim_pass, s_syn: 1.0, s_fun: 0.8, s_ppa: null, coverage: {line: 91, bins: 96},
          signoff_proxy: pass, promoted: false}
```

## Segment contracts

- **task**: pins the taxonomy revision, so a later criterion change never rewrites history.
- **context_snapshot**: the hashed pack from `docs/context-ontology.md`; reproducibility key.
- **actions**: one entry per tool call or edit, with skill name and token cost — the unit
  process rewards and credit assignment operate on (`docs/reward-design.md`).
- **tool_feedback**: structured, typed, hashed; never raw logs. Coverage/STA summaries live
  here, which is how `docs/eval-signoff.md` results join the trajectory.
- **engineer_corrections**: type in {fix, reject, redirect}; diff hash + rationale + role.
  Corrections are the highest-value training signal: accepted fixes are candidates for the SFT
  trajectory view (`rtlcodingagent/data/build_sft_views.py`), kept only after dual-sim
  verification; rejects become negative rows, redirects revise the skill registry — routing
  rules that activate once the correction hook lands.
- **outcome**: stage gate + reward components + coverage/signoff + promotion decision.

## Storage and mining

Trace store (DuckDB + parquet, `docs/architecture.md`) keeps segments columnar; the kanban
bad-case tab clusters on `(gate, coverage_delta, correction_type)`. A trajectory with an
engineer correction but a passing gate is a *silent failure* cluster — the most important
one to mine, because the reward alone would have called it success.

## Known gaps

Correction capture is a harness CLI contract (`accept-correction` on `rtlcodingagent/harness/pass_at_k_runner.py`);
the hook lands with the runner revision. Until then corrections enter through the kanban
issue template, and tracker-side auto-ingestion remains the stubbed webhook in
`docs/ops-runbook.md`, not a shipped connector.