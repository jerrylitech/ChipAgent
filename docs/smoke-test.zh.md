# Smoke 测试

> English: [smoke-test.md](smoke-test.md)

本地 smoke 用一个小 RTL 任务把 episode 通路跑通，验证接线与延迟量级。它不验证
质量门：pass@k 与奖励校准需要语料规模与算力（`docs/eval-signoff.zh.md`）。两条
命令：`make smoke`（golden patch 档）与 `SMOKE_WITH_MODEL=1 make smoke`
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
- `artifacts/smoke/dashboard.html` 是本次运行渲染的临时 dashboard，固定标题
  "RTL Coding Agent Dashboard"，八阶段布局（数据 / 模型 / 训练 / 推理 /
  Harness / 评测 / 安全 / 运维）加 ANNOTATION、FEEDBACK、PEOPLE、SMOKE 标签，
  做成横向可点击的标签卡，不带阶段序号（每次只显示一个面板），地球图标语言菜单
  可选择 English / 中文，地球图标右侧的人形图标账号按键弹出登录 / 切换账号 /
  退出登录 / 重置示例角色与权限操作，切换账号展开可切换用户列表。
  登录弹窗提供三个示例用户：陈杰（管理员）、林雨（标注员）、王浩（体验官）。
  登录会话、角色覆盖、人员权限与语言选择保存在浏览器 `localStorage`；当前静态
  dashboard 未接入服务端数据库。当前标签写入 URL hash，刷新后恢复；吸顶标签栏
  会把当前标签滚动到可视区域，切换标签后阶段面板对齐在标签栏下方。角色默认权限：管理员逐项列出全部标签；
  研究员：data、model、training、inference、harness、eval、safety、smoke；
  运维员：inference、harness、eval、safety、ops、feedback、smoke；审核员：
  data、annotation、eval；标注员：data、annotation；体验官：feedback。人员管理
  为每个用户按权限项直接渲染可编辑 checkbox；角色默认权限初始勾选，所有权限项
  都可独立切换。
  退出登录后隐藏全部标签并显示登录提示；已登录账号权限被全部移除后显示无权限
  提示并提供重置按键；键盘切换标签（ArrowLeft / ArrowRight / Home / End）。DATA 标签
  只保留数据集画像与可筛选样本浏览器（支持审核人筛选、审核人与审核状态字段，
  点击行打开详情弹窗）；ANNOTATION 标签独立承载标注平台（按标注人员或角色
  筛选，查看标注成员与任务完成标注）；OPS 标签承载反馈看板与运维指标；PEOPLE
  标签（仅管理员）管理人员身份权限，包含用户表（角色选择、权限、状态）
  与角色权限矩阵，不包含切换账号或退出登录操作。操作按键可复制重跑命令、打开产物、展开 / 收起最终 RTL 与
  trace JSON。SMOKE 标签聚合各阶段单次 smoke 结果，并为每个阶段提供单独运行
  按键。CLI 把它的 `file://` 链接打印到终端，现代终端可直接点击打开。每次运行
  重新生成，已 git 忽略。
- `site/dashboard.html` 是同一 dashboard 的已提交 demo 快照，由项目主页的
  Dashboard 标签打开；dashboard 或遥测变更后运行 `make site-dashboard` 刷新。
- FEEDBACK 标签内置反馈表单，提交到本地采集器
  `http://127.0.0.1:8787/feedback`（`docs/ops-runbook.zh.md`）；发送失败时
  存进 `localStorage`（`rtl-feedback-queue`）以便重试，并可把当前队列下载为
  JSONL；OPS 标签呈现反馈看板。表单不收集仓库凭据，只记录分类、严重级别、阶段、
  摘要、详情、期望行为与显式数据增强同意。
