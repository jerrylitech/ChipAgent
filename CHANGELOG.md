# Changelog

English | [中文](CHANGELOG.zh.md)

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Local smoke test plan (`docs/smoke-test.md`, `make smoke` /
  `SMOKE_WITH_MODEL=1 make smoke`): a seeded 8-bit counter task with cocotb
  ground truth and recorded sandbox fixtures (`data/smoke/`), a smoke episode
  runner (`rtlcodingagent/harness/smoke_episode_runner.py`) that replays the
  golden patch through the real reward ladder and writes an EpisodeTrace JSON,
  smoke profile config and golden-tier tests. The reward ladder now forwards
  the task's top module to the sandbox.
- Consumer demos for Codex, Claude Code, MiMo Code and DeepSeek Harness alongside Pi
  (`consumers/codex-demo/`, `consumers/claude-code-demo/`, `consumers/mimo-code-demo/`,
  `consumers/deepseek-harness-demo/`), each with a native config sample and bilingual
  README: third-party coding CLIs consume the served endpoint unmodified.
- `docs/engineering-challenges.md` (+ zh): per-stage engineering difficulties
  and pain points, key design judgments, human/AI split, expected outcomes with
  acceptance criteria, and related docs/code, covering the eight-stage
  lifecycle.

### Changed
- Project renamed to **RTL Coding Agent** (repository `jerrylitech/RTLCodingAgent`,
  Python package `chipagent` -> `rtlcodingagent`); positioned as a Coding Agent
  subproject (base class: [jerrylitech/CodingAgent](https://github.com/jerrylitech/CodingAgent)).
- Documentation restyled to plain engineer prose: aphorism headers and metaphors
  removed. Site pages reorganized per stage into five parts (challenges and pain
  points, key design judgments, human / AI split, expected outcomes and acceptance
  criteria, docs and code); ASCII diagrams in `docs/architecture` and
  `docs/distributed` replaced with mermaid, the site cluster diagram with SVG.

## [0.1.0] - 2026-12-22

### Added
- Initial public plan-only release: eight-stage lifecycle contracts, scripts,
  configs, bilingual documentation, CPU-only CI (lint, format, types, tests).
- MIT license, contributing guide, security policy, issue/PR templates.

### Changed
- Restructured into a single top-level package (`rtlcodingagent/`) with
  descriptive module filenames; all imports, docs and site links updated.
