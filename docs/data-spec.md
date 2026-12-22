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
- RL: verl Parquet (`data_source`, `prompt`, `ability`, `reward_model`, `extra_info`) plus an
  ms-swift JSONL view converted from the same filtered pool. Both views are generated, never edited.

## SFT views (distillation)

The base model has no native thinking mode, so three views are distilled and mixed:

- **plain IFT**: spec -> RTL (`chipagent/data/split.py`).
- **CoT-IFT**: spec -> thinking trace + RTL, from a frontier reasoning teacher
  (`COT_TEACHER_MODEL`, default DeepSeek-R1-0528; Qwen3-32B with `enable_thinking` in the
  smoke profile); kept only if the emitted RTL passes dual-sim verification
  (`chipagent/data/build_sft_views.py`).
- **TIR-IFT**: spec -> tool-call/return trajectory -> RTL, from the coder teacher running the
  harness agent loop; kept only if the episode ends at the `sim_pass` or `ppa` stage. Serialized as
  `messages` with `assistant.tool_calls` and `tool` roles.

`artifacts/sft/mixture/train.jsonl` concatenates the three views; `chipagent/train/configs/sft.yaml`
trains on the mixture. Every view records kept/dropped counters in the funnel.

## Verification gates (funnel)

1. ingest: raw RTL / open pairs collected, storage and token counters recorded.
2. normalize: comment/whitespace normalization, port extraction.
3. dedup: exact SHA-256 then MinHash LSH (threshold 0.8).
4. align: parser-based port alignment between spec, RTL and TB; ok-rate reported per stage.
5. verify: dual-simulator self-equivalence (Icarus 4-state + Verilator 2-state). A sample is
   kept only if its TB passes on the reference RTL under both simulators with agreeing verdicts.
6. split: stratified chipagent/train/val/test.

Every stage writes kept/dropped/token counters to `artifacts/funnel.duckdb` via `chipagent/data/funnel_counters.py`;
the dashboard renders the funnel from that table only, so published numbers are recomputable.

## PPA constraints

`ppa.liberty` names a liberty file shipped under `chipagent/sandbox/pdk/` (nangate45 / sky130).
`ppa.activity` is a SAIF/VCD path produced by simulation; absent activity means static
activity defaults, and the reward records which mode was used.