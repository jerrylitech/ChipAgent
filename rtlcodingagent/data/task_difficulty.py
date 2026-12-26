"""Separate structural module scope from empirical task difficulty."""

from __future__ import annotations

import re

MODULE_DECL_RE = re.compile(r"\bmodule\s+[A-Za-z_]\w*\b")
EASY_PASS_RATE = 0.5
EASY_REWARD_MEAN = 0.75


def classify_module_scope(rtl: str) -> str:
    """Return single-module or multi-module from module declarations in RTL."""
    return "multi-module" if len(MODULE_DECL_RE.findall(rtl)) > 1 else "single-module"


def classify_sample_difficulty(passes: int, samples: int) -> str:
    """Difficulty from repeated verification samples: all pass easy, none hard, partial medium."""
    if samples <= 0 or passes <= 0:
        return "hard"
    if passes >= samples:
        return "easy"
    return "medium"


def classify_difficulty(
    *,
    pass_rate: float | None = None,
    mean_reward: float | None = None,
) -> str:
    """Derive easy/medium/hard from model performance; unrated without evidence."""
    if pass_rate is not None:
        if pass_rate <= 0.0:
            return "hard"
        if pass_rate >= EASY_PASS_RATE:
            return "easy"
        return "medium"
    if mean_reward is not None:
        if mean_reward <= 0.0:
            return "hard"
        if mean_reward >= EASY_REWARD_MEAN:
            return "easy"
        return "medium"
    return "unrated"
