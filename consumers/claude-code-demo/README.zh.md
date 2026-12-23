> English: [README.md](README.md)

# Claude Code 消费者演示

[Claude Code](https://github.com/anthropics/claude-code)（Anthropic 的编程 Agent CLI）
在这里作为所服务 endpoint 的下游消费者。Claude Code 说的是 Anthropic Messages API；
较新的 vLLM 在 OpenAI 路由旁原生暴露该路由（`/v1/messages`），因此同一 endpoint
零改动即可服务它。本仓库没有任何环节特别依赖 Claude Code。

1. `make serve`（vLLM 于 :8000）。
2. 按 Claude Code 的 README 安装。
3. 将 `settings.json` 并入 `.claude/settings.json`（或导出同样的变量）：
   `ANTHROPIC_BASE_URL=http://localhost:8000`，再把每个 Claude 档位的模型别名变量
   都映射到 `XiaomiMiMo/MiMo-V2.6-Flash`，确保没有请求逃逸到远程模型名（别名变量
   名随 Claude Code 版本而变——映射你的版本实际读取的那些）。
4. 让 Claude Code 做一次 RTL 修改；其 compile/test 工具调用可路由到沙盒服务
   （`SANDBOX_URL`），端到端闭环。

若你的 vLLM 早于 `/v1/messages` 路由，在 Claude Code 与 endpoint 之间放一个
Anthropic-to-OpenAI 翻译代理（如 LiteLLM）即可，其余不变。

本演示是公开证据：该 endpoint 服务真实 agent 负载，而不只是 benchmark。
