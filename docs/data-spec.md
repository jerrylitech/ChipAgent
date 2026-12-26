# Data specification

> 中文版: [data-spec.zh.md](data-spec.zh.md)

One sample carries everything both training paradigms need:

| Field | Type | Meaning |
|---|---|---|
| `id` | str | stable content-independent id |
| `source` | str | origin dataset / repo |
| `spec` | str | five-element instruction specification, reverse-generated from reference RTL by the teacher |
| `rtl` | str | reference (golden) RTL |
| `tb` | str | black-box testbench, forward-generated from reference RTL by the teacher |
| `tb_kind` | enum | `cocotb` (executable open-source) or `uvm` (generation track only) |
| `tb_quality` | object | testbench reliability gate result: Verilator branch/toggle coverage + mutation score |
| `is_filtered` | bool | SFT trajectory marker: kept only if dual-sim verified |
| `module_scope` | enum | `single-module` or `multi-module`, derived from RTL module declarations |
| `difficulty` | enum | `easy`, `medium`, `hard`, or `unrated`; derived from model pass rate / reward distribution, never from structure |
| `eval_pass_rate` | float | optional rollout pass rate used to derive difficulty |
| `eval_mean_reward` | float | optional mean reward used when pass rate is absent |
| `port_meta` | object | parsed ports: name, direction, width; strict spec/RTL/TB alignment |
| `ppa` | object | `{clock_ns, liberty, activity, area_um2, power_mw}` targets for the PPA reward layer |

`module_scope` and `difficulty` are independent fields. `module_scope` is structural and computed
during normalization; `difficulty` is empirical and only assigned after model rollouts or
evaluation. See `docs/data-splits.md` for the derivation rules and split manifest.

## Formats

- Pipeline intermediates: JSONL, one sample per line, UTF-8.
- SFT: `messages` format derived from the schema; task-level shared split 95 / 2.5 / 2.5,
  seed 42, frozen in `artifacts/splits/manifest.json` (`docs/data-splits.md`).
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

The base model has no native thinking mode, so the SFT data stage builds two views and
assembles them into one training set:

- **plain IFT**: spec -> RTL (`rtlcodingagent/data/split.py`).
- **rejection-sampled trajectory (CoT + TIR)**: one teacher trajectory per sample,
  thinking trace + tool-call/return turns + final RTL, from the reasoning teacher
  (`COT_TEACHER_MODEL`) running the harness agent loop with thinking enabled. Each train task
  is sampled G times (`SFT_SAMPLE_G`, default 2); a sample is kept only when its final RTL
  passes the task TB on both Icarus and Verilator. That filter is the rejection sampling;
  there is no separate rejection view. A trajectory with tool turns is TIR, one that answers
  directly is CoT. Serialized as `messages` with `assistant.tool_calls` and `tool` roles;
  `assistant` content carries the reasoning text. Writes
  `artifacts/sft/trajectories/train.jsonl` and `artifacts/sft/trajectory_stats.json`
  (`rtlcodingagent/data/build_sft_views.py`).
- **difficulty from the pass count**: G of G pass = `easy`, partial = `medium`, 0 = `hard`
  (`classify_sample_difficulty`).

The trajectory view is built from the shared SFT train split only.
`artifacts/sft/train_set.jsonl` is the SFT training set: plain train plus the trajectory view
(`rtlcodingagent/data/build_sft_train_set.py`); `rtlcodingagent/train/configs/sft.yaml` trains
on it as one SFT run. Every view records kept/dropped counters in the funnel.

## Golden code usage

Golden code in this repository means the sample's reference `rtl` plus the
black-box `tb` generated from it. It anchors data construction and verification;
it is not copied into training targets or compared for string similarity.

- The spec is reverse-generated from the reference RTL as a five-element Chinese
  instruction (`功能定义` / `接口契约` / `关键行为` / `关键约束` / `设计意图`), and the TB is
  forward-generated from the reference RTL.
- Funnel gate 5 keeps a sample only when its TB passes on the reference RTL
  under Icarus and Verilator with agreeing verdicts, Verilator branch/toggle coverage of the
  reference RTL meets `TB_COVERAGE_MIN`, and the TB kills enough operator mutants of the
  reference RTL to meet `TB_MUTATION_MIN` (`rtlcodingagent/data/tb_reliability.py`). Passing
  both simulators alone is not enough: a TB that asserts nothing would pass.
- Trajectory samples are kept only when the emitted RTL passes the same dual-simulator TB;
  pass counts over `SFT_SAMPLE_G` set empirical difficulty.
- RL scores syntax, then per-test TB pass fraction under dual simulation, then
  PPA after `sim_pass`; there is no similarity reward to the golden RTL.
- The smoke golden patch is a recorded solution that exercises the reward ladder
  (reward 1.0, gate `ppa`); it is a wiring check, not a quality gate.
- Model cards and the open-flow signoff proxy state which checks ran; commercial
  DRC/LVS/ERC and golden STA are not claimed (`docs/eval-signoff.md`).

## Verification gates (funnel)

1. ingest: raw RTL / open pairs collected, storage and token counters recorded.
2. normalize: comment/whitespace normalization, port extraction, `module_scope` derivation.
3. dedup: exact SHA-256 then MinHash LSH (threshold 0.8).
4. align: parser-based port alignment between spec, RTL and TB; ok-rate reported per stage.
5. verify: dual-simulator self-equivalence (Icarus 4-state + Verilator 2-state). A sample is
   kept only if its TB passes on the reference RTL under both simulators with agreeing verdicts.
6. split: deterministic task-level train/val/test written to `artifacts/splits/manifest.json`
   and reused by SFT, OPD and RL.

Every stage writes kept/dropped/token counters to `artifacts/funnel.duckdb` via `rtlcodingagent/data/funnel_counters.py`;
the dashboard renders the funnel from that table only, so published numbers are recomputable.

## PPA constraints

`ppa.liberty` names a liberty file shipped under `rtlcodingagent/sandbox/pdk/` (nangate45 / sky130).
`ppa.activity` is a SAIF/VCD path produced by simulation; absent activity means static
activity defaults, and the reward records which mode was used.