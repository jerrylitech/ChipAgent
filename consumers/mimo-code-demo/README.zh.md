> English: [README.md](README.md)

# MiMo Code 消费者演示

[MiMo Code](https://github.com/XiaomiMiMo/MiMo-Code)（MiMo 团队的终端原生编程助手）
在这里作为所服务 endpoint 的下游消费者：它的 Custom Provider 选项可接入任意
OpenAI-compatible API。本仓库没有任何环节特别依赖 MiMo Code。

1. `make serve`（vLLM 于 :8000）。
2. 按 MiMo Code 的 README 安装并运行 `mimo`。
3. 首次启动选择 **Custom Provider**，注册 `http://localhost:8000/v1`，模型
   `XiaomiMiMo/MiMo-V2.6-Flash`（`models.json` 为起始示例）。
4. 让 MiMo Code 做一次 RTL 修改；其 compile/test 工具调用可路由到沙盒服务
   （`SANDBOX_URL`），端到端闭环。

本演示是公开证据：该 endpoint 服务真实 agent 负载，而不只是 benchmark。
