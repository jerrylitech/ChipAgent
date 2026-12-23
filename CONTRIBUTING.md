# Contributing to RTL Coding Agent

English | [中文](CONTRIBUTING.zh.md)

Thanks for helping improve this production-grade factory for RTL code models.

## Development setup

```bash
git clone https://github.com/jerrylitech/RTLCodingAgent.git && cd RTLCodingAgent
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make test lint          # CPU-only checks: lint, format, types, unit tests
```

No GPU, network or audio is needed for the checks. This repository is plan-only:
contracts, scripts and configs ship here; training and serving execute at the
production kickoff, never in CI.

## Conventions

- **Filenames state the function.** Descriptive `snake_case`, verb-object where
  possible (`verify_dual_sim_equivalence.py`, `synthetic_audio_quality_checks.py`).
  No opaque abbreviations; standard domain acronyms (SFT, GRPO, RL, PPA) are fine.
- **One top-level package.** All Python lives under `rtlcodingagent/`; tests under `tests/`.
- **Bilingual docs.** Every document exists as `foo.md` (English) and `foo.zh.md`
  (Chinese), cross-linked at the top. Change both in the same commit.
- **Quality gates.** `ruff check`, `ruff format --check`, `mypy` and `pytest` must
  pass; CI enforces all four. Run `make format typecheck` before pushing.
- **Known gaps.** Unmeasured numbers are labelled estimates; plan artifacts are
  labelled plan-only. Do not present a plan as a measurement.

## Commits and pull requests

Imperative, concise commit messages ("Add ...", "Fix ...", "Rename ...").
Open an issue first for anything that changes a contract (schemas, rewards,
gates). Fill in the pull request template; keep one concern per PR.
