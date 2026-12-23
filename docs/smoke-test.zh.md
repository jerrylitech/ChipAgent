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
- `SMOKE_WITH_MODEL=1 make smoke` 在 profile 预算（15 分钟）内完成，前提是
  `SMOKE_MODEL_BASE_URL` 已设置、沙盒已启动。
- `--live-sandbox` 让 golden patch 打真实工具（Icarus / Verilator 仿真、
  Yosys 综合 + STA），而不是记录文件。
- smoke 只报接线成功，从不报 pass@k 或奖励校准。

## 相关文档与代码

- `data/smoke/counter8/` - smoke 任务：`task.json`、`golden_counter8.v`、
  `test_counter8.py`（cocotb ground truth）、`recorded_tool_results.json`
- `data/smoke/smoke_profile.yaml` - smoke profile
- `rtlcodingagent/harness/smoke_episode_runner.py` - episode runner
- `tests/test_smoke_episode_runner.py` - golden 档验收测试
- `docs/reward-design.zh.md`（奖励阶梯契约）、`docs/eval-signoff.zh.md`
  （smoke 不测什么）、`docs/model-selection.zh.md`（smoke 模型档）

## 已知缺口

- 模型档在首次实测前是计划状态；endpoint 与 rollout 通路 CI 不执行。
- 记录的工具结果是 fixture，不是实测值。live-sandbox 档测真实工具链，但需要
  Docker。
- 只有一个任务（counter8）。覆盖面在评测套件里。
