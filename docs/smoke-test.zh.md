# Smoke 测试


本地 smoke 用一个小 RTL 任务把 episode 通路跑通，验证接线与延迟量级。它不验证
质量门：pass@k 与奖励校准需要语料规模与算力（`docs/eval-signoff.zh.md`）。三条
命令：`make smoke`（golden patch 档）、`make smoke-open100`（离线数据阶段跑
100 条真实开源 RTL 样本）与 `SMOKE_WITH_MODEL=1 make smoke`
（一次 7B rollout）。

## 项目难点与麻烦点

- episode 通路横跨 agent loop、工具调用契约、沙盒（Icarus / Verilator /
  Yosys）与奖励阶梯。没有 Docker 和模型服务，新 clone 验不全。
- 质量（pass@k）需要语料规模与算力，一个任务说明不了。
- 奖励阶梯有固定契约：任务 top 模块、双仿真器一致、PPA 目标。这层的接线
  回归是静默的，除非有什么东西重放一个已知正确的 patch。
- 模型 rollout 慢且不确定，混进 CI 会让 CI 变得不稳定。

## 关键设计判断

- 默认 golden 档：记录的 golden patch 走真实的奖励阶梯（语法 -> 双仿真
  功能 -> PPA），工具结果来自记录文件
  （`data/smoke/counter8/recorded_tool_results.json`）。纯 CPU、无 Docker、
  无下载。记录文件是 fixture 数据，不是实测值。
- 开源数据档：`make smoke-open100` 使用 `data/smoke/open100_profile.yaml`。
  数据阶段加载 Cores-VeeR-EH1（Apache-2.0）与 pulp-platform/axi
  （Solderpad-0.51）的 100 个真实 SystemVerilog 模块，执行规范化、精确 /
  近似去重、共享确定性分组切分与 plain SFT 视图：`100 -> 100 -> 100 ->
  train 96 / val 2 / test 2`。`data/smoke/open100/manifest.json` 记录来源
  仓库 URL、commit、许可证、选集数量与被排除的评测基准（VerilogEval、RTLLM、
  CVDP、internal-rtl）。该离线档不执行教师标注、端口对齐、带 TB 可靠性门
  的双仿真校验、拒绝采样轨迹视图与实时奖励检查。
- 模型档可选：`SMOKE_WITH_MODEL=1 make smoke` 对 OpenAI 兼容 endpoint
  （`SMOKE_MODEL_BASE_URL`）跑一次 Qwen2.5-Coder-7B-Instruct 4bit 的
  rollout，走真实 agent loop；工具调用打到活沙盒（`make sandbox-up`）。
  预算 15 分钟（`data/smoke/smoke_profile.yaml`）。
- smoke 任务：8-bit 计数器（`data/smoke/counter8/`）。任务自带 top 模块
  （`extra_info.top`），奖励阶梯原样转发给沙盒；cocotb 2.0 测试台就是任务的
  ground truth，双仿真器都跑。
- EpisodeTrace JSON 是接线契约：`task_id`、`turns`、`final_rtl`、`reward`、
  `gate`。验收断言奖励阶梯到达 `ppa` 门与 golden 奖励值（记录 fixture 下为
  1.0）。
- 质量阈值绝不卡 smoke；pass@k 只在评测套件里。

## 人与AI分工

- 人：新 clone 上跑 `make smoke`；模型档里读生成的 RTL，判断是否值得进正式
  评测套件；奖励阶梯有意变更后刷新记录 fixture。
- AI：维护 smoke 任务、记录 fixture 与验收断言；让 profile 与公开模型规格
  保持一致。

## 期望结果与验收条件

- `make smoke` 离线退出码 0：reward 1.0、gate `ppa`、工具调用记录的
  `top == counter8`。测试套件（`tests/test_smoke_episode_runner.py`）在每次
  `make qa` 断言同一组验收项。
- `artifacts/smoke/` 含 `episode-trace.json` 与带墙钟耗时、工具调用日志的
  `smoke-report.json`。
- `make smoke-open100` 离线退出码 0，episode 验收项与 `make smoke` 相同；
  数据阶段报告 `raw=100 -> norm=100 -> dedup=100 -> train=96/val=2/test=2`，
  并在 `artifacts/smoke-open100/stage_runs/data/` 写出 `normalized.jsonl`、
  `deduped.jsonl`、`split-manifest.json` 与 `sft/{train,val,test}.jsonl`。
  `tests/test_open100_smoke.py` 断言数量、来源字段与切分 manifest。
