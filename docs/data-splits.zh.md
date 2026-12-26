> English: [data-splits.md](data-splits.md)

# 数据划分

本文定义划分粒度、任务描述字段、内部 benchmark 层，以及 SFT、OPD、RL 与评测之间
哪些数据可以复用、哪些不能。

## 整体架构

```mermaid
flowchart TB
    subgraph TRAINABLE["可训练池"]
        raw["原始来源<br/>kind 不是 eval_only"] --> verified["artifacts/verified.jsonl"]
        verified --> split["task_split.py<br/>按 split_group 的 SHA-256，seed 42"]
        split --> manifest["artifacts/splits/manifest.json"]
        split --> train["train 95%"]
        split --> val["val 2.5%"]
        split --> test["test 2.5%"]
        train --> sft["SFT 训练集"]
        train --> rl["RL / OPD prompt"]
        val --> select["checkpoint 选择"]
        test --> iid["IID 回归报告"]
    end
    subgraph EVALONLY["Eval-only 套件，划分前即剔除"]
        internal["内部 benchmark<br/>人工策划、冻结、版本化"]
        external["外部 benchmark<br/>VerilogEval / RTLLM / CVDP"]
    end
    internal --> bmanifest["artifacts/benchmarks/internal/manifest.json"]
    internal --> gate["eval runner + 晋升门"]
    bmanifest --> gate
    external --> gate
    gate --> report["评测报告<br/>切片 + 外部套件"]
    internal -.->|"任务 ID 与 split_group 不重叠"| split
```

`test` 是同一已验证池中的 IID 回归切片，不能替代内部 benchmark：它的规模和切片分布
由随机划分决定，而内部 benchmark 是人工策划、分层且版本固定的。

## 划分单元与清单

`artifacts/verified.jsonl` 是规范化的已验证数据池。`rtlcodingagent/data/task_split.py` 用
确定性 SHA-256 桶为每个任务分配唯一划分，键为 `split_group`（缺失时回退 `id`），seed 42：

| 划分 | 比例 | 用途 |
|---|---|---|
| train | 95% | SFT 更新、RL rollout、OPD prompt |
| val | 2.5% | checkpoint 选择与早停 |
| test | 2.5% | 最终 IID 回归与内部对照；不参与调参 |

`rtlcodingagent/data/split.py` 写出 `artifacts/splits/manifest.json`，记录 seed、比例、计数以及
每个任务的 `{split, source, module_scope, difficulty}`。下游 builder 都读取同一份分配。
`split_group` 保证同一来源、仓库或设计族的任务落在同一划分。

`artifacts/splits/manifest.json` 结构：

| 字段 | 含义 |
|---|---|
| `policy` | `task-split-v1` |
| `seed` | 确定性划分种子，当前为 42 |
| `ratios` | `train` / `val` / `test` 比例 |
| `counts` | 各划分的组数 |
| `task_ids` | 任务 ID 到 `split_group` 的映射，用于不重叠检查 |
| `assignments` | `split_group` 到 `{split, source, module_scope, difficulty}` 的映射 |

划分清单只包含可训练任务。内部 benchmark 任务在划分前即被剔除，并登记在独立清单中。

## 评测分层

| 层次 | 来源 | 用途 | 训练使用 |
|---|---|---|---|
| val | 已验证划分的 2.5% | checkpoint 选择与早停 | 永不训练 |
| test | 已验证划分的 2.5% | 最终 IID 回归与对照 | 永不训练、永不调参 |
| 内部 benchmark | 冻结的 `eval_only` 注册表 | 能力验收门与切片汇报 | 划分前剔除 |
| 外部 benchmark | VerilogEval / RTLLM / CVDP | 跨模型横向比较 | 永不训练；评测时新克隆 |

## 模块范围与经验难度

两个字段独立：

| 字段 | 取值 | 来源 | 稳定性 |
|---|---|---|---|
| `module_scope` | `single-module`、`multi-module` | normalize 阶段统计 RTL 模块声明数量 | 由 RTL 确定性得出 |
| `difficulty` | `easy`、`medium`、`hard`、`unrated` | 模型 pass 率或 reward 分布 | 评测证据变化时重算 |

`rtlcodingagent/data/task_difficulty.py` 使用以下规则：

1. 有 `pass_rate` 时：`0` -> `hard`；`>= 0.5` -> `easy`；其余 -> `medium`。
2. 否则有 `mean_reward` 时：`0` -> `hard`；`>= 0.75` -> `easy`；其余 -> `medium`。
3. 没有 rollout 或评测证据时记为 `unrated`。

难度绝不按 cell 规模、模块数量或 timing 等结构标签赋值。看板样本浏览器保存 `pass_rate` 与
`mean_reward`，并用同一 helper 推导展示的难度标签。

## 内部 benchmark 层

内部 benchmark 是独立于随机划分的、人工策划并冻结的 `eval_only` 套件：

- **存放位置**：`data/benchmarks/internal/tasks.jsonl` 保存人工策划的任务行，golden RTL
  与 cocotb testbench 分别放在 `data/benchmarks/internal/rtl/` 与
  `data/benchmarks/internal/tb/`；`artifacts/benchmarks/internal/manifest.json` 由这些
  任务生成。
