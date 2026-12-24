> English: [README.md](README.md)

# DeepSeek Harness 消费者演示

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)（MIT，文档见
<https://deepseek-harness.github.io/deepseek-harness/>）是所服务 endpoint 的下游消费者：
它可以使用任意 OpenAI-compatible provider，不是必需 harness，也不是训练依赖。

1. `make serve`（vLLM 于 `:8000`）。
2. `export RTLCODINGAGENT_VLLM_API_KEY=local`（provider 条目通过 `apiKeyEnv` 从该环境变量
   读取 key）。
3. 将 `cordis.patch.yml` 复制到 `$DSH_HOME/profiles/web/cordis.patch.yml`（`dsh web`
   默认 profile），或在 Settings -> Models -> Custom model API 中添加 provider。
4. 运行 `npx @deepseek-ai/dsh web`（Web UI 默认 `http://127.0.0.1:3080`）。
5. 让 DeepSeek Harness 做一次 RTL 修改；其 compile/test 工具调用可路由到沙盒服务
   （`SANDBOX_URL`），端到端闭环。
