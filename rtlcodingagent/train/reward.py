"""Progressive dense verifiable reward: syntax -> function -> PPA.

Each layer is gated by the previous one, but every layer emits continuous partial credit
inside the deepest level the sample reaches, so even broken rollouts carry gradient signal:

    R = w_syn * S_syn + w_fun * S_fun + w_ppa * S_ppa,  R in [0, 1]

Dual-simulator disagreement caps R at the syntax layer and raises a reward-hacking counter.
Results are cached by (code hash, weights, constraints). See docs/reward-design.md.
"""

from __future__ import annotations

import hashlib
import os

from prometheus_client import REGISTRY, Counter, push_to_gateway

from rtlcodingagent.sandbox.client import Sandbox
from rtlcodingagent.telemetry.opentelemetry_tracing import record_span

_CACHE: dict[tuple, tuple[float, str]] = {}
_SB = Sandbox()
DISAGREE = Counter("reward_dual_sim_disagree_total", "dual-simulator disagreements")

W_SYN = float(os.environ.get("REWARD_W_SYN", "0.2"))
W_FUN = float(os.environ.get("REWARD_W_FUN", "0.5"))
W_PPA = float(os.environ.get("REWARD_W_PPA", "0.3"))


def _weights(use_ppa: bool) -> tuple[float, float, float]:
    # No renormalization when PPA is off: R stays an absolute quality score (cap 0.7);
    # GRPO normalizes advantages within each prompt group, so the scale is immaterial.
    return W_SYN, W_FUN, W_PPA if use_ppa else 0.0


def _syntax_score(comp) -> tuple[float, str]:
    """Milestones parse -> elaboration -> compile, with 1/(1+errors) shaping inside a stage."""
    if not comp.parse_ok:
        return 0.25 / (1 + comp.parse_errors), "parse"
    if not comp.elab_ok:
        return 0.25 + 0.25 / (1 + comp.elab_errors), "elab"
    if not comp.ok:
        return 0.5 + 0.25 / (1 + comp.compile_errors), "compile"
    return 1.0, "syntax"


def _pass_frac(r) -> float:
    if r.tests:
        return 1.0 - r.failures / r.tests
    return 1.0 if r.passed else 0.0


def _ppa_score(ppa, target: dict) -> float:
    """Target-relative scores: meeting the task target scores 1, worse decays continuously."""
    clock = target.get("clock_ns", 10.0)
    timing = 1.0 if ppa.wns_ns >= 0 else max(0.0, 1.0 + ppa.wns_ns / clock)
    area = min(1.0, target.get("area_um2", 1000.0) / ppa.area) if ppa.area > 0 else 0.0
    power = min(1.0, target.get("power_mw", 10.0) / ppa.power_mw) if ppa.power_mw > 0 else 0.0
    return (timing + area + power) / 3.0


def compute_reward(code: str, task: dict, use_ppa: bool | None = None) -> tuple[float, str]:
    if use_ppa is None:
        use_ppa = os.environ.get("REWARD_USE_PPA", "0") == "1"
    info = task.get("extra_info", {})
    target = info.get("ppa", {})
    w_syn, w_fun, w_ppa = _weights(use_ppa)
    key = (
        hashlib.sha256(code.encode()).hexdigest(),
        (w_syn, w_fun, w_ppa),
        str(target),
        str(task.get("reward_model", {}).get("ground_truth"))[:64],
    )
    if key in _CACHE:
        return _CACHE[key]
    sources = {"dut.v": code, "test_dut.py": task["reward_model"]["ground_truth"]}
    top = info.get("top", "dut")
    s_syn, stage = _syntax_score(_SB.compile(sources, top=top))
    s_fun = s_ppa = 0.0
    if s_syn == 1.0:
        a = _SB.sim(sources, top=top, simulator="icarus")
        b = _SB.sim(sources, top=top, simulator="verilator")
        if a.passed != b.passed:
            stage = "disagree"
            DISAGREE.inc()
            push_to_gateway(
                os.environ.get("PUSHGATEWAY_URL", "http://localhost:9091"),
                job="reward",
                registry=REGISTRY,
            )
        else:
            s_fun = 0.5 * (_pass_frac(a) + _pass_frac(b))
            stage = "sim_pass" if a.passed and b.passed else "sim_partial"
            if stage == "sim_pass" and use_ppa:
                ppa = _SB.ppa(
                    sources,
                    top=top,
                    clock_ns=target.get("clock_ns", 10.0),
                    liberty=target.get("liberty", "nangate45"),
                    activity=target.get("activity"),
                )
                s_ppa = _ppa_score(ppa, target)
                stage = "ppa"
    total = w_syn * s_syn + w_fun * s_fun + w_ppa * s_ppa
    record_span(
        "reward",
        {
            "task_id": info.get("id"),
            "s_syn": s_syn,
            "s_fun": s_fun,
            "s_ppa": s_ppa,
            "use_ppa": use_ppa,
        },
        reward=total,
        gate=stage,
    )
    out = (total, stage)
    _CACHE[key] = out
    return out
