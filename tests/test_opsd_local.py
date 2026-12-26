from __future__ import annotations

import math

from rtlcodingagent.train.opsd_local import (
    importance_sampling_loss,
    pair_training_rows,
    parse_args,
    reverse_kl_and_advantages,
    run_local_opsd,
    student_messages,
    teacher_messages,
)


def test_pair_training_rows_matches_exact_user_content():
    rl_rows = [
        {
            "prompt": [{"role": "user", "content": "implement a counter"}],
            "extra_info": {"instance_id": "sc-01"},
        },
        {
            "prompt": [{"role": "user", "content": "unmatched prompt"}],
            "extra_info": {"instance_id": "sc-99"},
        },
    ]
    sft_rows = [
        {
            "messages": [
                {"role": "user", "content": "implement a counter"},
                {"role": "assistant", "content": "module counter; endmodule"},
            ]
        }
    ]
    pairs = pair_training_rows(rl_rows, sft_rows)
    assert pairs == [
        {
            "task_id": "sc-01",
            "prompt": "implement a counter",
            "reference": "module counter; endmodule",
        }
    ]


def test_student_and_teacher_messages_keep_reference_privileged():
    student = student_messages("spec")
    teacher = teacher_messages("spec", "module answer; endmodule")
    assert "module answer" not in student[1]["content"]
    assert "module answer" in teacher[1]["content"]
    assert "privileged" in teacher[0]["content"].lower()


def test_reverse_kl_and_advantages_use_teacher_minus_student():
    reverse_kl, advantages = reverse_kl_and_advantages(
        [-1.0, -2.0],
        [-0.5, -1.0],
        kl_coef=0.5,
    )
    assert reverse_kl == [-0.5, -1.0]
    assert advantages == [0.25, 0.5]


def test_importance_sampling_loss_matches_ratio_mean():
    loss = importance_sampling_loss([-1.0, -1.0], [-1.0, -1.0], [1.0, 3.0])
    assert math.isclose(loss, -2.0)
    shifted = importance_sampling_loss([-2.0, -2.0], [-1.0, -1.0], [1.0, 1.0])
    assert math.isclose(shifted, -math.e)


def test_opsd_dry_run_pairs_artifacts_without_loading_model(tmp_path):
    config = parse_args(
        ["--dry-run", "--max-tasks", "2", "--out-dir", str(tmp_path)],
    )
    report = run_local_opsd(config)
    assert report["ok"] is True
    assert report["dry_run"] is True
    assert report["paired_tasks"] >= 2
    assert report["tasks"] == 2
    assert len(report["task_ids"]) == 2
    assert report["metrics"] == []
    assert (tmp_path / "opsd_report.json").exists()
