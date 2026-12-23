"""Funnel counters: the single source of truth for published data volumes."""

from __future__ import annotations

import pathlib
import time

import duckdb

DB = pathlib.Path("artifacts/funnel_counters.duckdb")


def _con() -> duckdb.DuckDBPyConnection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB))
    con.execute(
        "CREATE TABLE IF NOT EXISTS funnel ("
        "ts DOUBLE, stage VARCHAR, kept BIGINT, dropped BIGINT, tokens BIGINT, note VARCHAR)"
    )
    return con


def record(
    stage: str, kept: int, dropped: int = 0, tokens: int | None = None, note: str = ""
) -> None:
    con = _con()
    con.execute(
        "INSERT INTO funnel VALUES (?, ?, ?, ?, ?, ?)",
        [time.time(), stage, kept, dropped, tokens, note],
    )
    con.close()


def frame():
    con = _con()
    df = con.execute("SELECT * FROM funnel ORDER BY ts").df()
    con.close()
    return df
