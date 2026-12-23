> English: [README.md](README.md)

# Codex 消费者演示

[Codex](https://github.com/openai/codex)（Apache-2.0）在这里作为所服务 endpoint
的下游消费者：通过自定义 `model_providers` 条目接入普通 OpenAI-compatible provider。
本仓库没有任何环节特别依赖 Codex。

1. `make serve`（vLLM 于 :8000）。
2. 按 Codex 的 README 安装。
3. 将 `config.toml` 并入 `~/.codex/config.toml`：自定义 provider 指向
   `http://localhost:8000/v1`，模型 `XiaomiMiMo/MiMo-V2.6-Flash`（键名按你的
   Codex 版本调整）。
4. `export RTLCODINGAGENT_VLLM_API_KEY=local`（vLLM 忽略鉴权；CLI 只要求该 key
   存在），然后让 Codex 做一次 RTL 修改；其 compile/test 工具调用可路由到沙盒
   服务（`SANDBOX_URL`），端到端闭环。

本演示是公开证据：该 endpoint 服务真实 agent 负载，而不只是 benchmark。
