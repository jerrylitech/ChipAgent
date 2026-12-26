"""Sandbox service: compile / sim / ppa behind one contract, instrumented with OTel+Prometheus."""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import time
import uuid

from fastapi import FastAPI
from prometheus_client import Counter, Histogram, start_http_server
from pydantic import BaseModel

from rtlcodingagent.sandbox.sim_result_parser import sim_outcome
from rtlcodingagent.sandbox.verilator_coverage import parse_verilator_coverage
from rtlcodingagent.telemetry.opentelemetry_tracing import setup

setup("sandbox")
start_http_server(9100)
app = FastAPI(title="rtlcodingagent sandbox")

SIM_WALLTIME = Histogram("sandbox_sim_walltime_seconds", "sim walltime", ["simulator"])
SIM_TIMEOUTS = Counter("sandbox_timeouts_total", "timed out runs", ["stage"])
GATE_PASS = Counter("sandbox_gate_pass_total", "gate passes", ["gate"])
PPA_DIR = pathlib.Path(os.environ.get("SANDBOX_PDK_DIR", "/opt/pdk"))
MAKEFILE_TEMPLATE = pathlib.Path(__file__).with_name("Makefile.cocotb")


class CompileReq(BaseModel):
    sources: dict[str, str]
    top: str = "dut"


class SimReq(CompileReq):
    simulator: str = "icarus"
    timeout_s: float = 60.0
    coverage: bool = False


class PPAReq(CompileReq):
    clock_ns: float = 10.0
    liberty: str = "nangate45"
    activity: str | None = None


def _workdir(sources: dict[str, str]) -> pathlib.Path:
    wd = pathlib.Path(tempfile.mkdtemp(prefix=f"sbx-{uuid.uuid4().hex[:8]}-"))
    for name, content in sources.items():
        (wd / name).write_text(content)
    return wd


def _hdl(sources: dict[str, str]) -> list[str]:
    return [k for k in sources if k.endswith((".v", ".sv", ".vh"))]


def _last_float(line: str) -> float | None:
    for tok in reversed(line.split()):
        if tok.endswith("%"):
            continue
        try:
            return float(tok)
        except ValueError:
            continue
    return None


def _violated_slack(line: str) -> float | None:
    m = re.search(r"(-?\d+(?:\.\d+)?)\s+slack\s+\(VIOLATED\)", line)
    return float(m.group(1)) if m else None


def _run(cmd: list[str], cwd: pathlib.Path, timeout: float) -> tuple[int, str]:
    try:
        p = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False
        )
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        SIM_TIMEOUTS.labels(stage=cmd[0]).inc()
        return 124, "timeout"


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}


@app.post("/compile")
def compile_(req: CompileReq) -> dict:
    wd = _workdir(req.sources)
    hdl = _hdl(req.sources)
    try:
        rc, log = _run(["iverilog", "-g2012", "-o", "dut.vvp", *hdl], wd, 30)
        _rc2, log2 = _run(["verilator", "--lint-only", "--top-module", req.top, *hdl], wd, 30)
        parse_errors = log.count("syntax error")
        compile_errors = log.count("error:")
        elab_errors = log2.count("%Error")
        if rc == 0:
            GATE_PASS.labels(gate="compile").inc()
        if rc == 0 and elab_errors == 0:
            GATE_PASS.labels(gate="syntax").inc()
        return {
            "ok": rc == 0,
            "log": (log + log2)[-4000:],
            "simulator": "icarus",
            "parse_ok": parse_errors == 0,
            "parse_errors": parse_errors,
            "elab_ok": elab_errors == 0,
            "elab_errors": elab_errors,
            "compile_errors": compile_errors,
        }
    finally:
        shutil.rmtree(wd, ignore_errors=True)


@app.post("/sim")
def sim(req: SimReq) -> dict:
    wd = _workdir(req.sources)
    shutil.copy(MAKEFILE_TEMPLATE, wd / "Makefile")
    cov_file = wd / "coverage.dat"
    cov_args: list[str] = []
    if req.coverage and req.simulator == "verilator":
        cov_args = ["EXTRA_ARGS=--coverage", f"SIM_ARGS=+verilator+coverage+file+{cov_file.name}"]
    t0 = time.time()
    try:
        rc, log = _run(
            [
                "make",
                "-f",
                "Makefile",
                f"SIM={req.simulator}",
                f"TOPLEVEL={req.top}",
                f"MODULE={pathlib.Path(next(k for k in req.sources if k.startswith('test'))).stem}",
                f"VERILOG_SOURCES={' '.join(_hdl(req.sources))}",
                *cov_args,
            ],
            wd,
            req.timeout_s,
        )
        wall = time.time() - t0
        SIM_WALLTIME.labels(simulator=req.simulator).observe(wall)
        passed, tests, failures = sim_outcome(rc, log)
        if passed:
            GATE_PASS.labels(gate="sim").inc()
        coverage = parse_verilator_coverage(cov_file) if cov_args else None
        return {
            "passed": passed,
            "tests": tests,
            "failures": failures,
            "walltime_s": wall,
            "log": log[-4000:],
            "simulator": req.simulator,
            "semantic_mode": "4-state" if req.simulator == "icarus" else "2-state",
            "coverage": coverage,
        }
    finally:
        shutil.rmtree(wd, ignore_errors=True)


@app.post("/ppa")
def ppa(req: PPAReq) -> dict:
    wd = _workdir(req.sources)
    lib = PPA_DIR / req.liberty / "typical.lib"
    try:
        rc, log = _run(
            [
                "yosys",
                "-p",
                (
                    f"read_verilog {' '.join(_hdl(req.sources))}; synth -top {req.top}; "
                    f"dfflibmap -liberty {lib}; abc -liberty {lib}; stat -liberty {lib}; "
                    f"write_verilog netlist.v"
                ),
            ],
            wd,
            120,
        )
        area = 0.0
        for line in log.splitlines():
            if "Chip area for module" in line:
                area = float(line.split(":")[-1].strip())
        sdc = wd / "c.sdc"
        sdc.write_text(f"create_clock -name clk -period {req.clock_ns} [get_ports clk]\n")
        sta_tcl = wd / "sta.tcl"
        activity_cmd = f"read_saif {req.activity}" if req.activity else ""
        sta_tcl.write_text(
            f"read_liberty {lib}\nread_verilog netlist.v\nlink_design {req.top}\n"
            f"read_sdc c.sdc\n{activity_cmd}\nreport_checks\nreport_power\n"
        )
        rc2, log2 = _run(["sta", "-exit", "sta.tcl"], wd, 120)
        wns = power = 0.0
        for line in log2.splitlines():
            slack = _violated_slack(line)
            if slack is not None:
                wns = slack
            if line.strip().startswith("Total") and "Power" not in line:
                total = _last_float(line)
                # sta report_power prints watts; the PPA contract is mW.
                if total is not None:
                    power = total * 1000.0
        if rc == 0 and rc2 == 0:
            GATE_PASS.labels(gate="ppa").inc()
        return {
            "area": area,
            "wns_ns": wns,
            "power_mw": power,
            "activity_mode": "saif" if req.activity else "static",
            "log": (log + log2)[-4000:],
        }
    finally:
        shutil.rmtree(wd, ignore_errors=True)
