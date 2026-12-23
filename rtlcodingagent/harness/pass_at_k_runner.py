"""pass@k evaluation runner over the standardized harness tools."""

from __future__ import annotations

import math
import os
import pathlib

import pyarrow as pa
import pyarrow.parquet as pq
from openai import OpenAI

from rtlcodingagent.harness.tool_call_schema import ToolCall
from rtlcodingagent.harness.tool_registry import execute
from rtlcodingagent.telemetry.opentelemetry_tracing import setup

setup("eval-runner")
OUT = pathlib.Path("artifacts/eval")


def pass_at_k(n: int, c: int, k: int) -> float:
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def run_suite(
    client: OpenAI, model: str, suite: str, tasks: list[dict], n: int = 10, k: int = 10
) -> dict:
    rows = []
    for task in tasks:
        resp = client.chat.completions.create(
            model=model,
            messages=task["prompt"],
            n=n,
        )
        correct = 0
        for choice in resp.choices:
            rtl = choice.message.content or ""
            ret = execute(
                ToolCall(
                    id=task["id"],
                    name="sim",
                    arguments={"sources": {"dut.v": rtl, "test_dut.py": task["tb"]}},
                )
            )
            correct += ret.status == "ok" and ret.metrics.get("passed", False)
        rows.append(
            {
                "suite": suite,
                "task_id": task["id"],
                "n": n,
                "c": correct,
                "pass_at_k": pass_at_k(n, correct, k),
            }
        )
    OUT.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), OUT / f"{suite}.parquet")
    mean = sum(r["pass_at_k"] for r in rows) / len(rows) if rows else 0.0
    return {"suite": suite, "tasks": len(rows), f"pass@{k}": mean}


def main() -> None:
    from rtlcodingagent.eval.benchmark_adapters import load_suite

    client = OpenAI(
        base_url=os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1"), api_key="local"
    )
    model = os.environ.get("EVAL_MODEL", "XiaomiMiMo/MiMo-V2.6-Flash")
    for suite in os.environ.get("EVAL_SUITES", "verilogeval rtllm cvdp").split():
        print(run_suite(client, model, suite, load_suite(suite)))


if __name__ == "__main__":
    main()
