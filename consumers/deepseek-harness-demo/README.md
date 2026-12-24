# DeepSeek Harness consumer demo

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (MIT, docs at
<https://deepseek-harness.github.io/deepseek-harness/>) is a downstream consumer of the
served endpoint: it can use any OpenAI-compatible provider. It is not a required harness
or a training dependency.

1. `make serve` (vLLM on `:8000`).
2. `export RTLCODINGAGENT_VLLM_API_KEY=local` (the provider entry reads the key from this
   environment variable via `apiKeyEnv`).
3. Copy `cordis.patch.yml` to `$DSH_HOME/profiles/web/cordis.patch.yml` (default profile
   for `dsh web`) or add the provider in Settings -> Models -> Custom model API.
4. Run `npx @deepseek-ai/dsh web` (Web UI defaults to `http://127.0.0.1:3080`).
5. Ask DeepSeek Harness for an RTL change; its compile/test tool calls can be routed to
   the sandbox service (`SANDBOX_URL`) to close the loop end to end.

> 中文版: [README.zh.md](README.zh.md)
