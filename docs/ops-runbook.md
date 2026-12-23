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