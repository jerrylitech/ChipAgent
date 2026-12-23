import json

import pytest

from rtlcodingagent.harness import harness_registry as hr


def test_registry_covers_mix():
    assert set(hr.HARNESS_MIX) == set(hr.REGISTRY)
    assert hr.REGISTRY["rtlcodingagent"].kind == "white_box"
    assert hr.REGISTRY["mimoagent"].source == "github.com/XiaomiMiMo/mimoagent"
    assert hr.REGISTRY["pi"].kind == "black_box"
    assert hr.REGISTRY["mini-swe-agent"].kind == "black_box"


def test_assign_harnesses_rotation():
    labels = hr.assign_harnesses(8)
    assert labels == list(hr.HARNESS_MIX) * 2
    assert hr.assign_harnesses(1) == [hr.HARNESS_MIX[0]]
    with pytest.raises(ValueError):
        hr.assign_harnesses(3, ())
    with pytest.raises(ValueError):
        hr.assign_harnesses(3, ("rtlcodingagent", "ghost"))


def test_resolve_command_mimoagent_and_override(monkeypatch):
    cmd = hr.resolve_command("mimoagent", "t0", dataset_path="d.jsonl", out_dir="out")
    assert cmd[:3] == ["uv", "run", "mimoagent"]
    assert cmd[cmd.index("--dataset") + 1] == "d.jsonl"
    assert cmd[cmd.index("-o") + 1] == "out"
    monkeypatch.setenv("RTLCODINGAGENT_HARNESS_CMD_PI", "pi --model m t.jsonl")
    assert hr.resolve_command("pi", "t0") == ["pi", "--model", "m", "t.jsonl"]


def test_resolve_command_unconfigured():
    with pytest.raises(hr.HarnessNotConfigured):
        hr.resolve_command("pi", "t0")
    with pytest.raises(hr.HarnessNotConfigured):
        hr.resolve_command("ghost", "t0")


def test_collect_result(tmp_path):
    (tmp_path / hr.RESULT_CONTRACT).write_text(json.dumps({"final_rtl": "module m; endmodule"}))
    assert hr.collect_result(str(tmp_path)) == "module m; endmodule"
    with pytest.raises(hr.HarnessNotConfigured):
        hr.collect_result(str(tmp_path / "missing"))


def test_run_episode_dispatch(monkeypatch):
    task = {"agent_name": "rtlcodingagent", "extra_info": {"instance_id": "t0"}}
    monkeypatch.setattr(hr, "run_rtlcodingagent_episode", lambda c, m, t, k: ("white", t))
    assert hr.run_episode(None, "model", task, 6) == ("white", task)

    seen = {}

    def fake_black(name, client, model, task, max_turns):
        seen["name"] = name
        return "black"

    monkeypatch.setattr(hr, "run_black_box_episode", fake_black)
    task["agent_name"] = "pi"
    assert hr.run_episode(None, "model", task) == "black"
    assert seen["name"] == "pi"

    task["agent_name"] = "ghost"
    with pytest.raises(hr.HarnessNotConfigured):
        hr.run_episode(None, "model", task)


def test_run_black_box_episode(tmp_path, monkeypatch):
    monkeypatch.setenv("RTLCODINGAGENT_HARNESS_CMD_MINI_SWE_AGENT", "fakecli run")
    out = tmp_path / "out"
    calls = {}

    def fake_run(command, check, env):
        calls["command"] = command
        out.mkdir(parents=True, exist_ok=True)
        (out / hr.RESULT_CONTRACT).write_text(json.dumps({"final_rtl": "module x; endmodule"}))

    monkeypatch.setattr(hr.subprocess, "run", fake_run)
    monkeypatch.setattr(hr, "compute_reward", lambda rtl, task: (0.5, "sim_pass"))
    task = {"extra_info": {"instance_id": "t9"}}
    trace = hr.run_black_box_episode("mini-swe-agent", None, "model", task, out_dir=str(out))
    assert calls["command"] == ["fakecli", "run"]
    assert trace.task_id == "t9"
    assert trace.final_rtl == "module x; endmodule"
    assert trace.reward == 0.5 and trace.gate == "sim_pass"
