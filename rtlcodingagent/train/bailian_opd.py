"""Resolve, validate and submit the Alibaba Cloud Model Studio OPD job.

Model Studio's official OPD config nests LoRA fields under
``training.hyper_parameters`` and chooses the training mode explicitly through
``training.type`` (``pg_opd`` or ``pg_opd_lora``). This helper applies repo env
overrides, validates the hard constraints from the official docs, writes a
non-secret resolved YAML, and on ``--submit`` calls the ``dashscope`` CLI.

References:
- https://help.aliyun.com/zh/model-studio/opd-training-config
- https://help.aliyun.com/zh/model-studio/opd-training
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import pathlib
import shutil
import subprocess
from collections.abc import Mapping
from typing import Any

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_TEMPLATE = ROOT / "rtlcodingagent" / "train" / "configs" / "bailian_opd.yaml"
DEFAULT_OUT_DIR = ROOT / "artifacts" / "bailian"
DEFAULT_REGION = "cn-beijing"
LORA_KEYS = ("lora_rank", "lora_alpha", "lora_dropout", "lora_target_modules")
LORA_RANKS = {8, 16, 32, 64}
LORA_ALPHAS = {16, 32, 64, 128}


def _resolve_path(value: str, root: pathlib.Path) -> pathlib.Path:
    path = pathlib.Path(value)
    if not path.is_absolute():
        path = root / path
    return path


def apply_env_overrides(config: dict, env: Mapping[str, str] | None = None) -> dict:
    """Apply non-secret repo env overrides onto the template config."""
    active = os.environ if env is None else env
    resolved = copy.deepcopy(config)
    if active.get("BAILIAN_JOB_NAME"):
        resolved["name"] = active["BAILIAN_JOB_NAME"]
    model = resolved.setdefault("model", {})
    if active.get("BAILIAN_STUDENT_MODEL"):
        model["name"] = active["BAILIAN_STUDENT_MODEL"]
    if active.get("BAILIAN_TEACHER_MODEL"):
        resolved["teacher_model"] = active["BAILIAN_TEACHER_MODEL"]
    datasets = resolved.get("datasets") or []
    train_file = active.get("BAILIAN_TRAIN_FILE")
    val_file = active.get("BAILIAN_VAL_FILE")
    for dataset in datasets:
        if not isinstance(dataset, dict):
            continue
        if dataset.get("type") == "training" and train_file:
            dataset["file_name"] = train_file
        elif dataset.get("type") == "validation" and val_file:
            dataset["file_name"] = val_file
    training = resolved.setdefault("training", {})
    if active.get("BAILIAN_TRAINING_TYPE"):
        training["type"] = active["BAILIAN_TRAINING_TYPE"]
    resources = training.setdefault("resources", {})
    if active.get("BAILIAN_MTU_SPEC_CODE"):
        resources["mtu_spec_code"] = active["BAILIAN_MTU_SPEC_CODE"]
    if active.get("BAILIAN_MTU_CAPACITY"):
        try:
            resources["mtu_capacity"] = int(active["BAILIAN_MTU_CAPACITY"])
        except ValueError:
            resources["mtu_capacity"] = active["BAILIAN_MTU_CAPACITY"]
    return resolved


def normalize_for_training_type(config: dict) -> dict:
    """Keep LoRA fields for pg_opd_lora and prune them for full-parameter pg_opd."""
    resolved = copy.deepcopy(config)
    training = resolved.get("training") or {}
    training_type = training.get("type")
    hyper = training.setdefault("hyper_parameters", {})
    if training_type == "pg_opd":
        for key in LORA_KEYS:
            hyper.pop(key, None)
    return resolved


def validate_model_id(value: object, role: str) -> list[str]:
    errors: list[str] = []
    name = str(value or "").strip()
    if not name:
        errors.append(f"{role} model ID is empty")
        return errors
    if "/" in name or "\\" in name:
        errors.append(
            f"{role} model '{name}' looks like a repo or local path; "
            "Model Studio requires a registered model ID"
        )
    if name.endswith((".safetensors", ".gguf", ".bin")):
        errors.append(f"{role} model '{name}' looks like a weight file, not a model ID")
    return errors


def _dataset_paths(config: dict) -> list[tuple[str, pathlib.Path]]:
    paths = []
    for dataset in config.get("datasets") or []:
        if isinstance(dataset, dict) and dataset.get("file_name"):
            paths.append((str(dataset.get("type", "unknown")), pathlib.Path(dataset["file_name"])))
    return paths


def validate_config(
    config: dict,
    root: pathlib.Path | None = None,
    check_files: bool = True,
) -> tuple[list[str], list[str]]:
    base = pathlib.Path(root) if root is not None else ROOT
    errors: list[str] = []
    warnings: list[str] = []
    if not config.get("name"):
        errors.append("name is required")
    if "model" not in config or not isinstance(config["model"], dict):
        errors.append("model.name is required")
        student = ""
    else:
        student = str(config["model"].get("name") or "")
        errors.extend(validate_model_id(student, "student"))
    teacher = str(config.get("teacher_model") or "")
    if not teacher:
        errors.append("teacher_model is required to trigger distillation")
    else:
        errors.extend(validate_model_id(teacher, "teacher"))
    if student and teacher and student == teacher:
        errors.append("teacher_model must differ from student model")
    if student and teacher:
        student_family = student.split("-")[0].lower()
        teacher_family = teacher.split("-")[0].lower()
        if student_family != teacher_family:
            warnings.append(
                "student and teacher prefixes differ; confirm same tokenizer family "
                "and teacher strength"
            )
    if config.get("functions") == []:
        errors.append("functions must be null for pure Model OPD, not []")
    if config.get("functions") is not None:
        errors.append("functions must be null for pure Model OPD")
    training = config.get("training")
    if not isinstance(training, dict):
        errors.append("training section is required")
        return errors, warnings
    training_type = training.get("type")
    if training_type not in ("pg_opd", "pg_opd_lora"):
        errors.append("training.type must be pg_opd or pg_opd_lora")
    hyper = training.get("hyper_parameters")
    if not isinstance(hyper, dict):
        errors.append("training.hyper_parameters is required")
        hyper = {}
    if training_type == "pg_opd_lora":
        if any(key in hyper for key in LORA_KEYS) is False:
            errors.append("pg_opd_lora requires LoRA fields under training.hyper_parameters")
        if "lora_rank" in hyper and hyper["lora_rank"] not in LORA_RANKS:
            errors.append(f"lora_rank must be one of {sorted(LORA_RANKS)}")
        if "lora_alpha" in hyper and hyper["lora_alpha"] not in LORA_ALPHAS:
            errors.append(f"lora_alpha must be one of {sorted(LORA_ALPHAS)}")
        dropout = hyper.get("lora_dropout")
        if isinstance(dropout, (int, float)) and not 0 <= float(dropout) < 0.2:
            errors.append("lora_dropout must be in [0, 0.2)")
        if hyper.get("lora_target_modules") not in (None, "all-linear"):
            errors.append("lora_target_modules must be all-linear")
    elif any(key in hyper for key in LORA_KEYS):
        warnings.append("pg_opd removes LoRA hyper_parameters")
    resources = training.get("resources")
    if not isinstance(resources, dict):
        errors.append("training.resources is required")
    else:
        if resources.get("charge_type") != "mtu_postpaid":
            warnings.append("charge_type is not mtu_postpaid; confirm billing")
        if not resources.get("mtu_spec_code"):
            errors.append("training.resources.mtu_spec_code is required")
        if not isinstance(resources.get("mtu_capacity"), int):
            errors.append("training.resources.mtu_capacity must be an integer")
    datasets = config.get("datasets")
    if not isinstance(datasets, list) or not datasets:
        errors.append("datasets must include training and validation entries")
        return errors, warnings
    types = {item.get("type") for item in datasets if isinstance(item, dict)}
    if "training" not in types:
        errors.append("datasets must include a training entry")
    if "validation" not in types:
        warnings.append("datasets has no validation entry")
    if check_files:
        for kind, path in _dataset_paths(config):
            if not _resolve_path(str(path), base).exists():
                errors.append(f"dataset file for {kind} not found: {path}")
    return errors, warnings


def resolve_config(
    template_path: pathlib.Path | None = None,
    env: Mapping[str, str] | None = None,
    root: pathlib.Path | None = None,
    check_files: bool = True,
    out_dir: pathlib.Path | None = None,
) -> dict:
    base = pathlib.Path(root) if root is not None else ROOT
    template = pathlib.Path(template_path) if template_path is not None else DEFAULT_TEMPLATE
    loaded = yaml.safe_load(template.read_text(encoding="utf-8")) or {}
    if not isinstance(loaded, dict):
        loaded = {}
    raw = apply_env_overrides(loaded, env)
    had_lora = any(
        key in ((raw.get("training") or {}).get("hyper_parameters") or {})
        for key in LORA_KEYS
    )
    resolved = normalize_for_training_type(raw)
    errors, warnings = validate_config(resolved, root=base, check_files=check_files)
    if had_lora and (resolved.get("training") or {}).get("type") == "pg_opd":
        warnings.append("pg_opd removes LoRA hyper_parameters")
    out = pathlib.Path(out_dir) if out_dir is not None else DEFAULT_OUT_DIR
    out = out if out.is_absolute() else base / out
    config_path = out / "opd_config.yaml"
    if not errors:
        out.mkdir(parents=True, exist_ok=True)
        config_path.write_text(
            yaml.safe_dump(resolved, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
    return {
        "ok": not errors,
        "config": resolved,
        "errors": errors,
        "warnings": warnings,
        "config_path": str(config_path) if not errors else "",
    }


def build_submit_command(
    config_path: pathlib.Path,
    region: str = DEFAULT_REGION,
) -> list[str]:
    return [
        "dashscope",
        "--region",
        region,
        "-o",
        "json",
        "rl",
        "jobs",
        "create",
        "--config",
        str(config_path),
    ]


def submit_job(
    config_path: pathlib.Path,
    region: str = DEFAULT_REGION,
    env: Mapping[str, str] | None = None,
) -> dict:
    active_env = dict(os.environ if env is None else env)
    if not active_env.get("DASHSCOPE_API_KEY"):
        raise RuntimeError("DASHSCOPE_API_KEY is not set")
    executable = shutil.which("dashscope", path=active_env.get("PATH"))
    if not executable:
        raise RuntimeError("dashscope CLI is not installed or not on PATH")
    command = build_submit_command(config_path, region)
    result = subprocess.run(
        command,
        env=active_env,
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "returncode": result.returncode,
        "command": command,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Resolve/validate/submit Model Studio OPD job")
    parser.add_argument("--template", default=str(DEFAULT_TEMPLATE))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--region", default=os.environ.get("BAILIAN_REGION", DEFAULT_REGION))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--dry-run", action="store_true", help="resolve and validate only")
    group.add_argument("--submit", action="store_true", help="submit through dashscope CLI")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    resolved = resolve_config(
        template_path=pathlib.Path(args.template),
        out_dir=pathlib.Path(args.out_dir),
    )
    payload: dict[str, Any] = {
        "ok": resolved["ok"],
        "dry_run": not args.submit,
        "errors": resolved["errors"],
        "warnings": resolved["warnings"],
        "config_path": resolved["config_path"],
    }
    if not resolved["ok"]:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 2
    config = resolved["config"]
    payload.update(
        {
            "job_name": config.get("name"),
            "student_model": (config.get("model") or {}).get("name"),
            "teacher_model": config.get("teacher_model"),
            "training_type": (config.get("training") or {}).get("type"),
            "datasets": [
                {"type": item.get("type"), "file_name": item.get("file_name")}
                for item in config.get("datasets") or []
                if isinstance(item, dict)
            ],
            "command": build_submit_command(pathlib.Path(resolved["config_path"]), args.region),
            "key_set": bool(os.environ.get("DASHSCOPE_API_KEY")),
        }
    )
    if args.submit:
        try:
            result = submit_job(pathlib.Path(resolved["config_path"]), args.region)
        except RuntimeError as exc:
            payload["ok"] = False
            payload["error"] = str(exc)
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 1
        payload["submit"] = result
        payload["ok"] = result["returncode"] == 0
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
