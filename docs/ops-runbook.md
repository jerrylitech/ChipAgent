# Ops runbook

> 中文版: [ops-runbook.zh.md](ops-runbook.zh.md)

Operations is telemetry-first. The kanban (`rtlcodingagent/dashboard/`) is an analytics layer over the same
event store, not a separate source of truth.

## Telemetry stack

- OpenTelemetry SDK in harness, sandbox, serve and train (`rtlcodingagent/telemetry/opentelemetry_tracing.py`): traces,
  metrics, structured logs; OTLP -> collector (`rtlcodingagent/telemetry/collector.yaml`).
- Prometheus scrapes vLLM `/metrics`, sandbox and harness exporters, pushgateway (train),
  collector (`rtlcodingagent/telemetry/prometheus.yml`).
- Grafana dashboards-as-code (`rtlcodingagent/telemetry/grafana/`): rollout tok/s and TTFT, sandbox queue
  depth and sim walltime p95, reward mean/std and gate pass rates, eval pass@k over time.
- Trace store: span trees batched to Parquet (`artifacts/traces/`) for SQL bad-case mining.

## SLOs and alerts (`rtlcodingagent/telemetry/alerts.yml`)

| Signal | SLO | Alert |
|---|---|---|
| sandbox sim walltime p95 | < 30 s | page |
| sandbox timeout rate | < 2% | page |
| rollout throughput | > 2k tok/s per GPU | ticket |
| dual-sim disagreement rate | < 1% | ticket (reward-hacking watch) |
| eval gate | no pass@k regression vs baseline | block release |

## Retention

metrics 30d, traces 7d, logs 14d; funnel counters and eval results retained forever (small).

## Bad-case mining -> data rules

```sql
-- failures clustered by stage and source, from the trace store
SELECT gate,
       json_extract_string(attributes, 'source') AS source,
       count(*) AS n
FROM read_parquet('artifacts/traces/*.parquet')
WHERE gate NOT IN ('sim_pass', 'ppa')
GROUP BY 1, 2 ORDER BY n DESC;
```

Each cluster becomes a GitHub issue (template: repro, trace id, gate, hypothesis). Accepted
issues add a regression test to `tests/` and a data rule to `rtlcodingagent/data/`, then the funnel and eval
gate rerun. This closes the loop from production behavior to data and training config.

## Bad-case response ladder

Escalation is ordered; each rung only opens when the rung below it is done and
the failure recurs.

Choosing SFT or RL is a failure-shape question, not a taste question. SFT
forgetting is real but bounded by the replay anchor, the LR cut and per-slice
early stop; RL bounds drift by construction (KL anchor) and optimizes passing
sim gates instead of copying one corrected RTL snippet. So: missing knowledge
(the model never produced the correct construct) goes to incremental SFT -
policy gradient cannot inject syntax or tool semantics outside the policy
support. Capable-but-unstable failures (correct construct in support, wrong
frequency) with mechanically checkable rewards and a pool of tasks go to RL
first. Hard-case RL on a handful of episodes overfits those episodes, so RL
opens at pool scale or with templated variants, never on the twenty raw bad
cases. Partial correctness with a verifier goes to RFT; tool-contract bugs are
not trained at all.

| Rung | Fix class | When | Cost |
|---|---|---|---|
| 1. data rule / contract | wrong labels, missing fields, tool contract bug | always first | hours, no training |
| 2. incremental SFT | knowledge-shaped gaps (missing patterns, format drift) | recurs after rung 1 | one SFT pass, human-reviewed + current mix |
| 3. RFT | partial correctness (compiles, wrong behavior) and a verifier exists | recurs after rung 2 | rejection sampling on teacher generations |
| 4. RL (GRPO/DAPO) | exploration / credit-assignment failures with verifiable reward (sim gates, PPA constraints) | capability-shaped, reward is checkable | one RL cycle on the mined tasks |

- Never train on unattributed failures; attribution (planning / tool / params /
  judgment / recovery) is recorded on every mined row.
- Incremental SFT caps mined data at 30% of the mix and keeps the rest as
  replay, so one bad-case batch cannot rewrite the model
  (`docs/dataset-budget.md`).
- RL takes only tasks whose reward is mechanically checkable; mined hard-case
  tasks join the RL pool at 2x sampling weight for one cycle, then decay to 1x
  (`data/dataset-budget.yaml`).
- Every trained fix must pass the eval gate without regressing other slices;
  a fix that trades one benchmark for another is not a fix.

### Incremental training parameters

