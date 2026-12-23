# 轨迹 schema

奖励的诚实程度取决于背后记录的诚实程度。每条 rollout 写一条六段关联的轨迹，使
"task — context — Agent 操作 — 工具反馈 — 工程师修正 — 工程结果" 永远可 join。

```yaml
trace_id: tr-901
task: {id: rtl-repair, taxonomy_rev: v4, criterion: 失败测试转通过且无回归}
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

## 分段契约

- **task**：钉死分类学修订版，日后标准变更绝不改写历史。
- **context_snapshot**：来自 `docs/context-ontology.zh.md` 的带 hash pack；复现性钥匙。
- **actions**：每次 tool call 或编辑一条，带 skill 名与 token 成本——过程奖励与信用分配
  的操作单元（`docs/reward-design.zh.md`）。
- **tool_feedback**：结构化、类型化、带 hash；绝不用原始日志。coverage/STA 摘要住在这里，
  `docs/eval-signoff.zh.md` 的结果由此 join 进轨迹。
- **engineer_corrections**：type ∈ {fix, reject, redirect}；diff hash + 理由 + 角色。修正是
  最高价值训练信号：被接受的 fix 经 `rtlcodingagent/data/build_rejection_sampling_data.py` 成为 RFT 候选，reject 成为负例行，
  redirect 修订 skill 注册表——这些路由规则在修正钩子落地后启用。
- **outcome**：stage gate + reward 分量 + coverage/signoff + 晋升决策。

## 存储与挖掘

trace store（DuckDB + parquet，`docs/architecture.zh.md`）按列存各段；看板坏例页按
`(gate, coverage_delta, correction_type)` 聚类。"有工程师修正但 gate 通过"的轨迹是*静默
失败*簇——最值得挖的一类，因为单看 reward 会把它叫成功。

## 诚实的缺口

修正捕获是 harness CLI 契约（`rtlcodingagent/harness/pass_at_k_runner.py` 的 `accept-correction`）；钩子随 runner
修订落地。在此之前修正经看板 issue 模板进入，跟踪器侧自动摄入仍是
`docs/ops-runbook.zh.md` 里留桩的 webhook，不是已交付连接器。