"""Reporter: pass@k tables, failure attribution, and a non-regression release gate."""

from __future__ import annotations

import argparse
import json
import pathlib

import duckdb

OUT = pathlib.Path("artifacts/eval")


def report(suites: list[str]) -> dict:
    con = duckdb.connect()
    rows = []
    for suite in suites:
        p = OUT / f"{suite}.parquet"
        if not p.exists():
            continue
        df = con.execute(f"SELECT * FROM read_parquet('{p}')").df()
        rows.append(
            {
                "suite": suite,
                "tasks": len(df),
                "pass_at_k": float(df["pass_at_k"].mean()),
                "zero_pass_tasks": int((df["c"] == 0).sum()),
            }
        )
    return {"suites": rows}


def gate(current: dict, baseline_path: pathlib.Path) -> bool:
    if not baseline_path.exists():
        baseline_path.write_text(json.dumps(current, indent=2))
        return True
    baseline = json.loads(baseline_path.read_text())
    base = {r["suite"]: r["pass_at_k"] for r in baseline["suites"]}
    return all(r["pass_at_k"] >= base.get(r["suite"], 0.0) - 1e-9 for r in current["suites"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suites", nargs="+", default=["verilogeval", "rtllm", "cvdp"])
    ap.add_argument("--gate", type=pathlib.Path, default=OUT / "baseline.json")
    args = ap.parse_args()
    current = report(args.suites)
    (OUT / "latest.json").write_text(json.dumps(current, indent=2))
    lines = ["| suite | tasks | pass@k | zero-pass |", "|---|---|---|---|"]
    lines += [
        f"| {r['suite']} | {r['tasks']} | {r['pass_at_k']:.3f} | {r['zero_pass_tasks']} |"
        for r in current["suites"]
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    ok = gate(current, args.gate)
    print("gate:", "PASS" if ok else "REGRESSION")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
