from types import SimpleNamespace

from rtlcodingagent.train import on_policy_distillation as opd


def test_dense_kl_alignment():
    assert opd.dense_kl([-1.0, -2.0], [-0.5, -2.5]) == [0.5, -0.5]
    assert opd.dense_kl([-1.0], [-0.5, -0.2]) == [0.5]
    assert opd.dense_kl([], []) == []


def test_combine_weights():
    opd.W_OUT, opd.W_KL = 1.0, 0.5
    assert opd.combine(0.4, "sim_pass", [1.0, -1.0]) == 0.4
    assert opd.combine(0.4, "sim_pass", [2.0, 2.0]) == 1.4


def test_gates_block_kl_bonus():
    opd.W_OUT, opd.W_KL = 1.0, 0.5
    assert opd.combine(0.1, "compile", [5.0]) == 0.1
    assert opd.combine(0.05, "parse", [5.0]) == 0.05
    assert opd.combine(0.2, "disagree", [5.0]) == 0.2
    assert opd.combine(0.4, "sim_pass", []) == 0.4


def test_logprob_dict_and_object():
    assert opd._logprob({1: {"logprob": -0.25}}) == -0.25
    assert opd._logprob({1: SimpleNamespace(logprob=-0.5)}) == -0.5
