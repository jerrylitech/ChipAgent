# Context、本体、Skill 与 Tool

模型只能看到 harness 打包进去的东西。本文定义让 IC 任务对 Agent 可理解的四层：**本体**
（项目里存在什么）、**Context pack**（本任务此刻需要什么）、**Skill 注册表**（工作怎么
做）、**Tool 契约**（沙箱会执行什么）。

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

## Skill 注册表

skill = 带 prompt 模板、tool 白名单与正确性契约的命名过程：

```yaml
skill: cov-close
inputs: [coverage_report, rtl_hash]
tools: [sim, coverage, lint]
contract: 目标 bin 关闭 且 无 coverage 回归
prompt_template: skills/cov-close.md
```

skill 像代码一样版本化；skill 变更须重跑 eval gate 方可晋升。

## Tool 契约

每 tool 一份 MCP 风格 schema：name、类型化 args、类型化 returns、timeout、license 类别
（`open` | `commercial-queued`）。EDA 二进制绝不在 driver 上跑：沙箱
（`rtlcodingagent/sandbox/server.py`）执行并返回结构化反馈（exit、stdout 摘要、产物 hash、coverage/STA
摘要）。tool 反馈是轨迹的一段，不是日志 blob，这正是过程奖励与信用分配可行的前提
（`docs/reward-design.zh.md`）。

## 诚实的缺口

从真实项目跟踪器摄入本体是契约而非已交付连接器；仓库交付 schema 与 packer/检索契约，
packer 模块、检索排序与跟踪器 webhook 为路线图项，以 harness issue 跟踪。