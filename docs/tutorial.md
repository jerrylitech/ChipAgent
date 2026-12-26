# Tutorial

This guide walks the whole lifecycle in order. Every step lists the command, what it produces,
and what to check before moving on. Two hardware profiles are supported throughout:

| Profile | Hardware | Use |
|---|---|---|
| smoke | 1 node, 1-8 GPUs (24 GB+), Docker | develop, debug, small corpora, single-node scripts |
| production | Flash: 2 nodes x 8 H100-80G; Pro: 8 nodes x 8 H100-80G; Ray cluster + sandbox pool | real training runs |

Nothing here requires a commercial EDA license.

## 0. Prerequisites

- Python 3.12+, Docker (with compose v2), git.
- Production only: Kubernetes + KubeRay, or a set of VMs with passwordless SSH and a shared
  filesystem (NFS/Lustre) for `artifacts/`.
- Liberty files for PPA: place `nangate45/typical.lib` (and optionally sky130) under
  `rtlcodingagent/sandbox/pdk/` — see `rtlcodingagent/sandbox/pdk/README.md`. Without them `/ppa` cannot run; the reward
  ladder still works with `REWARD_USE_PPA=0`.

```bash
git clone https://github.com/jerrylitech/RTLCodingAgent.git && cd RTLCodingAgent
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Check: `python -c "import ray, verl"` succeeds only after installing verl separately
(`pip install verl`); the repo pins it at kickoff. `make test` runs the pure unit tests
(reward ladder, OPD math, schema) without GPUs or network.

## 1. Sandbox: build and scale

```bash
make sandbox-build                 # rtlcodingagent/sim:0.1
SANDBOX_REPLICAS=4 make sandbox-up # replica pool, host ports 8080-8083
curl -s localhost:8080/healthz     # {"ok":true}
```

Single-node smoke instead: `docker run -p 8080:8080 -p 9100:9100 rtlcodingagent/sim:0.1`.

Check: `curl -s localhost:8080/compile -H 'content-type: application/json' -d
'{"sources":{"dut.v":"module dut(input clk, output reg q); always @(posedge clk) q <= 1; endmodule"}}'`
returns `"ok": true` with `parse_ok/elab_ok` fields. Export the pool for every later stage:

```bash
export SANDBOX_URLS=http://localhost:8080,http://localhost:8081,http://localhost:8082,http://localhost:8083
```

## 2. Telemetry first

```bash
make telemetry-up   # collector:4318, Prometheus:9090, pushgateway:9091, Grafana:3000
```

Open Grafana (admin/admin), dashboard "rtlcodingagent". Prometheus targets should show vLLM (once
serving), sandbox replicas (9100/9110-9113), harness exporter, pushgateway. Alerts live in
`rtlcodingagent/telemetry/alerts.yml`: sim p95, timeout rate, dual-sim disagreement, rollout throughput.

Check: `curl -s localhost:9090/api/v1/targets | jq '.data.activeTargets[].health'`.

## 3. Data funnel

Smoke (single node, small slice):

```bash
make data   # ingest -> normalize -> dedup -> annotate -> align -> verify -> split -> SFT views
```

Teacher endpoints and keys live in repo-root `.env` (copy from `.env.example`; `make` targets
load it automatically). `TEACHER_BASE_URL` is the OpenAI-compatible base URL, including `/v1`,
for example `http://<teacher-host>:8000/v1`. For direct `python -m` calls without `make`,
export the same variables in the shell. `make data-ray` submits a remote job; set
`TEACHER_BASE_URL` on the Ray cluster or pass it through the job runtime environment.
Teachers that enable thinking mode by default (DeepSeek) need
`TEACHER_EXTRA_BODY='{"thinking":{"type":"disabled"}}'`; otherwise the reasoning tokens can
consume the output budget and leave `content` empty. The CoT view re-enables thinking per request
for its own teacher (`COT_TEACHER_MODEL`).

Production (Ray cluster):

```bash
make cluster-up                                  # or deploy/ray/node.sh on each VM
export RAY_ADDRESS=http://<head>:8265
export TEACHER_BASE_URL=http://<teacher-host>:8000/v1
make data-ray                                    # ray job submit -m rtlcodingagent.data.ray_data_funnel
ray job list --address "$RAY_ADDRESS"            # watch status
```

Tunables: `RAY_CONCURRENCY_NORMALIZE/DEDUP/ANNOTATE/VERIFY`, `RAY_DATA_IN`. The funnel writes
the same `artifacts/verified.jsonl` contract in both paths, then `split` writes the shared
`artifacts/splits/manifest.json` and `artifacts/sft/{train,val,test}.jsonl`; `make data`
additionally builds the distilled SFT views (plain / rejection-sampled trajectory), assembles
the SFT training set, and builds `artifacts/rl/*.parquet` from the same split. Split and reuse
rules: `docs/data-splits.md`.

Check: `make dashboard` → Data funnel tab shows kept/dropped per stage; disagreement count is
0 or explained. Units doctrine: `docs/scale-and-units.md`.

## 4. Serve the student endpoint

```bash
# smoke: single GPU
bash rtlcodingagent/serve/launch_vllm.sh
# production Flash line: TP2 + expert parallel on 8 GPUs
TENSOR_PARALLEL_SIZE=2 ENABLE_EXPERT_PARALLEL=1 bash rtlcodingagent/serve/launch_vllm.sh
# multi-node: Ray on every node, then ray backend
DISTRIBUTED_EXECUTOR_BACKEND=ray TENSOR_PARALLEL_SIZE=16 bash rtlcodingagent/serve/launch_vllm.sh
```

