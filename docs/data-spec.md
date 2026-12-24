# Data specification

> 中文版: [data-spec.zh.md](data-spec.zh.md)

One sample carries everything both training paradigms need:

| Field | Type | Meaning |
|---|---|---|
| `id` | str | stable content-independent id |
| `source` | str | origin dataset / repo |
| `spec` | str | design specification, reverse-generated from reference RTL by the teacher |
| `rtl` | str | reference (golden) RTL |
| `tb` | str | black-box testbench, forward-generated from reference RTL by the teacher |
| `tb_kind` | enum | `cocotb` (executable open-source) or `uvm` (generation track only) |
| `cot_teacher` | str | teacher chain-of-thought from spec (RFT line) |
| `rtl_teacher` | str | teacher RTL matching the CoT (RFT line) |
| `is_filtered` | bool | RFT rejection-sampling verdict: kept only if sim-verified |
| `port_meta` | object | parsed ports: name, direction, width; strict spec/RTL/TB alignment |
| `ppa` | object | `{clock_ns, liberty, activity, area_um2, power_mw}` targets for the PPA reward layer |

## Formats

- Pipeline intermediates: JSONL, one sample per line, UTF-8.
- SFT: `messages` format derived from the schema; split 95 / 2.5 / 2.5, seed 42, stratified by source.
- RL: verl Parquet rows in the
  [MiMo-V2.6-RL-oss](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss) contract —
  `data_source`, `ability`, `agent_name`, `prompt`, `reward_model` (`ground_truth`, `style`),
  `extra_info` (`dataset_type`, `index`, `instance_id`, `instance_json`) — plus an ms-swift
  JSONL view converted from the same filtered pool. Both views are generated, never edited.
- Multi-harness rows: `agent_name` assigns each row a harness from
  `rtlcodingagent/harness/harness_registry.py` (our loop,
  [mimoagent](https://github.com/XiaomiMiMo/mimoagent), pi, mini-swe-agent), so one pool
  trains across harnesses instead of a single loop. `extra_info.instance_json` packs the
  per-instance environment (`cwd`, `docker_image`, `problem_statement`, port metadata, PPA
  targets) the way the released dataset packs its Docker instances; `reward_model.style`
  stays `rule` because the verifier is the sandbox, not a judge model. MiMo-V2.6-RL-oss has
  no RTL subset: we borrow the row/environment contract and verifier discipline, not its data.

## SFT views (distillation)

The base model has no native thinking mode, so three views are distilled and mixed:

- **plain IFT**: spec -> RTL (`rtlcodingagent/data/split.py`).
- **CoT-IFT**: spec -> thinking trace + RTL, from a frontier reasoning teacher
  (`COT_TEACHER_MODEL`, default DeepSeek-R1-0528; Qwen3-32B with `enable_thinking` in the
  smoke profile); kept only if the emitted RTL passes dual-sim verification
  (`rtlcodingagent/data/build_sft_views.py`).
- **TIR-IFT**: spec -> tool-call/return trajectory -> RTL, from the coder teacher running the
  harness agent loop; kept only if the episode ends at the `sim_pass` or `ppa` stage. Serialized as
  `messages` with `assistant.tool_calls` and `tool` roles.

`artifacts/sft/mixture/train.jsonl` concatenates the three views; `rtlcodingagent/train/configs/sft.yaml`
trains on the mixture. Every view records kept/dropped counters in the funnel.

## Golden code usage

Golden code in this repository means the sample's reference `rtl` plus the
black-box `tb` generated from it. It anchors data construction and verification;
it is not copied into training targets or compared for string similarity.

- The spec is reverse-generated from the reference RTL, and the TB is
  forward-generated from the reference RTL.
- Funnel gate 5 keeps a sample only when its TB passes on the reference RTL
  under Icarus and Verilator with agreeing verdicts.
- CoT-IFT and TIR-IFT samples are kept only when the emitted RTL passes the same
  dual-simulator TB at `sim_pass` or `ppa`; RFT rejection sampling uses the same
  verification.
- RL scores syntax, then per-test TB pass fraction under dual simulation, then
  PPA after `sim_pass`; there is no similarity reward to the golden RTL.
- The smoke golden patch is a recorded solution that exercises the reward ladder
  (reward 1.0, gate `ppa`); it is a wiring check, not a quality gate.
- Model cards and the open-flow signoff proxy state which checks ran; commercial
  DRC/LVS/ERC and golden STA are not claimed (`docs/eval-signoff.md`).

## Verification gates (funnel)

1. ingest: raw RTL / open pairs collected, storage and token counters recorded.
2. normalize: comment/whitespace normalization, port extraction.
3. dedup: exact SHA-256 then MinHash LSH (threshold 0.8).
4. align: parser-based port alignment between spec, RTL and TB; ok-rate reported per stage.
5. verify: dual-simulator self-equivalence (Icarus 4-state + Verilator 2-state). A sample is
   kept only if its TB passes on the reference RTL under both simulators with agreeing verdicts.
6. split: stratified rtlcodingagent/train/val/test.

Every stage writes kept/dropped/token counters to `artifacts/funnel.duckdb` via `rtlcodingagent/data/funnel_counters.py`;
the dashboard renders the funnel from that table only, so published numbers are recomputable.

## PPA constraints

`ppa.liberty` names a liberty file shipped under `rtlcodingagent/sandbox/pdk/` (nangate45 / sky130).
`ppa.activity` is a SAIF/VCD path produced by simulation; absent activity means static
activity defaults, and the reward records which mode was used.