"""HTTP client for the sandbox service; the only way training/eval touch EDA tools."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import httpx


@dataclass
class CompileResult:
    ok: bool
    log: str = ""
    simulator: str = ""
    parse_ok: bool = True
    parse_errors: int = 0
    elab_ok: bool = True
    elab_errors: int = 0
    compile_errors: int = 0


@dataclass
class SimResult:
    passed: bool
    tests: int = 0
    failures: int = 0
    walltime_s: float = 0.0
    log: str = ""
    simulator: str = ""
    semantic_mode: str = ""
    coverage: dict | None = None


@dataclass
class PPAResult:
    area: float = 0.0
    wns_ns: float = 0.0
    power_mw: float = 0.0
    activity_mode: str = "static"
    log: str = ""


@dataclass
class Sandbox:
    base_url: str = field(
        default_factory=lambda: os.environ.get("SANDBOX_URL", "http://localhost:8080")
    )
    timeout_s: float = 120.0

    def _post(self, path: str, payload: dict) -> dict:
        r = httpx.post(f"{self.base_url}{path}", json=payload, timeout=self.timeout_s)
        r.raise_for_status()
        return r.json()

    def compile(self, sources: dict[str, str], top: str = "dut") -> CompileResult:
        d = self._post("/compile", {"sources": sources, "top": top})
        return CompileResult(**d)

    def sim(
        self,
        sources: dict[str, str],
        top: str = "dut",
        simulator: str = "icarus",
        coverage: bool = False,
    ) -> SimResult:
        d = self._post(
            "/sim",
            {"sources": sources, "top": top, "simulator": simulator, "coverage": coverage},
        )
        return SimResult(**d)

    def ppa(
        self,
        sources: dict[str, str],
        top: str = "dut",
        clock_ns: float = 10.0,
        liberty: str = "nangate45",
        activity: str | None = None,
    ) -> PPAResult:
        d = self._post(
            "/ppa",
            {
                "sources": sources,
                "top": top,
                "clock_ns": clock_ns,
                "liberty": liberty,
                "activity": activity,
            },
        )
        return PPAResult(**d)
