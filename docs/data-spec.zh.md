
# 数据规范

一条样本携带两种训练范式所需的全部字段：

| 字段 | 类型 | 含义 |
|---|---|---|
| `id` | str | 与内容无关的稳定 id |
| `source` | str | 来源数据集 / 仓库 |
| `spec` | str | 五要素指令规范，由教师从参考 RTL 反向生成 |
| `rtl` | str | 参考（黄金）RTL |
| `tb` | str | 黑盒测试平台，由教师从参考 RTL 正向生成 |
| `tb_kind` | enum | `cocotb`（开源可执行）或 `uvm`（仅生成轨） |
| `tb_quality` | object | TB 可靠性门结果：Verilator branch/toggle 覆盖率 + 变异分数 |
| `is_filtered` | bool | SFT 轨迹标记：仅保留双仿真验证通过者 |
| `module_scope` | enum | `single-module` 或 `multi-module`，由 RTL 模块声明数量推出 |
| `difficulty` | enum | `easy`、`medium`、`hard` 或 `unrated`；由模型 pass 率 / reward 分布反推，绝不来自结构 |
| `eval_pass_rate` | float | 可选 rollout pass 率，用于反推难度 |
| `eval_mean_reward` | float | 可选平均 reward，pass 率缺失时使用 |
| `port_meta` | object | 解析出的端口：名字、方向、位宽；spec/RTL/TB 严格对齐 |
| `ppa` | object | PPA reward 层的目标 `{clock_ns, liberty, activity, area_um2, power_mw}` |

`module_scope` 与 `difficulty` 是两个独立字段。`module_scope` 是结构字段，在 normalize 阶段计算；
`difficulty` 是经验字段，只在有模型 rollout 或评测结果后赋值。推导规则与划分清单见
`docs/data-splits.zh.md`。

## 格式

- 流水线中间产物：JSONL，一行一条，UTF-8。
- SFT：由 schema 派生的 `messages` 格式；任务级共享划分 95 / 2.5 / 2.5，seed 42，
  固化在 `artifacts/splits/manifest.json`（`docs/data-splits.zh.md`）。
- RL：verl Parquet 行，遵循 MiMo-V2.6-RL-oss 契约——`data_source`、`ability`、
  `agent_name`、`prompt`、`reward_model`（`ground_truth`、`style`）、`extra_info`
  （`dataset_type`、`index`、`instance_id`、`instance_json`）——加同一过滤池转换出的
  ms-swift JSONL 视图。两个视图都是生成的，从不手改。
- 多 harness 行：`agent_name` 为每行从 `rtlcodingagent/harness/harness_registry.py` 分配一个
  harness（我们的 loop、mimoagent、pi、mini-swe-agent），一个池子跨 harness 训练，
  而不是只走单一 loop。`extra_info.instance_json` 打包逐实例环境（`cwd`、`docker_image`、
  `problem_statement`、端口元数据、PPA 目标），与开源数据集打包 Docker 实例的方式一致；
  `reward_model.style` 保持 `rule`，因为验证器是沙盒，不是裁判模型。
  MiMo-V2.6-RL-oss 没有 RTL 子集：我们借的是行/环境契约与验证器纪律，不是它的数据。

## SFT 视图（蒸馏）

基座没有原生思考模式，因此 SFT 数据工程阶段构建两个视图并拼成一份训练集：

- **plain IFT**：spec -> RTL（`rtlcodingagent/data/split.py`）。
- **拒绝采样轨迹（CoT + TIR）**：每条样本是一条教师轨迹，开启 thinking 的推理教师
  （`COT_TEACHER_MODEL`）跑 harness agent loop，产出思考链 + 工具调用/返回轮次 + 最终 RTL。
  每条 train 任务采样 G 次（`SFT_SAMPLE_G`，默认 2），仅当最终 RTL 用该任务 TB 在 Icarus 与
  Verilator 上都通过才保留。这一过滤就是拒绝采样，不再有独立的拒绝采样视图。带工具轮次的
  轨迹是 TIR，直接作答的是 CoT。序列化为带 `assistant.tool_calls` 与 `tool` 角色的
  `messages`，`assistant` 的 content 承载思考文本。写入
  `artifacts/sft/trajectories/train.jsonl` 与 `artifacts/sft/trajectory_stats.json`
  （`rtlcodingagent/data/build_sft_views.py`）。
- **按通过次数定难度**：G 次全过为 `easy`，部分通过为 `medium`，0 次为 `hard`
  （`classify_sample_difficulty`）。

轨迹视图只用共享 SFT train 切分构建。`artifacts/sft/train_set.jsonl` 即 SFT 训练集：plain
train 加轨迹视图（`rtlcodingagent/data/build_sft_train_set.py`）；
`rtlcodingagent/train/configs/sft.yaml` 在其上训练一次 SFT。每个视图都向漏斗写入 kept/dropped
计数。

## 黄金代码用法

本仓库的黄金代码指样本的参考 `rtl` 与由它生成的黑盒 `tb`。它锚定数据构造与验证，
不复制进训练目标，也不做字符串相似度比较。

- `spec` 由参考 RTL 按五要素 instruction 规范（`功能定义` / `接口契约` / `关键行为` / `关键约束` /
  `设计意图`）反向生成，`tb` 由参考 RTL 正向生成。
- 漏斗第 5 道门仅当 TB 在参考 RTL 上通过 Icarus 与 Verilator 且判定一致、Verilator 对参考 RTL
  的 branch/toggle 覆盖率不低于 `TB_COVERAGE_MIN`、且 TB 对参考 RTL 的算子变异体击杀率不低于
  `TB_MUTATION_MIN` 时保留样本（`rtlcodingagent/data/tb_reliability.py`）。只过双仿真不够：
  一个什么都不检查的 TB 也会通过。
- 轨迹样本仅当产出 RTL 通过同一双仿真 TB 才保留；`SFT_SAMPLE_G` 次采样的通过次数决定难度。
- RL 依次打语法分、双仿真下逐测试 TB 通过率、`sim_pass` 后的 PPA 分；没有针对黄金 RTL
  的相似度奖励。
- smoke 黄金补丁是记录在案的解，用来跑通 reward 阶梯（reward 1.0，stage `ppa`）；
  它是接线检查，不是质量门。
- 模型卡与开源流程 signoff 代理写明实际跑了哪些检查；不声称商业 DRC/LVS/ERC 与
  golden STA（`docs/eval-signoff.zh.md`）。

## 验证门（漏斗）

1. ingest：收集原始 RTL / 开源配对，记录存储与 token 计数。
2. normalize：注释/空白规范化、端口抽取、推导 `module_scope`。
3. dedup：精确 SHA-256 后 MinHash LSH（阈值 0.8）。
4. align：基于解析器的 spec/RTL/TB 端口对齐；逐级报告 ok 率。
5. verify：双仿真自等价（Icarus 4-state + Verilator 2-state）。仅当 TB 在参考 RTL 上于两个
   仿真器下均通过且判定一致时保留。
6. split：确定性任务级 train/val/test，写入 `artifacts/splits/manifest.json`，
   由 SFT、OPD、RL 共同复用。

每阶段经 `rtlcodingagent/data/funnel_counters.py` 向 `artifacts/funnel.duckdb` 写 kept/dropped/token 计数；看板只从
该表渲染漏斗，故公开数字可复算。

## PPA 约束

`ppa.liberty` 指定 `rtlcodingagent/sandbox/pdk/` 下的 liberty 文件（nangate45 / sky130）。`ppa.activity` 为
仿真产出的 SAIF/VCD 路径；缺 activity 时用静态默认值，reward 会记录所用模式。