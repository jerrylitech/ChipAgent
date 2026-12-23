# Architecture

> 中文版: [architecture.zh.md](architecture.zh.md)

```
                 +----------------+        +-------------------+
  spec pool ---> | rollout worker | -----> | harness (Python)  |
                 | vLLM, OpenAI   |        | tool-call schema  |
                 +----------------+        | agent loop        |
                        ^                  +---------+---------+
                        |                            | standardized tool returns
                        |                            v
                 +------+-------+        +-------------------+
                 | verl trainer | <----- | sandbox service   |
                 | FSDP GRPO/   | reward | Docker: Icarus,   |
                 | DAPO,SFT,OPD |        | Verilator, cocotb,|
                 +--------------+        | Yosys, OpenSTA    |
                        |                +---------+---------+
                        |                          | spans/metrics/logs
                        v                          v
                 checkpoint registry        OpenTelemetry collector
                        |                          |
                        v                          v
                 eval runner + gate        Prometheus / Grafana / trace store
                                                   |
                                                   v
                                           dashboard (kanban) + bad-case mining
```

## Decoupling

- Rollout, verification and training are separate processes/hosts. The trainer never installs
  EDA tools; it calls the sandbox service over HTTP. This avoids simulator memory pressure on
  GPU nodes and lets sandbox capacity scale independently of GPU capacity.
- One vLLM endpoint serves rollout sampling, evaluation and external consumers. Weight sync
  between trainer and rollout follows verl's native mechanism (we track the MiMo team's
  [XiaomiMiMo/verl](https://github.com/XiaomiMiMo/verl) fork).
- The harness layer is a registry (`rtlcodingagent/harness/harness_registry.py`): white-box loops
  (ours, mimoagent) and black-box coding CLIs (pi, mini-swe-agent) are interchangeable
  adapters behind one `EpisodeTrace` and one tool-call/return contract
  (`rtlcodingagent/harness/tool_call_schema.py`), so RL trains across harnesses and no single loop
  is load-bearing.
- OPD adds a second vLLM endpoint for the teacher (`OPD_TEACHER_BASE_URL`): the student
  rolls out on-policy, the teacher scores the student's tokens, and the dense reverse-KL
  reward combines with the progressive outcome reward (`docs/training-objectives.md`).

## Sync vs async rollout

- Sync (default): generate batch -> verify -> update. Strictly on-policy, stable; long-tail
  simulations are bounded by per-task timeouts and batch-level deadline.
- Async (optional, `rtlcodingagent/train/configs/dapo.yaml` rollout mode): pipeline generation and training
  for higher GPU utilization; staleness bounded by max policy lag, documented in the config.
- EDA walltime spans seconds to minutes; timeouts, caching by (code hash, constraints) and
  the progressive reward (syntax -> function -> PPA) keeps verification cost bounded.
- Cluster topology: data on Ray Data, training on verl (XiaomiMiMo/verl; Ray + FSDP /
  Megatron), inference on vLLM (TP/PP/DP + EP), verification on a sandbox replica pool
  (`docs/distributed.md`).

## Trace store

Every completion produces a span tree: generate -> compile -> sim -> ppa -> reward. Spans are
exported via OTLP and batched to Parquet (`artifacts/traces/`) so failures can be mined with
SQL and fed back into data rules (see `docs/ops-runbook.md`).