- `artifacts/smoke/dashboard.html` 是本次运行渲染的临时 dashboard，固定标题
  "RTL Coding Agent Dashboard"，八阶段布局（数据 / 模型 / 训练 / 推理 /
  Harness / 评测 / 安全 / 运维）加 ANNOTATION、FEEDBACK、PEOPLE、DOCS、TEST 标签，
  做成横向可点击的标签卡，不带阶段序号（每次只显示一个面板），地球图标语言菜单
  可选择 English / 中文，地球图标右侧的人形图标账号按键弹出登录 / 切换账号 /
  退出登录操作，切换账号展开可切换用户列表。
  登录弹窗提供三个示例用户：陈杰（管理员）、林雨（标注员）、王浩（体验官）。
  登录会话、角色覆盖、人员权限、人员状态与语言选择保存在浏览器 `localStorage`；当前静态
  dashboard 未接入服务端数据库。当前标签写入 URL hash，刷新后恢复；吸顶标签栏
  会把当前标签滚动到可视区域，切换标签后阶段面板对齐在标签栏下方。角色默认权限：管理员逐项列出全部标签；
  研究员：data、model、training、inference、harness、eval、safety、test、docs；
  运维员：inference、harness、eval、safety、ops、feedback、test、docs；审核员：
  data、annotation、eval、docs；标注员：data、annotation、docs；体验官：
  feedback、docs。人员管理
  为每个用户按权限项直接渲染可编辑 checkbox；角色默认权限初始勾选，所有权限项
  都可独立切换。人员状态下拉框只有启用与停用两个选项。
  退出登录后隐藏全部标签并显示登录提示；已登录账号权限被全部移除后显示无权限
  提示；键盘切换标签（ArrowLeft / ArrowRight / Home / End）。DATA 标签
  展示本轮读取 `artifacts/` 的本地数据流程（阶段计数、切分计数、已验证样本）、
  五要素指令规范管理器（`data/instruction-spec.md`）、
  五张分布图（模块范围、spec 长度、设计代码长度、拒绝采样难度、每个训练任务的工具轮次）、
  基于验证语料的可筛选样本浏览器（按范围、切分、测试平台筛选，点击行打开详情弹窗）、
  配比表、训练数据视图，以及内联展示的切分 manifest、SFT 训练集行与 RL 训练池行。
  MODEL 标签展示 YAML 训练配置与本地 OPSD / 百炼运行状态，并内联展示本地 OPSD
  报告与训练配置文件。TRAINING 标签展示本地 OPSD smoke 报告
  （`artifacts/opd/local/opsd_report.json`）。INFERENCE 标签展示
  推理脚本默认值与 OPD rollout 配置，并内联展示启动脚本、吞吐基准与 smoke
  报告。HARNESS 标签展示 episode 轮次、注册的 harness、工具 schema，并内联展示
  episode trace JSON、smoke 报告与 harness 源码。EVAL 标签展示基线套件、冻结内部
  基准，并内联展示 smoke 报告与评测产物。SAFETY 标签展示探针值、污染策略，并内联
  展示 smoke 报告与内部基准 manifest。OPS 标签展示阶段耗时、trace span、已验证
  反馈、遥测服务与告警规则，并内联展示报告、遥测、反馈、Grafana、Prometheus、
  告警与 compose 文件。数据、模型、推理、harness、评测、安全与运维面板都直接把
  产物和配置内容渲染在对应位置，不再使用外部“打开”按键。
  ANNOTATION 标签展示本轮已完成标注与端口对齐的任务。DOCS 标签把 `README.md` 与
  `docs/*.md` 按系统总体设计与八个生命周期阶段分组渲染为双语子文档，提供侧边栏
  导航、由语言菜单切换的 English / 中文面板与每篇源文件链接；不使用 iframe，
  也不嵌入 `site/docs.html`。
  PEOPLE 标签（仅管理员）管理人员身份权限，包含用户表（角色选择、权限、状态）
  与角色权限矩阵，不包含切换账号或退出登录操作。操作按键可复制重跑命令、展开 /
  收起最终 RTL 与 trace JSON。TEST 标签把单元测试排成表格，表头为阶段、说明、
  测试与结果。测试列只有一个 `Test` 按键，复制命令并创建名为
  `yyyymmdd-hhmm-test` 的任务；结果列是 `View` 按键，跳转到对应生命周期阶段视图。
  初始 smoke 任务使用同样的时间戳格式。CLI 把它的 `file://` 链接打印到终端，
  现代终端可直接点击打开。每次运行重新生成，已 git 忽略。
- `site/index.html` 与 `site/dashboard.html` 是同一 dashboard 的已提交发布页；
  `site/docs.html` 保留原项目主页作为独立页面。dashboard、遥测、数据或训练产物
  变更后运行 `make site-dashboard` 刷新。
