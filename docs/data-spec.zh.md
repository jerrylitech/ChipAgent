> English: [data-spec.md](data-spec.md)

# 数据规范

一条样本携带两种训练范式所需的全部字段：

| 字段 | 类型 | 含义 |
|---|---|---|
| `id` | str | 与内容无关的稳定 id |
| `source` | str | 来源数据集 / 仓库 |
| `spec` | str | 设计规格，由教师从参考 RTL 反向生成 |
| `rtl` | str | 参考（黄金）RTL |
| `tb` | str | 黑盒测试平台，由教师从参考 RTL 正向生成 |
| `tb_kind` | enum | `cocotb`（开源可执行）或 `uvm`（仅生成轨） |
| `cot_teacher` | str | 教师从 spec 推出的思维链（RFT 线） |
| `rtl_teacher` | str | 与 CoT 匹配的教师 RTL（RFT 线） |
| `is_filtered` | bool | RFT 拒绝采样判定：仅保留仿真验证通过者 |
| `port_meta` | object | 解析出的端口：名字、方向、位宽；spec/RTL/TB 严格对齐 |
| `ppa` | object | PPA reward 层的目标 `{clock_ns, liberty, activity, area_um2, power_mw}` |

## 格式

- 流水线中间产物：JSONL，一行一条，UTF-8。
- SFT：由 schema 派生的 `messages` 格式；95 / 2.5 / 2.5 划分，seed 42，按 source 分层。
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

基座没有原生思考模式，因此蒸馏并混合三个视图：

- **plain IFT**：spec -> RTL（`rtlcodingagent/data/split.py`）。
- **CoT-IFT**：spec -> 思考链 + RTL，来自 frontier 推理教师（`COT_TEACHER_MODEL`，默认
  DeepSeek-R1-0528；smoke profile 用 Qwen3-32B 开 `enable_thinking`）；仅保留产出 RTL 通过
  双仿真验证者（`rtlcodingagent/data/build_sft_views.py`）。
- **TIR-IFT**：spec -> 工具调用/返回轨迹 -> RTL，来自 coder 教师跑 harness agent loop；
  仅保留 episode 终止于 `sim_pass` 或 `ppa` stage 者。序列化为带 `assistant.tool_calls` 与 `tool`
  角色的 `messages`。

`artifacts/sft/mixture/train.jsonl` 拼接三个视图；`rtlcodingagent/train/configs/sft.yaml` 在混合集上训练。
每个视图都向漏斗写入 kept/dropped 计数。

## 黄金代码用法

本仓库的黄金代码指样本的参考 `rtl` 与由它生成的黑盒 `tb`。它锚定数据构造与验证，
不复制进训练目标，也不做字符串相似度比较。

- `spec` 由参考 RTL 反向生成，`tb` 由参考 RTL 正向生成。
- 漏斗第 5 道门仅当 TB 在参考 RTL 上通过 Icarus 与 Verilator 且判定一致时保留样本。
- CoT-IFT 与 TIR-IFT 仅当产出 RTL 通过同一双仿真 TB 且到达 `sim_pass` 或 `ppa` 时保留；
  RFT 拒绝采样走同一验证。
- RL 依次打语法分、双仿真下逐测试 TB 通过率、`sim_pass` 后的 PPA 分；没有针对黄金 RTL
  的相似度奖励。
- smoke 黄金补丁是记录在案的解，用来跑通 reward 阶梯（reward 1.0，stage `ppa`）；
  它是接线检查，不是质量门。
- 模型卡与开源流程 signoff 代理写明实际跑了哪些检查；不声称商业 DRC/LVS/ERC 与
  golden STA（`docs/eval-signoff.zh.md`）。

## 验证门（漏斗）

1. ingest：收集原始 RTL / 开源配对，记录存储与 token 计数。
2. normalize：注释/空白规范化、端口抽取。
3. dedup：精确 SHA-256 后 MinHash LSH（阈值 0.8）。
4. align：基于解析器的 spec/RTL/TB 端口对齐；逐级报告 ok 率。
5. verify：双仿真自等价（Icarus 4-state + Verilator 2-state）。仅当 TB 在参考 RTL 上于两个
   仿真器下均通过且判定一致时保留。
6. split：分层 rtlcodingagent/train/val/test。

每阶段经 `rtlcodingagent/data/funnel_counters.py` 向 `artifacts/funnel.duckdb` 写 kept/dropped/token 计数；看板只从
该表渲染漏斗，故公开数字可复算。

## PPA 约束

`ppa.liberty` 指定 `rtlcodingagent/sandbox/pdk/` 下的 liberty 文件（nangate45 / sky130）。`ppa.activity` 为
仿真产出的 SAIF/VCD 路径；缺 activity 时用静态默认值，reward 会记录所用模式。