- 页面旁边同时写出 `artifacts/smoke/scale-telemetry.json`，即基于
  `data/dataset-budget.yaml` 与 docs 规划值的确定性参考规模快照（种子
  `20261224`、采样 60,000 条 episode、24 小时窗口）。各标签呈现各自的参考指标，
  SMOKE 标签单独呈现本地运行证据：数据子集 / 多分布画像 / 带审核人筛选的样本
  浏览器 / 漏斗 / 配比（Token 长度、任务类型、难度、子集类型；样本可点开详情
  弹窗；漏斗阶段用绿色保留条与红色丢弃条展示，条后紧跟具体数值，保留数量
  逐层减少），标注平台，模型管理表（每个检查点一行：状态、基座 / 许可、用途、训练、
  评测证据、局限、安全门、产物、负责人 / 状态），
  训练 TensorBoard 标量卡（SFT loss、学习率、梯度范数、tokens/s、MFU、GPU
  利用率 / 显存；GRPO reward、策略 loss、KL、clip ratio、熵、回复长度、
  通过率、rollout tokens/s、沙盒 p95）及 sparkline 与检查点，推理 p50 / p95 /
  p99 / max 延迟表（TTFT、沙盒仿真墙钟、排队等待、episode 时长）、直方图与
  24 小时序列，Harness 编排 / 工具（工具指标与工具调用契约）/ 记忆（静态记忆的
  规范与 checklist 加动态记忆各存储）/ MCP / Skill / 坏例聚类，评测 pass@k 与 pass@1 趋势、自动失败分析（预检作弊标记、模型 /
  harness / grader 故障占比、失败模式、证据回执、修补路径）与失败检测器质量、
  覆盖 / 签核与 PPA，安全门禁与红队套件，运维 SLI / SLO、带负责人的告警、
  飞轮运维、服务健康、资源、24 小时图表、保留策略与回滚。
- 遥测表格使用标准化的键值 schema（`scale-telemetry.json`
  `meta.schema_version = "1"`）：每张表都带 `columns` 与 `rows`，键在多次运行
  间保持稳定、值随测量变化，双语单元格使用 `<key>_en` / `<key>_zh`，渲染器
  强制每行单元格数量一致。表格内容按阶段对齐 `docs/engineering-challenges.zh.md`：
  文档定义的七段漏斗与数据四元组、固定模型清单与工具调用契约、双仿真绊线与
  预注册消融矩阵、沙盒 HTTP 契约与语义模式、六段轨迹与记忆 / MCP / Skill
  注册表 / Tool 契约各层、评测时新鲜克隆基准与显式标注的签收代理、来源清单
  与已接受攻击回归 Episode、告警归属、
  带核验状态的用户反馈计数与完整闭环轨迹。
- `SMOKE_WITH_MODEL=1 make smoke` 在 profile 预算（15 分钟）内完成，前提是
  `SMOKE_MODEL_BASE_URL` 已设置、沙盒已启动。首次本地实测（Apple Silicon，
  MLX 4bit）耗时 9.9 秒：模型一次作答返回带代码围栏的 Verilog，没有工具调用，
  活沙盒编译 + 双仿真奖励 0.7，gate 为 `sim_pass`。
- `--live-sandbox` 让 golden patch 打真实工具（Icarus / Verilator 仿真、
  Yosys 综合 + STA），而不是记录文件。
- smoke 只报接线成功，从不报 pass@k 或奖励校准；这些只出现在确定性参考规模
  快照里，属于规划证据，不是生产运行结果。

## 相关文档与代码

- `data/smoke/counter8/` - smoke 任务：`task.json`、`golden_counter8.v`、
  `test_counter8.py`（cocotb ground truth）、`recorded_tool_results.json`
- `data/smoke/smoke_profile.yaml` - smoke profile
- `rtlcodingagent/harness/smoke_episode_runner.py` - episode runner
- `rtlcodingagent/harness/smoke_dashboard.py` - HTML dashboard 渲染器
- `rtlcodingagent/harness/dashboard_visual_components.py` - 双语 dashboard 共享组件
- `rtlcodingagent/harness/dashboard_telemetry.py` - 确定性参考规模遥测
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
