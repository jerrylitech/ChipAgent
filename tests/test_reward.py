from types import SimpleNamespace

from rtlcodingagent.train import reward


class FakeSandbox:
    def __init__(
        self, parse_ok=True, elab_ok=True, compile_ok=True, a_pass=True, b_pass=True, failures=0
    ):
        self.parse_ok, self.elab_ok, self.compile_ok = parse_ok, elab_ok, compile_ok
        self.a_pass, self.b_pass, self.failures = a_pass, b_pass, failures

    def compile(self, sources, top="dut"):
        return SimpleNamespace(
            ok=self.compile_ok,
            parse_ok=self.parse_ok,
            parse_errors=0 if self.parse_ok else 2,
            elab_ok=self.elab_ok,
            elab_errors=0 if self.elab_ok else 3,
            compile_errors=0 if self.compile_ok else 1,
        )

    def sim(self, sources, top="dut", simulator="icarus"):
        passed = self.a_pass if simulator == "icarus" else self.b_pass
        return SimpleNamespace(passed=passed, tests=4, failures=0 if passed else self.failures)

    def ppa(self, sources, **kw):
        return SimpleNamespace(area=500.0, wns_ns=-1.0, power_mw=2.0)


TASK = {"reward_model": {"ground_truth": "tb"}, "extra_info": {"id": "t", "ppa": {}}}


def _with(fake):
    reward._SB = fake
    reward._CACHE.clear()
    reward.push_to_gateway = lambda *a, **k: None


def test_syntax_score_is_average_of_tool_checks():
    _with(FakeSandbox(compile_ok=False, elab_ok=True))
    r_one, g_one = reward.compute_reward("x", TASK)
    _with(FakeSandbox(compile_ok=True, elab_ok=False))
    r_two, g_two = reward.compute_reward("x", TASK)
    assert g_one == g_two == "syntax"
    assert abs(r_one - reward.W_SYN * 0.5) < 1e-9
    assert abs(r_two - reward.W_SYN * 0.5) < 1e-9
    _with(FakeSandbox(compile_ok=False, elab_ok=False))
    assert reward.compute_reward("x", TASK) == (0.0, "syntax")


def test_disagree_keeps_averaged_function_score_and_blocks_ppa():
    _with(FakeSandbox(a_pass=True, b_pass=False, failures=1))
    r, gate = reward.compute_reward("x", TASK, use_ppa=True)
    assert gate == "disagree"
    assert abs(r - (reward.W_SYN + reward.W_FUN * 0.875)) < 1e-9


def test_per_test_partial_credit():
    _with(FakeSandbox(a_pass=False, b_pass=False, failures=1))
    r, gate = reward.compute_reward("x", TASK)
    assert gate == "sim_partial"
    assert abs(r - (reward.W_SYN + reward.W_FUN * 0.75)) < 1e-9


def test_full_pass_without_ppa_caps_at_syn_plus_fun():
    _with(FakeSandbox())
    r, gate = reward.compute_reward("x", TASK, use_ppa=False)
    assert gate == "sim_pass" and abs(r - (reward.W_SYN + reward.W_FUN)) < 1e-9


def test_ppa_is_target_relative_and_gated():
    _with(FakeSandbox())
    r, gate = reward.compute_reward("x", TASK, use_ppa=True)
    assert gate == "ppa" and reward.W_SYN + reward.W_FUN < r <= 1.0
    _with(FakeSandbox(a_pass=False, b_pass=False, failures=1))
    assert reward.compute_reward("x", TASK, use_ppa=True)[1] == "sim_partial"


def test_ppa_missing_metrics_score_zero():
    _with(FakeSandbox())
    reward._SB.ppa = lambda sources, **kw: SimpleNamespace(area=0.0, wns_ns=-20.0, power_mw=0.0)
    r, gate = reward.compute_reward("x", TASK, use_ppa=True)
    assert gate == "ppa" and abs(r - (reward.W_SYN + reward.W_FUN)) < 1e-9


def test_cache_hit():
    _with(FakeSandbox())
    first = reward.compute_reward("x", TASK)
    assert reward.compute_reward("x", TASK) == first
    assert len(reward._CACHE) == 1
