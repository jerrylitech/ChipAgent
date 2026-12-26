"""Testbench reliability gates: coverage on the source RTL and mutation score.

Passing on the source RTL in both simulators only proves the testbench agrees with itself on
one good design. Coverage shows the testbench exercises the design at all; mutation score
shows it rejects buggy variants of the design.
"""

from __future__ import annotations

import re

from rtlcodingagent.sandbox.client import Sandbox

MUTATION_RULES = (
    (r"==", "!="),
    (r"!=", "=="),
    (r"&&", "||"),
    (r"\|\|", "&&"),
    (r" \+ ", " - "),
    (r" - ", " + "),
)


def mutation_candidates(rtl: str) -> list[tuple[int, int, str]]:
    seen: set[int] = set()
    candidates: list[tuple[int, int, str]] = []
    for pattern, replacement in MUTATION_RULES:
        for match in re.finditer(pattern, rtl):
            if match.start() in seen:
                continue
            seen.add(match.start())
            candidates.append((match.start(), match.end(), replacement))
    return sorted(candidates)


def generate_mutants(rtl: str, limit: int) -> list[str]:
    """At most `limit` single-operator mutants, spread evenly over the RTL."""
    candidates = mutation_candidates(rtl)
    if limit <= 0 or not candidates:
        return []
    if len(candidates) <= limit:
        chosen = candidates
    else:
        step = len(candidates) / limit
        chosen = [candidates[int(i * step)] for i in range(limit)]
    return [rtl[:start] + replacement + rtl[end:] for start, end, replacement in chosen]


def score_coverage(coverage: dict | None) -> float | None:
    """Mean of available branch and toggle hit ratios."""
    if not coverage:
        return None
    values = [v for v in (coverage.get("branch"), coverage.get("toggle")) if v is not None]
    return sum(values) / len(values) if values else None


def mutation_report(sb: Sandbox, rtl: str, tb: str, top: str, limit: int) -> dict | None:
    """Run the testbench against mutants of the source RTL; a failing run kills the mutant."""
    mutants = generate_mutants(rtl, limit)
    killed = survived = skipped = 0
    for mutant in mutants:
        sources = {"dut.v": mutant, "test_dut.py": tb}
        if not sb.compile(sources, top=top).ok:
            skipped += 1
            continue
        if sb.sim(sources, top=top, simulator="icarus").passed:
            survived += 1
        else:
            killed += 1
    evaluated = killed + survived
    if not evaluated:
        return None
    return {
        "mutants": evaluated,
        "killed": killed,
        "skipped": skipped,
        "score": killed / evaluated,
    }
