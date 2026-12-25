# Open vs commercial EDA semantics, and the adapter contract

> 中文版: [eda-semantic-delta.zh.md](eda-semantic-delta.zh.md)

The pipeline runs fully open-source. Commercial tools are optional adapters behind the same
HTTP contract (`rtlcodingagent/sandbox/server.py`), never a dependency.

| Capability | Open implementation | Commercial counterpart | Semantic delta to document |
|---|---|---|---|
| Compile / lint | Icarus v13, Verilator 5.038, slang/verible | VCS | Verilator is 2-state cycle-based: no X/Z propagation, no delay semantics; Icarus is 4-state event-driven |
| Functional sim | cocotb 2.0.1 on Icarus / Verilator | VCS + UVM | cocotb tests are Python coroutines; UVM sequences/phases need a commercial simulator to execute |
| Synthesis / area | Yosys 0.40 + liberty | Design Compiler | cell area from liberty units; Yosys mapping differs from DC; report area as relative, not absolute |
| Timing | OpenSTA | PrimeTime | WNS/TNS under same liberty + SDC; STA corners and derates differ |
| Power | OpenSTA `read_saif` / VCD activity | PrimeTime PX | activity annotation mode (SAIF vs VCD vs static default) must be recorded with every score |
| Testbench generation | RTL2UVM (generation track) + cocotb authoring | UVM authoring | RTL2UVM emits UVM; execution of UVM requires a commercial adapter, so open execution uses cocotb |

## Adapter contract

Any simulator/synthesis backend implements three endpoints with identical request/response
schemas: `/compile`, `/sim`, `/ppa`. Responses carry `simulator`, `version`, `semantic_mode`
(4-state/2-state, activity mode) so scores are never compared across incompatible semantics.

## Reward-hacking mitigation

- Functional reward averages the pass fractions from Icarus and Verilator; a verdict mismatch is
  flagged as `disagree` and blocks PPA, but keeps the averaged function score.
- PPA reward is gated behind both simulators passing all tests and cached by (code hash, constraints),
  so synthesis/STA cost is paid once per unique candidate.
- Every reward component is logged with its semantic mode; the reporter attributes failures
  per stage (syntax / disagree / sim_partial / sim_pass / ppa) instead of a single scalar.