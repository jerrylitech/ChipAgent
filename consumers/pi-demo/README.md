# Pi consumer demo

[Pi](https://github.com/earendil-works/pi) (MIT, TypeScript) is used here purely as a
downstream consumer of the served endpoint: an ordinary OpenAI-compatible provider.
The training harness does not depend on Pi in any way.

1. `make serve` (vLLM on :8000).
2. Install Pi per its README.
3. Point Pi's OpenAI-compatible provider at `http://localhost:8000/v1` with model
   `XiaomiMiMo/MiMo-V2.6-Flash` (see `models.json` as a starting example; adjust keys
   to your Pi version).
4. Ask Pi for an RTL change; its compile/test tool calls can be routed to the sandbox
   service (`SANDBOX_URL`) to close the loop end to end.

This demo is the public evidence that the endpoint serves real agent workloads, not only
benchmarks.

> 中文版: [README.zh.md](README.zh.md)