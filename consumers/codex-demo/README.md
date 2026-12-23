# Codex consumer demo

[Codex](https://github.com/openai/codex) (Apache-2.0) is used here as a downstream
consumer of the served endpoint: an ordinary OpenAI-compatible provider via a custom
`model_providers` entry. Nothing in this repo depends on Codex specifically.

1. `make serve` (vLLM on :8000).
2. Install Codex per its README.
3. Merge `config.toml` into `~/.codex/config.toml`: a custom provider pointing at
   `http://localhost:8000/v1` with model `XiaomiMiMo/MiMo-V2.6-Flash` (adjust keys
   to your Codex version).
4. `export RTLCODINGAGENT_VLLM_API_KEY=local` (vLLM ignores auth; the CLI just needs
   the key to exist), then ask Codex for an RTL change; its compile/test tool calls
   can be routed to the sandbox service (`SANDBOX_URL`) to close the loop end to end.

This demo is the public evidence that the endpoint serves real agent workloads, not only
benchmarks.

> 中文版: [README.zh.md](README.zh.md)