- **隔离规则**：benchmark 任务 ID 与 `split_group` 绝不出现在 `artifacts/verified.jsonl`
  或 `artifacts/splits/manifest.json`，也绝不进入 SFT、OPD 或 RL。
- **组成原则**：任务覆盖 `capability_slice`、`module_scope`、`difficulty`、来源与检查项
  （syntax、function、PPA）；每条任务在适用时携带 golden RTL、testbench 与 PPA 目标。
  v1 seed 包含 6 条手写 RTL 任务（5 条 single-module、1 条 multi-module）；其 golden RTL
  已在 cocotb 下通过 Icarus 与 Verilator 双仿真。
- **冻结身份**：`benchmark_id` 与 `version` 固定套件；manifest 记录产物与任务摘要。
  修改任务时发布新版本，不在原版本上就地修改。

### 生命周期

```mermaid
flowchart LR
    curate["策划任务<br/>golden RTL + TB + PPA"] --> verify["双仿真验证<br/>+ signoff 检查"]
    verify --> freeze["冻结 tasks.jsonl<br/>benchmark v1"]
    freeze --> manifest["manifest.json<br/>切片 + 摘要"]
    manifest --> disjoint["不重叠检查<br/>对照划分清单"]
    disjoint --> gate["验收评测<br/>按切片汇报"]
    gate --> rotate["退役 v1<br/>发布 v2"]
    freeze -.->|"永不进入"| train["已验证池<br/>train / val / test"]
```

### Manifest 设计

`rtlcodingagent/data/internal_benchmark.py` 负责生成并校验清单。`make internal-benchmark`
读取 `data/benchmarks/internal/tasks.jsonl`（按该目录解析可选的 `rtl_file` 与
`tb_file` 引用），写出 `artifacts/benchmarks/internal/manifest.json`；若任一 benchmark
任务 ID 或 `split_group` 与划分清单重叠则直接失败。`rtlcodingagent/eval/benchmark_adapters.py`
把这些已跟踪任务暴露为 `internal` 评测套件。

```json
{
  "policy": "internal-benchmark-v1",
  "benchmark_id": "internal-rtl",
  "version": "v1",
  "role": "acceptance_gate",
  "eval_only": true,
  "frozen": true,
  "counts": {
    "total": 6,
    "by_source": {"internal": 6},
    "by_module_scope": {"single-module": 5, "multi-module": 1},
    "by_difficulty": {"unrated": 6},
    "by_capability_slice": {"rtl-gen": 6}
  },
  "contamination": {
    "ngram": 8,
    "max_overlap": 0.2,
    "status": "required",
    "checked_against": "artifacts/splits/manifest.json"
  },
  "tasks": {
    "ib-1": {
      "task_id": "ib-1",
      "split_group": "internal-rtl:priority_encoder",
      "source": "internal",
      "eval_only": true,
      "capability_slice": "rtl-gen",
      "module_scope": "single-module",
      "difficulty": "unrated",
      "checks": ["syntax", "function"],
      "license": "internal",
      "golden_rtl_sha256": "sha256:...",
      "tb_sha256": "sha256:...",
      "digest": "sha256:..."
    }
  }
}
```

| 字段 | 含义 |
|---|---|
| `policy` | `internal-benchmark-v1` |
| `benchmark_id`、`version` | 冻结套件身份，随每次评测上报 |
| `role` | `acceptance_gate` |
| `eval_only`、`frozen` | 不变量；benchmark 行永不作为训练输入 |
| `counts` | 用于覆盖度检查的切片计数 |
| `contamination` | 8-gram 污染门与对照的划分清单 |
| `tasks` | 任务 ID 到冻结任务记录的映射 |

单条任务字段：

| 字段 | 含义 |
|---|---|
| `task_id` | 稳定 benchmark 任务 ID |
| `split_group` | 与训练划分做不重叠检查的键 |
| `source`、`license` | 来源与许可证记录 |
| `eval_only` | 内部 benchmark 任务恒为 `true` |
| `capability_slice` | 汇报切片，如 `rtl-gen`、`rtl-repair`、`tb-gen` |
| `module_scope`、`difficulty` | 与规范样本 schema 语义一致 |
| `checks` | 验收检查项：syntax、function 以及适用时的 PPA |
| `golden_rtl_sha256`、`tb_sha256`、`digest` | 冻结的产物与任务摘要 |

## 各数据集职责

| 数据集 | 来源 | train | val | test | 职责 |
|---|---|---|---|---|---|
| SFT | 已验证池 + 教师视图 | plain train + 拒绝采样轨迹训练集 | plain val | plain test | 监督模仿 |
| OPD | RL prompt 池 | `artifacts/rl/train.parquet` | `artifacts/rl/val.parquet` | 只读报告 | 在线蒸馏 |
| RL | 带 TB + PPA 的已验证池 | `artifacts/rl/train.parquet` | `artifacts/rl/val.parquet` | `artifacts/rl/test.parquet` | 可验证奖励优化 |
| 内部 benchmark | 策划的 `eval_only` 注册表 | 无 | 无 | 无 | 验收门与切片汇报 |
| 外部 benchmark | VerilogEval、RTLLM、CVDP | 无 | 无 | 无 | 外部横向比较，新克隆 |