- FEEDBACK 标签内置反馈表单，提交到本地采集器
  `http://127.0.0.1:8787/feedback`（`docs/ops-runbook.zh.md`）；发送失败时
  存进 `localStorage`（`rtl-feedback-queue`）以便重试，并可把当前队列下载为
  JSONL；OPS 标签呈现已验证反馈与增强状态。表单不收集仓库凭据，只记录分类、
  严重级别、阶段、摘要、详情、期望行为与显式数据增强同意。
- 页面旁边同时写出 `artifacts/smoke/scale-telemetry.json`，保存本轮本地 dashboard
  遥测（`meta.kind = "actual_local_run"`）。每个标签都读取本地产物与仓库配置：
  验证语料与切分计数、数据分布图、验证语料样本浏览器、配比表、标注与端口对齐任务、
  YAML 训练配置、本地 OPSD 报告、推理脚本默认值与 OPD rollout 配置、smoke episode
  轮次与 harness 注册表、基线套件与冻结内部基准、安全探针与污染策略，以及 OPS 的
  轨迹、反馈、阶段耗时、遥测服务与告警规则。任何标签都不使用固定种子参考快照或
  模拟数据提示。
- 遥测表格使用标准化的键值 schema（`scale-telemetry.json`
  `meta.schema_version = 1`）：每张表都带 `columns` 与 `rows`，键在多次运行
  间保持稳定、值随测量变化，双语单元格使用 `<key>_en` / `<key>_zh`，渲染器
  强制每行单元格数量一致。表格内容对应本轮运行写出的本地数据流程、训练、评测与
  运维产物。
- `SMOKE_WITH_MODEL=1 make smoke` 在 profile 预算（15 分钟）内完成，前提是
  `SMOKE_MODEL_BASE_URL` 已设置、沙盒已启动。首次本地实测（Apple Silicon，
  MLX 4bit）耗时 9.9 秒：模型一次作答返回带代码围栏的 Verilog，没有工具调用，
  活沙盒编译 + 双仿真奖励 0.7，gate 为 `sim_pass`。
- `--live-sandbox` 让 golden patch 打真实工具（Icarus / Verilator 仿真、
  Yosys 综合 + STA），而不是记录文件。
- smoke 只报接线成功；EVAL 基线套件读取 `artifacts/smoke/stage_runs/eval/`
  下的本地评测产物。dashboard 不编造 pass@k 或奖励校准数字。

## 相关文档与代码

- `data/smoke/counter8/` - smoke 任务：`task.json`、`golden_counter8.v`、
  `test_counter8.py`（cocotb ground truth）、`recorded_tool_results.json`
- `data/smoke/open100/` - 100 条真实开源 RTL 样本（`raw.jsonl`）及来源、
  commit 与许可证元数据（`manifest.json`）
- `data/smoke/smoke_profile.yaml` - 默认 smoke profile
- `data/smoke/open100_profile.yaml` - 100 条开源数据 smoke profile
- `rtlcodingagent/harness/smoke_episode_runner.py` - episode runner
- `rtlcodingagent/harness/smoke_dashboard.py` - HTML dashboard 渲染器
- `rtlcodingagent/harness/dashboard_visual_components.py` - 双语 dashboard 共享组件
- `rtlcodingagent/harness/dashboard_actuals.py` - 本轮本地 dashboard 遥测快照
- `rtlcodingagent/harness/user_feedback_collector.py` - 本地反馈 HTTP 采集器、核验 CLI 与数据增强导出
- `tests/test_smoke_episode_runner.py` - golden 档验收测试
- `docs/reward-design.zh.md`（奖励阶梯契约）、`docs/eval-signoff.zh.md`
  （smoke 不测什么）、`docs/model-selection.zh.md`（smoke 模型档）、
  `docs/context-ontology.zh.md`（记忆、MCP、Skill 与 Tool 契约）

## 已知缺口

- 模型档的 endpoint 与 rollout 通路 CI 不执行。实测 rollout 可能没有工具调用
  轮次；奖励仍会实时执行编译 + 双仿真。模型档默认关闭 PPA
  （`REWARD_USE_PPA=0`）。
- 记录的工具结果是 fixture，不是实测值。live-sandbox 档测真实工具链，但需要
  Docker。
- 只有一个任务（counter8）。覆盖面在评测套件里。
- `make smoke-open100` 只跑数据流中不依赖外部服务的确定性半段；
  `annotate`、`align_ports`、`verify_dual_sim_equivalence`、拒绝采样轨迹视图
  与 RL 任务池需要 `TEACHER_BASE_URL` 与活沙盒。
