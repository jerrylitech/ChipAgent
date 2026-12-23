# Claude Code consumer demo

[Claude Code](https://github.com/anthropics/claude-code) (Anthropic's coding agent CLI)
is used here as a downstream consumer of the served endpoint. Claude Code speaks the
Anthropic Messages API; recent vLLM exposes that route (`/v1/messages`) next to the
OpenAI routes, so the same endpoint serves it unchanged. Nothing in this repo depends
on Claude Code specifically.

1. `make serve` (vLLM on :8000).
2. Install Claude Code per its README.
3. Merge `settings.json` into `.claude/settings.json` (or export the same variables):
   `ANTHROPIC_BASE_URL=http://localhost:8000` plus model-alias variables mapping every
   Claude tier to `XiaomiMiMo/MiMo-V2.6-Flash`, so no call can escape to a remote model
   name (alias variable names vary by Claude Code version — map the ones yours honors).
4. Ask Claude Code for an RTL change; its compile/test tool calls can be routed to the
   sandbox service (`SANDBOX_URL`) to close the loop end to end.

On a vLLM that predates the `/v1/messages` route, put an Anthropic-to-OpenAI translation
proxy (e.g. LiteLLM) between Claude Code and the endpoint; the rest is unchanged.

This demo is the public evidence that the endpoint serves real agent workloads, not only
benchmarks.

> 中文版: [README.zh.md](README.zh.md)