SFT 视图：

- `artifacts/sft/train.jsonl`、`val.jsonl`、`test.jsonl`：plain spec -> RTL messages。
- `artifacts/sft/trajectories/train.jsonl`：拒绝采样教师轨迹，只用 train 构建。每个任务采样
  G 次（`SFT_SAMPLE_G`，默认 2），仅当最终 RTL 在 Icarus 与 Verilator 下都通过该任务 TB
  才保留。同一 `messages` 格式同时容纳直接作答（CoT）与工具调用轮次（TIR）；逐任务通过
  次数、采样次数与推导难度写入 `artifacts/sft/trajectory_stats.json`。
- `artifacts/sft/train_set.jsonl`：由 plain train 与轨迹视图拼成的 SFT 训练集，作为唯一 SFT
  训练输入。

RL 任务行在 `extra_info.instance_json.split` 中携带同一划分，并包含 `module_scope` 与
`difficulty`。`rtlcodingagent/data/build_rl_task_pool.py` 从共享划分中抽样至多
`RL_POOL_SIZE` 个任务，因此 SFT 与 RL 在相同的规范 val/test 任务 ID 上汇报。

## 复用矩阵

| 数据类型 | SFT | OPD | RL | Benchmark | 规则 |
|---|---|---|---|---|---|
| 已验证 train 任务 | 复用 | 通过 RL prompt 复用 | 复用 | 不可 | manifest 划分必须是 `train` |
| 已验证 val 任务 | 复用 | 通过 RL prompt 复用 | 复用 | 不可 | 只读选择与监控 |
| 已验证 test 任务 | 复用 | 仅报告 | 复用 | 不可 | 不参与超参与 checkpoint 选择 |
| SFT train 视图 | - | 不可 | 不可 | 不可 | 只用 SFT train 生成 |
| RL train prompt | 允许 prompt 重叠 | 必须复用 | 池来源 | 不可 | OPD 设计上消耗同一 prompt；SFT 重叠必须留在 train |
| RL val/test | 不可 | 仅 val | 复用 | 不可 | 共享规范 ID，不泄漏进训练 |
| 内部 benchmark 任务 | 不可 | 不可 | 不可 | 来源池 | `eval_only`；ID 不重叠；绝不进入已验证池或划分 |
| 外部 benchmark 套件 | 不可 | 不可 | 不可 | 来源池 | `eval_only`，绝不进入已验证池或任何划分 |

允许的复用：

- OPD 复用 RL train prompt 与 RL val prompt。OPD 没有独立标注语料，由教师 token logprobs
  与沙盒结果 reward 提供监督。
- SFT 与 RL 可以共享 train 任务 ID 与 spec。二者目标不同：SFT 模仿已验证文本，RL/OPD 在
  沙盒 reward 上优化 rollout；重叠在 manifest 中显式记录并在 release notes 中说明。
- SFT、RL、OPD 可以在相同规范 val/test ID 上评测，这些行不进入任何训练更新。
- 任意阶段的 checkpoint 都可以在全部内部与外部 benchmark 套件上评测，报告携带 benchmark
  版本与摘要。
- `test` 作为 IID 回归切片与内部 benchmark 切片并列汇报，其结果不合并进训练池，也不替代
  内部 benchmark。

不允许的复用：

- 内部与外部 benchmark 任务绝不进入 `artifacts/verified.jsonl`、SFT 视图、RL 池或 OPD prompt。
- 内部 benchmark 的身份、切片标签或摘要绝不用于筛选训练数据、调超参或重跑 checkpoint 选择。
- 划入 `val` 或 `test` 的任务绝不进入任何训练视图，包括轨迹采样及其拒绝过滤。
- `test` 任务绝不用于早停、超参搜索或数据筛选。
- 同一任务在 SFT 与 RL 构建间不得改变划分；更换 seed 必须重建 manifest 并重报所有评测切片。

## 训练前检查

1. `artifacts/splits/manifest.json` 存在，计数与已验证池一致。
2. 任一 `split_group` 或任务 ID 不会出现在多个划分。
3. SFT 轨迹 builder 只读取 train；`make data` 记录各视图 kept/dropped。
4. RL `train`、`val`、`test` Parquet 在 `extra_info.instance_json` 中携带 manifest 划分。
5. `artifacts/verified.jsonl` 中不存在任何 `eval_only` 行；划分构建器遇到此类行直接拒绝，
   不会为其分配划分。
6. 启用内部 benchmark 时，`artifacts/benchmarks/internal/manifest.json` 存在并包含
   `eval_only: true`、冻结任务摘要与切片计数；`validate_disjoint` 证明 benchmark 任务 ID
   与 `split_group` 均不与划分清单重叠。v1 seed 可用 `make internal-benchmark` 重新生成。
7. benchmark 来源保持 `eval_only`；外部套件在评测时新克隆，污染门保持干净
   （`docs/safety-playbook.zh.md`）。
