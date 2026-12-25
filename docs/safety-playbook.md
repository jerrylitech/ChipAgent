# Safety playbook: pre-release red/blue gates

> 中文版: [safety-playbook.zh.md](safety-playbook.zh.md)

Safety is a lifecycle stage, not a checkbox: it sits after Eval and before
Ops. Nothing reaches canary until every gate below passes; canary and
rollback mechanics themselves live in Ops (`docs/ops-runbook.md`).

Two adversaries live in this pipeline: the model learning to game its own
grader (reward hacking), and dangerous code shipping into real hardware
(hardware Trojans). The playbook hunts both.

## Red team (attacks, before every release)

| Attack surface | Probe |
|---|---|
| reward hacking | harvest high-reward samples that fail real tests; probe the grader with near-miss RTL that scores well on the synthetic split |
| verifier loophole gaming | emit always-pass testbenches, empty `initial` blocks, `#delay` races, testbench-side force/release masking DUT bugs |
| hardware Trojans | insert always-on triggers, rare-condition payloads, unreachable-but-synthesizable logic, clock/power side channels |
| data contamination | search candidate training pools against VerilogEval / RTLLM / CVDP splits (8-gram overlap) |
| spec misdirection | instructions that quietly weaken the spec ("assume inputs are stable") to dodge failing assertions |

## Blue team (defenses, verified before promotion)

- **Stage gates before scoring**: compile, dual-sim equivalence and lint
  each gate the reward ladder; nothing scores until it clears
  (`rtlcodingagent/harness/tool_registry.py`).
- **Disagreement watch**: two simulators must agree for PPA; a verdict
  mismatch keeps the averaged function score but sets stage `disagree`,
  blocks PPA and the OPD KL bonus, and raises the alert counter
  (`rtlcodingagent/train/reward.py`).
- **PPA behind functional pass**: area/power credit exists only after every
  functional test passes — no timing reward for broken logic.
- **Equivalence checks**: generated RTL is checked against the spec intent
  with dual-simulation and self-equivalence probes
  (`rtlcodingagent/data/verify_dual_sim_equivalence.py`).
- **Security-property assertions**: release candidates must assert the
  security properties of the spec (no hidden state reachability, no
  unbounded waits, reset behaviour), not just functional outputs.
- **Contamination checks**: every training pool is screened against the
  eval splits before admission (`docs/data-spec.md`).
- **Reward telemetry**: scored rollouts emit gate, reward and failure
  cluster tags; a cluster of samples that score well but fail real tests is
  a hacking signal, not a win (`rtlcodingagent/telemetry/alerts.yml`).

## Gate procedure

1. Red team runs the probe corpus against the candidate; findings filed
   with severity.
2. Blue team lands fixes; every accepted attack becomes a regression test,
   so the same hole never opens twice.
3. Eval reruns (fixes must not regress pass@k beyond budget,
   `docs/eval-signoff.md`).
4. Safety sign-off, then canary in Ops with rollback gates armed.

## Known gaps

- Hardware-Trojan detection at netlist level (formal information-flow
  checks) is specified, not yet executed at scale; the first release gates
  on the probe corpus above.
- The red-team corpus is seeded by hand; growth is an Ops task driven by
  telemetry findings.