Check:

```bash
curl -s localhost:8000/v1/chat/completions -H 'content-type: application/json' -d '{
  "model":"XiaomiMiMo/MiMo-V2.6-Flash",
  "messages":[{"role":"user","content":"Write a Verilog 2-to-1 mux."}]}'
```

The same endpoint serves rollout, eval and external consumers (`consumers/`: Pi, Codex,
Claude Code, MiMo Code and DeepSeek Harness demos).

## 5. SFT

```bash
make train-sft     # verl fsdp_sft_trainer on the SFT training set
# multi-node:
make ray-sft
```

The SFT training set combines the plain view and the rejection-sampled trajectory view (G samples
per task, dual-sim verified, pass count sets difficulty); rejection sampling has no separate
training stage. Output: `artifacts/ckpt/sft`. Pro-line SFT alternative:
`NNODES=8 NODE_RANK=0 MASTER_ADDR=<head> bash rtlcodingagent/train/swift_sft.sh` (ms-swift + ZeRO-3).

Check: loss curve in the logger; `artifacts/ckpt/*/config.json` exists; run a 50-prompt eval
slice before promoting (step 8).

## 6. On-policy distillation (OPD)

```bash
TENSOR_PARALLEL_SIZE=8 ENABLE_EXPERT_PARALLEL=1 bash rtlcodingagent/serve/launch_teacher.sh   # port 8001
export OPD_TEACHER_BASE_URL=http://localhost:8001/v1
make opd-audit     # KL gap on 64 RL-pool prompts -> artifacts/opd/audit.parquet
make train-opd     # only if the audit shows a meaningful gap
```

The audit prints `mean_reverse_kl`; near-zero means the teacher adds little and OPD compute
is better spent on RL. During training, every scored rollout emits an `opd` span (teacher,
mean KL, stage, reward) into the trace store.

Check: Grafana KL panel trends down; stage distribution shifts from `syntax` / `disagree`
toward `sim_pass/ppa`.

## 7. RL: GRPO / DAPO / Pro line

```bash
make train-grpo      # sync, Flash line, 2 nodes
make train-dapo      # async, clip-high, filter_groups, overlong buffer
make train-grpo-pro  # Megatron TP4xPP2xEP8, 8 nodes
# or submit to the cluster: make ray-grpo / ray-dapo / ray-opd
```

Reward: progressive syntax -> function -> PPA ladder (`docs/reward-design.md`). Knobs:
`REWARD_USE_PPA`, `REWARD_W_SYN/_FUN/_PPA`. Verification cost is bounded by layer gating and
(code hash, constraints) caching; size the sandbox pool so dual-sim finishes inside the
rollout window (`docs/distributed.md` sizing math).

Check: reward mean rises while `disagree` rate stays < 1%; group advantage variance is
non-zero (the ladder's purpose); async policy lag <= `max_policy_lag`.

## 8. Evaluation and the release gate

```bash
make eval   # VerilogEval / RTLLM / CVDP open split, pass@k reporter
```

The reporter exits non-zero on regression vs `artifacts/eval/baseline.json`. Promotion rule:
any base/teacher/objective swap must rerun `make eval` and beat the recorded baseline.

Check: `artifacts/eval/report.md` failure attribution per stage; update the baseline only
after a deliberate promotion.

## 9. Operate: bad-case loop

```bash
make dashboard   # funnel / eval leaderboard / bad cases
```

Bad cases = traces with `gate NOT IN ('sim_pass','ppa')`, clustered by stage and source. Each
cluster becomes an issue (repro, trace id, stage, hypothesis); accepted issues add a data rule
and a regression test, then the funnel and eval gate rerun. This is the closed loop from
production behavior back to data and training config (`docs/ops-runbook.md`).

## 10. Production checklist

- [ ] Liberty files present; `/ppa` smoke-tested on one known-good design.
- [ ] `artifacts/` on shared storage; checkpoint dirs writable by all ranks.
- [ ] Teacher API keys / endpoint secrets injected via env, never committed.
- [ ] Alerts routed (Alertmanager); SLOs reviewed (`docs/ops-runbook.md`).
- [ ] Rollback: previous checkpoint + previous baseline.json kept; release gate blocks regressions.
- [ ] Ray head GCS fault tolerance enabled (KubeRay) or head restart runbook documented.

## Troubleshooting

| Symptom | First check | Fix |
|---|---|---|
| `/compile` always fails | sources include the python TB? | server filters HDL by extension; ensure your adapter does the same |
| sim p95 alert | pool size vs corpus tail | scale replicas; per-task timeout already bounds stragglers |
| disagreement alert | TB semantic drift or hacking | quarantine TB, re-verify dual-sim, inspect traces |
| reward stuck at 0.0 or 0.1 | one or both syntax tools fail | fix syntax; both tools must pass to open L1 |
| all-zero advantages | whole group fails at one stage | ladder gives partial credit; if still zero, task too hard — DAPO filter_groups |
| vLLM OOM at startup | `MAX_MODEL_LEN` x concurrency | lower len/utilization, raise TP |
| NCCL hang | fabric / straggler | `NCCL_ASYNC_ERROR_HANDLING=1`, resume from checkpoint |
| Ray object store spill | batch pressure | raise object_store_memory, lower concurrency |
| OPD KL ~ 0 | teacher already matches student | skip OPD, spend compute on RL |
| `/ppa` area = 0 | liberty missing or synth failed | read `/ppa` log; place liberty under `rtlcodingagent/sandbox/pdk/` |