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

## 难例响应阶梯

升级有序；只有下一级做完、失败仍复现，才开上一级。

选 SFT 还是 RL 看失败形态，不看口味。SFT 的遗忘真实存在，但被回放锚、
砍 LR、逐切片早停约束住；RL 的漂移被 KL 锚按构造限制，且它优化过仿真门
而不是照抄某段纠正过的 RTL。所以：缺知识（模型从未产出过正确写法）走
增量 SFT——policy gradient 注入不了策略支撑集之外的语法与工具语义。会但
不稳（正确写法在支撑集内、出现频率不对）且奖励可机械验证、任务有池子
规模的，RL 优先。几十条原始坏例上开 RL 就是背那几十条，所以 RL 在任务池
规模或模板化变体上才开，绝不对着二十条原始坏例开。部分正确且有验证器的
走 RFT；工具契约 bug 不训练。

| 级别 | 修复类别 | 时机 | 成本 |
|---|---|---|---|
| 1. 数据规则 / 契约 | 错标、缺字段、工具契约 bug | 永远先做 | 小时级，不训练 |
| 2. 增量 SFT | 知识型缺口（缺模式、格式漂移） | 一级后仍复现 | 一次 SFT，人审 + 现有配比 |
| 3. RFT | 部分正确（能编译、行为错）且有验证器 | 二级后仍复现 | 教师生成上拒绝采样 |
| 4. RL（GRPO/DAPO） | 探索 / 信用分配型失败，奖励可机械验证（仿真门、PPA 约束） | 能力型，奖励可查 | 在挖掘任务上一个 RL 周期 |

- 绝不训练未归因的失败；每条挖掘行都记录归因（规划 / 工具 / 参数 / 判断 /
  恢复）。
- 增量 SFT 把挖掘数据压在配比 30% 以内，其余做回放，一批坏例重写不了模型
  （`docs/dataset-budget.zh.md`）。
- RL 只收奖励可机械验证的任务；挖掘出的难例任务以 2x 采样权重进 RL 池，一个
  周期后回落 1x（`data/dataset-budget.yaml`）。
- 每个训练修复必须过 eval gate 且不回退其他切片；拿一个基准换另一个基准的
  修复不是修复。

### 增量训练参数

| 级别 | 新 : 旧 配比 | 轮次 | 停止 |
|---|---|---|---|
| 增量 SFT | 挖掘人审 <= 30% : 回放 >= 70%，按 `data/dataset-budget.yaml` 配比 | 1-2 epoch，LR 为基座 SFT 的 1/3-1/5 | eval gate 早停 |
| RFT | 仅仿真验证通过样本，<= 单轮配比 40% | 一轮拒绝采样（G=4-8）+ 1-2 epoch，最多 2 轮 | 保留率变平 |
| RL（GRPO/DAPO） | 难例任务在现有池内 2x 权重一个周期，之后回落 1x | 一个周期：从当前 checkpoint 续跑 100-300 steps，G=8、KL 锚定 | 奖励平台期或切片回退 |

回放按当前配比文档采样，不是均匀采样：它是防遗忘的锚。同一聚类连续两个周
周期复现，退回第 1 级——修复类别判错了。每个晋升周期重写
`artifacts/eval/baseline.json`，增量轮绝不对着旧基线训练。

## 上线前检查清单

1. **数据**：漏斗计数已记录；污染门干净（对 VerilogEval / RTLLM / CVDP 的
   8-gram 重叠 <= 0.2，`docs/safety-playbook.zh.md`）；
   `data/dataset-budget.yaml` 与实测计数对账；data card 发布。
2. **评测**：`make eval` 逐切片优于 `artifacts/eval/baseline.json`
   （VerilogEval / RTLLM / CVDP 上的 pass@k，绝不看一个混合数字）；smoke 层
   绿；整轮 eval 双仿真分歧率 < 1%。
3. **安全**：红蓝对抗门签核（reward hacking、验证器漏洞、硬件木马、污染），
   按 `docs/safety-playbook.zh.md`。
4. **运维**：看板与告警路由在线（`rtlcodingagent/telemetry/`）；回滚演练做过
   （改指 MODEL、确认上一 checkpoint 正常服务）；registry 保留最近三个晋升
   checkpoint 及 eval 报告；license 回落告警已接。
5. **发布产物**：checkpoint + model card + data card + eval 报告；release tag
   钉死 checkpoint 摘要 + `data_version`；看板快照归档。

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

## 用户反馈采集与核验

- smoke dashboard 的运维面板把反馈提交到本地采集器
  `http://127.0.0.1:8787/feedback`。启动命令：
  `python -m rtlcodingagent.harness.user_feedback_collector serve`；记录写入
  `artifacts/user-feedback.jsonl`（可用 `--store` 覆盖）。
- 发送失败或离线时，提交留在浏览器 `localStorage` 的 `rtl-feedback-queue`，
  下次加载 dashboard 自动重试；表单也可把当前队列下载为 JSONL。每条提交包含
  分类、严重级别、阶段、摘要、详情、期望行为、可选的 trace / gate / flow /
  task 引用与显式数据增强同意。不采集音频与凭据。
- HTTP 契约：`POST /feedback`（新建返回 201，重复 `feedback_id` 返回 200）、
  `GET /healthz`、`GET /feedback/summary`；超过 64 KiB 的请求被拒绝。
- 核验与导出：
  `python -m rtlcodingagent.harness.user_feedback_collector status --id <feedback_id> --status verified --note "<note>"`、
  `... summary`、`... export --out artifacts/feedback-augmentation.jsonl`。
  状态为 `submitted`、`triaged`、`verified`、`rejected`；只有 `verified` 且
  同意的记录会导出为数据增强候选。
- 导出的候选带着 `trace_ref` 进入数据增强或回归队列；未核验反馈绝不直接训练。