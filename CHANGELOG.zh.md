# 变更日志

[English](CHANGELOG.md) | 中文

格式遵循 [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)。

## [Unreleased]

### 新增
- 本地 smoke 测试方案（`docs/smoke-test.zh.md`、`make smoke` /
  `SMOKE_WITH_MODEL=1 make smoke`）：带 cocotb ground truth 与记录沙盒 fixture
  的 8-bit 计数器种子任务（`data/smoke/`）、把 golden patch 重放进真实奖励
  阶梯并写 EpisodeTrace JSON 的 smoke episode runner
  （`rtlcodingagent/harness/smoke_episode_runner.py`）、smoke profile 配置与
  golden 档测试。奖励阶梯现在把任务的 top 模块转发给沙盒。
- 除 Pi 外新增 Codex、Claude Code、MiMo Code 与 DeepSeek Harness 消费者演示
  （`consumers/codex-demo/`、`consumers/claude-code-demo/`、`consumers/mimo-code-demo/`、
  `consumers/deepseek-harness-demo/`），各自带原生配置样例与双语 README：第三方编程 CLI
  零改动消费所服务的 endpoint。
- `docs/engineering-challenges.zh.md`（含英文版）：逐阶段项目难点与麻烦点、
  关键设计判断、人与AI分工、期望结果与验收条件、相关文档与代码，覆盖
  八阶段生命周期。

### 变更
- 项目更名为 **RTL Coding Agent**（仓库 `jerrylitech/RTLCodingAgent`，Python 包
  `chipagent` -> `rtlcodingagent`）；定位为 Coding Agent 的派生子项目（基类：
  [jerrylitech/CodingAgent](https://github.com/jerrylitech/CodingAgent)）。
- 文档改为平实的工程师文风：去掉格言式标题与比喻。站点页逐阶段改为五段
  组织（项目难点与麻烦点、关键设计判断、人与AI分工、期望结果与验收条件、
  相关文档与代码）；`docs/architecture` 与 `docs/distributed` 的字符画改为
  mermaid，站点集群图改为 SVG。

## [0.1.0] - 2026-12-22

### 新增
- 首个公开 plan-only 版本：八阶段生命周期契约、脚本、配置、双语文档、
  纯 CPU CI（lint、格式、类型、测试）。
- MIT 许可证、贡献指南、安全政策、issue/PR 模板。

### 变更
- 收拢为单一顶层包（`rtlcodingagent/`），模块文件名改为描述性命名；
  所有 import、文档与站点链接同步更新。
