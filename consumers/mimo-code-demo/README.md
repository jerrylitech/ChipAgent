# MiMo Code consumer demo

[MiMo Code](https://github.com/XiaomiMiMo/MiMo-Code) (MiMo team's terminal-native coding
assistant) is used here as a downstream consumer of the served endpoint: its
"Custom Provider" option takes any OpenAI-compatible API. Nothing in this repo depends
on MiMo Code specifically.

1. `make serve` (vLLM on :8000).
2. Install MiMo Code per its README and run `mimo`.
3. At first launch choose **Custom Provider** and register `http://localhost:8000/v1`
   with model `XiaomiMiMo/MiMo-V2.6-Flash` (see `models.json` as a starting example).
4. Ask MiMo Code for an RTL change; its compile/test tool calls can be routed to the
   sandbox service (`SANDBOX_URL`) to close the loop end to end.

This demo is the public evidence that the endpoint serves real agent workloads, not only
benchmarks.

> 中文版: [README.zh.md](README.zh.md)
