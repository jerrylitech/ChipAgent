# Context、本体、记忆、MCP、Skill 与 Tool

模型只能看到 harness 打包进去的东西。本文定义让 IC 任务对 Agent 可理解的各层：**本体**
（项目里存在什么）、**Context pack**（本任务此刻需要什么）、**记忆**（跨轮次与任务保留
什么）、**Skill 注册表**（工作怎么做）、**MCP 网关**（工具如何暴露）、**Tool 契约**
（沙箱会执行什么）。

## 本体

实体与关系，以版本化 YAML 存于 trace store 旁：

```yaml
project: {id: prj-01, repo: git-ref, nodes: [工艺节点], foundry: 公开 PDK}
spec: {id: sp-12, project: prj-01, version: v3, hash: sha256:...}
design_stage: {id: st-rtl, project: prj-01, order: 3, depends_on: [st-spec]}
data_version: {id: dv-2026-12, spec: sp-12, funnel_release: r41}
flow_dep: {from: st-syn, to: st-sta, artifact: netlist, constraint: sdc-v2}
issue_record: {id: is-88, stage: st-sta, symptom: hold violation, fix: eco-14, trace: tr-901}
```

关系：project 1-N spec；spec 1-N data_version；design_stage 有序且带 `depends_on`；
flow_dep 携带产物与约束版本；issue_record 关联 症状 → 修复 → 轨迹。历史问题是一等公民：
检索按 stage + 症状相似度排序，"这个 hold 违例我们见过"是查询，不是口口相传。

## Context pack

每任务由 harness 组装：spec 摘录（钉死 hash）、当前设计阶段、钉死的数据版本、上游
flow_dep 产物、top-k issue_record、以及来自 `docs/ic-task-taxonomy.zh.md` 的正确性标准。
pack 计算 hash；hash 落入轨迹（`docs/trajectory-schema.zh.md`），任何结果都可对 Agent
当时看到的精确 context 复现。检索是对本体 + trace store 的 RAG，绝不对原始日志做。

## 记忆

### 动态记忆

动态记忆分为五个存储，写入规则各自独立：

| 存储 | 作用域 | 内容 | 读写规则 |
| --- | --- | --- | --- |
| Context pack | 每任务 | spec 摘录、阶段、钉死数据版本、上游产物 | 每任务重建；hash 落入轨迹 |
| 轮次草稿 | 每轮次 | 工具结果、失败断言、待验证假设 | 仅追加；episode 结束清空 |
| 问题记忆 | 每问题族 | 症状、根因、工程师签收修正、trace id | 复用前须工程师签收 |
| 语义注册表 | 每发布 | 本体 + Skill 注册表 + 工具 schema | 按发布钉死 hash |
| 记忆防护 | 默认拒绝 | 专有 RTL 与许可库内容 | 写入前脱敏 + schema 校验 |

每次评分记录 context hash；问题记忆复用前必须有工程师签收的修正。专有 RTL 与
许可内容在任何写入前拒绝。

### 静态记忆

静态记忆包含带版本、hash 固定的规范与阻塞 checklist，只包含 RTL agent 应当看到的
内容，而不是从流量中学到的上下文。checklist 属于静态记忆，不再单独设存储。Agent 按阶段
检索，每条轨迹在 context snapshot 中记录注册表 hash。规范像代码一样版本化，变更前须
重跑 eval gate 才可晋升。

固定规范（仅 agent 可见）：`docs/ic-task-taxonomy.zh.md`、
`docs/context-ontology.zh.md`、`docs/data-spec.zh.md`、
`docs/safety-playbook.zh.md`。内部训练、评测与拓扑文档（`docs/reward-design.zh.md`、
`docs/eval-signoff.zh.md`、`docs/distributed.zh.md`）不进入 agent 上下文。
阻塞 checklist 绑定到阶段：

| Checklist | 阶段 | 阻塞规则 |
|---|---|---|
| `interface-contract` | rollout | 提交前模块端口与任务骨架一致 |
| `tool-contract` | rollout | 工具名与类型化参数符合沙盒 schema |
| `dual-sim-signoff` | 评测 | 晋升前 Icarus 与 Verilator 结果一致 |
| `functional-signoff` | 评测 | 声明的 functional bin 关闭且不回归 |
| `ppa-signoff` | 评测 | 开启时 PPA 保持在声明包络内 |
| `failure-report` | 评测 | 失败运行报告归因与 trace id |

看板 Memory 区块同时展示静态记忆（计数、规范表与 checklist 表）与动态记忆各存储。
工具（工具执行表与工具调用契约）与记忆并列展示。

## Skill 注册表

skill = 带 prompt 模板、tool 白名单与正确性契约的命名过程：

```yaml
skill: cov-close
inputs: [coverage_report, rtl_hash]
tools: [sim, coverage, lint]
contract: 目标 bin 关闭 且 无 coverage 回归
prompt_template: skills/cov-close.md
```

skill 像代码一样版本化；skill 变更须重跑 eval gate 方可晋升。注册表包含内部
Skill（`cov-close`、`tool-contract`），以及参考开源仓库 `phamcuong21478/rtl-skills`
（Apache-2.0）的 RTL/EDA 工作流 Skill：`varch`、`vdesign`、`vfill`、`vexplain`、
`vdoc`、`vsynth`、`vtestgen`、`vtestrun`、`vdebug`、`vflow`。开源 Skill 是
prompt/工作流参考，不是运行时依赖；每次调用仍走沙箱 Tool 契约。

## MCP 网关

工具暴露遵循 Model Context Protocol 形态：每个服务声明工具、类型化输入/输出
schema、传输与权限范围。网关规则：

- **传输**：本地沙箱工具用 stdio；内部 trace store 用 HTTP。
- **鉴权**：按服务划分 scope；默认拒绝的工具白名单。
- **Schema 钉死**：每次发布钉死 MCP 工具描述与 JSON schema hash。
- **镜像**：每个 MCP 描述镜像为 OpenAI 工具 schema 供 agent loop 使用。
- **审计**：每次调用记录服务、工具、scope、参数摘要、结果状态与 trace id；
  自由 shell 调用保持为 0。
- **失败处理**：超时与拒绝返回带 span 的结构化结果。

## Tool 契约

每 tool 一份 MCP 风格 schema：name、类型化 args、类型化 returns、timeout、license 类别
（`open` | `commercial-queued`）。EDA 二进制绝不在 driver 上跑：沙箱
（`rtlcodingagent/sandbox/server.py`）执行并返回结构化反馈（exit、stdout 摘要、产物 hash、coverage/STA
摘要）。tool 反馈是轨迹的一段，不是日志 blob，这正是过程奖励与信用分配可行的前提
（`docs/reward-design.zh.md`）。

## 已知缺口

从真实项目跟踪器摄入本体是契约而非已交付连接器；仓库交付 schema 与 packer/检索契约，
packer 模块、检索排序与跟踪器 webhook 为路线图项，以 harness issue 跟踪。