| Rung | new : old mix | rounds | stop |
|---|---|---|---|
| incremental SFT | mined human-reviewed <= 30% : replay >= 70% at the `data/dataset-budget.yaml` mix | 1-2 epochs, LR 1/3-1/5 of base SFT | eval gate early stop |
| RFT | kept sim-verified samples only, <= 40% of the pass mix | one rejection-sampling round (G=4-8) + 1-2 epochs, max 2 rounds | kept yield flattens |
| RL (GRPO/DAPO) | hard-case tasks 2x weight in the existing pool for one cycle, then 1x | one cycle: 100-300 steps from the current checkpoint, G=8, KL-anchored | reward plateaus or a slice regresses |

Replay follows the current mixing doc, not a uniform sample: it is the anchor
against forgetting. The same cluster recurring in two consecutive weekly
cycles returns to rung 1 - the fix class was wrong. Every promoted cycle
rewrites `artifacts/eval/baseline.json`, so an incremental pass never trains
against a stale baseline.

## Pre-launch checklist

1. **Data**: funnel counters recorded; contamination gate clean (8-gram
   overlap <= 0.2 vs VerilogEval / RTLLM / CVDP,
   `docs/safety-playbook.md`); `data/dataset-budget.yaml` reconciled against
   measured counters; data card published.
2. **Eval**: `make eval` beats `artifacts/eval/baseline.json` per slice
   (pass@k on VerilogEval / RTLLM / CVDP, never one blended number); smoke
   tier green; dual-sim disagreement < 1% over the eval run.
3. **Safety**: red/blue gates signed off (reward hacking, verifier loopholes,
   hardware Trojans, contamination) per `docs/safety-playbook.md`.
4. **Ops**: dashboards and alert routes live (`rtlcodingagent/telemetry/`);
   rollback drill done (repoint MODEL, confirm the previous checkpoint
   serves); registry holds the last three promoted checkpoints with eval
   reports; license-fallback alert wired.
5. **Release artifacts**: checkpoint + model card + data card + eval report;
   release tag pins checkpoint digest + `data_version`; dashboard snapshot
   archived.

## Release gates and rollback

1. `make test lint` green; sandbox smoke green.
2. `make eval` beats or matches `artifacts/eval/baseline.json` (gate exits non-zero otherwise).
3. Publish checkpoint + data card + model card; tag release; dashboard snapshot archived.
4. Rollback = repoint `rtlcodingagent/serve/launch_vllm.sh` MODEL to the previous registered checkpoint;
   registry keeps last three promoted checkpoints with their eval reports.

## EDA license and project-management integration

- **License classes**: every tool contract carries `open` or `commercial-queued`
  (`docs/context-ontology.md`). Open tools (yosys, OpenSTA, Icarus, Verilator, cocotb) need
  no license and are the default path.
- **Checkout queue**: commercial adapters request a license through a per-pool quota queue
  with a bounded wait; on timeout the job falls back to the open-tool path and records
  `license_fallback=true` in tool feedback. Telemetry: `LicenseWaitSeconds`,
  `LicenseFallbackRate`; alert when fallback rate > 5% over 1 h (capacity or quota problem,
  not a model problem).
- **Project management**: webhook contract only — task created/updated/closed events map to
  trace-store task rows; issue records map to ontology `issue_record`; engineer corrections
  map to trajectory `engineer_corrections` (`docs/trajectory-schema.md`). No PM vendor is
  assumed; the connector is stubbed and the contract is the deliverable.
- **Git and data platform**: release tags pin checkpoint + data card + funnel release;
  `data_version` in the context pack is the join key between Git, the funnel and the trace
  store, so any promoted result is traceable to one commit and one data release.

## User feedback collection and verification

- The smoke dashboard ops panel posts feedback to the local collector at
  `http://127.0.0.1:8787/feedback`. Start it with
  `python -m rtlcodingagent.harness.user_feedback_collector serve`; records land
  in `artifacts/user-feedback.jsonl` (override with `--store`).
- Failed or offline submissions stay in browser `localStorage` under
  `rtl-feedback-queue` and retry on the next dashboard load. The form can also
  download the queue as JSONL. Each submission carries category, severity,
  stage, summary, details, expected behavior, optional trace/gate/flow/task
  references and explicit augmentation consent. Audio and credentials are not
  collected.
- HTTP contract: `POST /feedback` (201 on create, 200 on duplicate
  `feedback_id`), `GET /healthz`, `GET /feedback/summary`; requests over 64 KiB
  are rejected.
- Triage and export:
  `python -m rtlcodingagent.harness.user_feedback_collector status --id <feedback_id> --status verified --note "<note>"`,
  `... summary`, and
  `... export --out artifacts/feedback-augmentation.jsonl`. Statuses are
  `submitted`, `triaged`, `verified` and `rejected`; only `verified` records with
  consent are exported as augmentation candidates.
- Exported candidates enter the augmentation or regression queue with their
  `trace_ref`; unverified feedback never trains directly.