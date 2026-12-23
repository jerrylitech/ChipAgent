# 贡献指南：RTL Coding Agent

[English](CONTRIBUTING.md) | 中文

感谢参与这条RTL 代码模型后训练管线。

## 开发环境

```bash
git clone https://github.com/jerrylitech/RTLCodingAgent.git && cd RTLCodingAgent
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make test lint          # 纯 CPU 检查：lint、格式、类型、单元测试
```

检查不需要 GPU、网络或音频。本仓库是 plan-only：交付契约、脚本与配置；
训练与服务在生产启动时执行，绝不在 CI 里跑。

## 约定

- **文件名即功能。** 描述性 `snake_case`，尽量动宾结构
  （`verify_dual_sim_equivalence.py`、`synthetic_audio_quality_checks.py`）。
  不用看不懂的缩写；领域标准缩写（SFT、GRPO、RL、PPA）可以用。
- **单一顶层包。** 所有 Python 代码在 `rtlcodingagent/` 下；测试在 `tests/`。
- **双语文档。** 每份文档都有 `foo.md`（英）与 `foo.zh.md`（中），顶部互链，
  同一次提交里同步修改。
- **质量门。** `ruff check`、`ruff format --check`、`mypy`、`pytest` 必须全过，
  CI 强制全部四项。推送前跑 `make format typecheck`。
- **如实标注。** 未实测的数字标估计；计划产物标 plan-only。不把计划说成测量。

## 提交与 PR

提交信息用祈使句、简洁（"Add ..."、"Fix ..."、"Rename ..."）。
凡改动契约（schema、reward、门控）先开 issue 讨论。PR 填模板，一个 PR 只管一件事。
