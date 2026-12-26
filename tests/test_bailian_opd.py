from __future__ import annotations

import pathlib

import pytest
import yaml

from rtlcodingagent.train.bailian_opd import (
    DEFAULT_TEMPLATE,
    LORA_KEYS,
    apply_env_overrides,
    build_submit_command,
    resolve_config,
    submit_job,
    validate_config,
)


def test_template_is_pure_opd_with_lora_nested_under_hyper_parameters():
    config = yaml.safe_load(DEFAULT_TEMPLATE.read_text(encoding="utf-8"))
    assert config["functions"] is None
    assert config["training"]["type"] == "pg_opd_lora"
    assert "teacher_model" in config
    assert all(key not in config["training"] for key in LORA_KEYS)
    assert all(key in config["training"]["hyper_parameters"] for key in LORA_KEYS)


def test_resolve_config_writes_valid_non_secret_yaml(tmp_path):
    resolved = resolve_config(env={}, out_dir=tmp_path)
    assert resolved["ok"] is True
    assert resolved["errors"] == []
    config_path = pathlib.Path(resolved["config_path"])
    assert config_path == tmp_path / "opd_config.yaml"
    written = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert written["teacher_model"] == "qwen3.5-397b-a17b"
    assert written["training"]["resources"]["mtu_capacity"] == 24
    assert written["functions"] is None


def test_pg_opd_prunes_lora_hyper_parameters(tmp_path):
    resolved = resolve_config(
        env={
            "BAILIAN_TRAINING_TYPE": "pg_opd",
            "BAILIAN_STUDENT_MODEL": "qwen3.5-9b",
            "BAILIAN_TEACHER_MODEL": "qwen3.5-397b-a17b",
        },
        out_dir=tmp_path,
    )
    assert resolved["ok"] is True
    assert resolved["config"]["training"]["type"] == "pg_opd"
    assert all(key not in resolved["config"]["training"]["hyper_parameters"] for key in LORA_KEYS)
    assert any("removes LoRA" in warning for warning in resolved["warnings"])


def test_teacher_must_be_model_studio_id_not_hf_path(tmp_path):
    resolved = resolve_config(
        env={"BAILIAN_TEACHER_MODEL": "Qwen/Qwen3-Coder-30B-A3B-Instruct"},
        out_dir=tmp_path,
    )
    assert resolved["ok"] is False
    assert any("registered model ID" in error for error in resolved["errors"])
    assert not (tmp_path / "opd_config.yaml").exists()


def test_env_overrides_and_validation_reject_bad_shapes(tmp_path):
    config = yaml.safe_load(DEFAULT_TEMPLATE.read_text(encoding="utf-8"))
    config = apply_env_overrides(
        config,
        {
            "BAILIAN_STUDENT_MODEL": "qwen3.5-9b",
            "BAILIAN_TEACHER_MODEL": "qwen3.5-397b-a17b",
            "BAILIAN_MTU_CAPACITY": "8",
        },
    )
    assert config["training"]["resources"]["mtu_capacity"] == 8
    errors, _ = validate_config(config)
    assert errors == []

    bad = dict(config)
    bad["functions"] = []
    errors, _ = validate_config(bad)
    assert any("functions must be null" in error for error in errors)

    bad_lora = yaml.safe_load(DEFAULT_TEMPLATE.read_text(encoding="utf-8"))
    bad_lora["training"]["hyper_parameters"]["lora_rank"] = 7
    errors, _ = validate_config(bad_lora)
    assert any("lora_rank" in error for error in errors)


def test_submit_command_and_missing_key(tmp_path):
    command = build_submit_command(tmp_path / "opd_config.yaml", "cn-beijing")
    assert command[:6] == ["dashscope", "--region", "cn-beijing", "-o", "json", "rl"]
    assert command[-2:] == ["--config", str(tmp_path / "opd_config.yaml")]
    with pytest.raises(RuntimeError, match="DASHSCOPE_API_KEY"):
        submit_job(tmp_path / "opd_config.yaml", "cn-beijing", env={})
