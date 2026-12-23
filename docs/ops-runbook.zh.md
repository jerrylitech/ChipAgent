> English: [ops-runbook.md](ops-runbook.md)

# 运维手册

运维以 telemetry 为本。看板（`rtlcodingagent/dashboard/`）是同一事件存储之上的分析层，不是独立事实源。

## Telemetry 栈

- harness、sandbox、serve、train 内埋 OpenTelemetry SDK（`rtlcodingagent/telemetry/opentelemetry_tracing.py`）：traces、
  metrics、结构化 logs；OTLP -> collector（`rtlcodingagent/telemetry/collector.yaml`）。
- Prometheus 抓取 vLLM `/metrics`、sandbox 与 harness exporter、pushgateway（train）、
  collector（`rtlcodingagent/telemetry/prometheus.yml`）。
- Grafana dashboard-as-code（`rtlcodingagent/telemetry/grafana/`）：rollout tok/s 与 TTFT、沙盒队列深度与
  sim 墙钟 p95、reward 均值/方差与逐门通过率、eval pass@k 随时间变化。
- Trace store：span 树批量落 Parquet（`artifacts/traces/`），供 SQL bad-case 挖掘。

## SLO 与告警（`rtlcodingagent/telemetry/alerts.yml`）

| 信号 | SLO | 告警 |
|---|---|---|
| sandbox sim 墙钟 p95 | < 30 s | page |
| sandbox timeout 率 | < 2% | page |
| rollout 吞吐 | > 2k tok/s 每 GPU | ticket |
| 双仿真分歧率 | < 1% | ticket（reward-hacking 监视） |
| eval gate | pass@k 相对基线不回退 | 阻断发布 |

## Retention

metrics 30d、traces 7d、logs 14d；漏斗计数与 eval 结果永久保留（体量小）。

## Bad-case 挖掘 -> 数据规则

```sql
-- 从 trace store 按 stage 与来源聚类失败
SELECT gate,
       json_extract_string(attributes, 'source') AS source,
       count(*) AS n
FROM read_parquet('artifacts/traces/*.parquet')
WHERE gate NOT IN ('sim_pass', 'ppa')
GROUP BY 1, 2 ORDER BY n DESC;
```

每个聚类成为一个 GitHub issue（模板：repro、trace id、gate、假设）。被接受的 issue 向
`tests/` 加回归测试、向 `rtlcodingagent/data/` 加数据规则，然后重跑漏斗与 eval gate。由此闭环：生产行为
-> 数据与训练配置。

## 发布门与回滚

1. `make test lint` 绿；sandbox smoke 绿。
2. `make eval` 优于或持平 `artifacts/eval/baseline.json`（否则 gate 非零退出）。
3. 发布 checkpoint + data card + model card；打 release tag；归档看板快照。
4. 回滚 = 将 `rtlcodingagent/serve/launch_vllm.sh` 的 MODEL 指回上一个注册 checkpoint；registry 保留最近
   三个晋升 checkpoint 及其 eval 报告。

## EDA license 与项管集成

- **License 类别**：每份 tool 契约携带 `open` 或 `commercial-queued`
  （`docs/context-ontology.zh.md`）。开源工具（yosys、OpenSTA、Icarus、Verilator、cocotb）
  免 license，是默认路径。
- **Checkout 队列**：商业适配器经每池配额队列申请 license，等待有界；超时则 job 回落到
  开源工具路径，并在 tool feedback 记 `license_fallback=true`。遥测：
  `LicenseWaitSeconds`、`LicenseFallbackRate`；1 h 内回落率 > 5% 告警（容量或配额问题，
  不是模型问题）。
- **项目管理**：仅 webhook 契约——task created/updated/closed 事件映射到 trace store 的
  task 行；issue 记录映射到本体 `issue_record`；工程师修正映射到轨迹
  `engineer_corrections`（`docs/trajectory-schema.zh.md`）。不假设任何 PM 厂商；连接器
  留桩，契约即交付物。
- **Git 与数据平台**：release tag 钉死 checkpoint + data card + 漏斗 release；context pack
  中的 `data_version` 是 Git、漏斗与 trace store 之间的 join key，任何晋升结果可追溯到
  一个 commit 与一次数据 release。