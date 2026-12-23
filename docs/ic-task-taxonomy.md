# IC task taxonomy

An engineering flow is not a task. This doc defines how RTL Coding Agent slices real chip-design
flows into **IC Tasks**: definable, executable, evaluable units with an explicit correctness
criterion. A task enters the RL pool only after its criterion is machine-checkable in the
sandbox (`docs/eval-signoff.md`).

## From flow to task

1. **Mine the flow**: read flow logs, issue trackers and regression reports; rank steps by
   frequency × engineer-hours × verifiability.
2. **Slice**: one task = one input contract, one output artifact, one correctness criterion.
   Steps whose correctness needs human judgment stay out of the RL pool (they become
   human-rubric eval rows instead).
3. **Define the criterion**: a sandbox-executable check (sim pass, coverage delta, STA clean,
   lint clean, protocol check). No criterion, no task.
4. **Admit**: the task joins `rtlcodingagent/data/sources.yaml` only after the criterion reproduces on three
   historical cases and fails on one known-bad case.
5. **Capture**: every execution writes a full trajectory (`docs/trajectory-schema.md`),
   including engineer corrections, so the task definition itself can be revised from evidence.

## Task catalog

Status: `live` = runnable in the open sandbox today; `ready` = contract defined, sandbox
adapter exists but task not yet in the RL pool; `roadmap` = needs a commercial or missing
open adapter, honestly not implemented.

| Direction | Task | Input → output | Correctness criterion | Status |
|---|---|---|---|---|
| DE | rtl-gen | spec → RTL | dual-sim pass + lint clean | live |
| DE | rtl-repair | bug report + RTL → patch | failing test passes, no regression | live |
| DV | tb-gen | RTL → cocotb/UVM-style TB | self-equivalence + coverage delta > 0 | live |
| DV | cov-close | coverage holes → directed tests | targeted bins closed, no coverage regression | ready |
| DFT | scan-insert | netlist → scan chains | ATPG pattern sim pass, chain integrity | roadmap |
| SYN | syn-recipe | constraints → synthesis script | timing/area meet baseline (`yosys`) | live |
| STA | sta-fix | violation report → ECO | setup/hold clean on OpenSTA | live |
| PD | place-route | netlist → placed/routed DB | DRC/LVS clean via OpenROAD adapter | roadmap |
| K库 | char-lib | cell netlists → liberty | lib timing vs SPICE correlation within tol | roadmap |
| IP | ip-integ | IP spec → wrapper + tests | interface protocol checks pass | ready |

## Honest gaps

- DFT/PD/K库 need ATPG, place-route and SPICE characterization adapters; the tool contract
  reserves adapter slots but the sandbox ships none of them. Their criteria are written now
  so the contracts are reviewable before any compute is spent.
- `cov-close` and `ip-integ` are `ready`, not `live`: admitting them requires the coverage
  instrumentation in `docs/eval-signoff.md` to land in the eval gate first.
- The catalog is deliberately narrower than a full CAD platform: project management and
  license orchestration are integration contracts (`docs/ops-runbook.md`), not tasks.