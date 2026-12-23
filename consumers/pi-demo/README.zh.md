> English: [README.md](README.md)

# Pi 消费者演示

[Pi](https://github.com/earendil-works/pi)（MIT，TypeScript）在这里作为所服务 endpoint
的下游消费者：一个普通 OpenAI-compatible provider。Pi 同时是多 harness RL 中若干可选
黑盒 harness 之一（`rtlcodingagent/harness/harness_registry.py`）——绝非唯一 harness，
也没有任何环节特别依赖它。

1. `make serve`（vLLM 于 :8000）。
2. 按 Pi 的 README 安装。
3. 将 Pi 的 OpenAI-compatible provider 指向 `http://localhost:8000/v1`，模型
   `XiaomiMiMo/MiMo-V2.6-Flash`（`models.json` 为起始示例，键名按你的 Pi 版本调整）。
4. 让 Pi 做一次 RTL 修改；其 compile/test 工具调用可路由到沙盒服务（`SANDBOX_URL`），
   端到端闭环。

本演示是公开证据：该 endpoint 服务真实 agent 负载，而不只是 benchmark。