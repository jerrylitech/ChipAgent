"""Kanban: data funnel, eval leaderboard, bad-case mining. Reads only published event stores."""

from __future__ import annotations

import pathlib

import duckdb
import streamlit as st

from rtlcodingagent.data import funnel_counters

st.set_page_config(page_title="rtlcodingagent kanban", layout="wide")
st.title("rtlcodingagent kanban")

tab_funnel, tab_eval, tab_bad = st.tabs(["Data funnel", "Eval leaderboard", "Bad cases"])

with tab_funnel:
    df = funnel_counters.frame()
    if df.empty:
        st.info("No pipeline runs recorded yet.")
    else:
        latest = df.groupby("stage", as_index=False).last()
        st.bar_chart(latest, x="stage", y="kept")
        st.dataframe(latest[["stage", "kept", "dropped", "tokens", "note"]])
        st.caption(
            "Units: kept/dropped in samples, tokens in training tokens. "
            "See docs/scale-and-units.md for the units doctrine."
        )

with tab_eval:
    p = pathlib.Path("artifacts/eval/latest.json")
    if p.exists():
        import json

        st.json(json.loads(p.read_text()))
        st.markdown(pathlib.Path("artifacts/eval/report.md").read_text())
    else:
        st.info("Run `make eval` to populate the leaderboard.")

with tab_bad:
    traces = pathlib.Path("artifacts/traces")
    if list(traces.glob("*.parquet")):
        con = duckdb.connect()
        st.dataframe(
            con.execute(
                "SELECT gate, count(*) AS n, avg(reward) AS mean_reward "
                f"FROM read_parquet('{traces}/*.parquet') WHERE gate NOT IN ('sim_pass', 'ppa') "
                "GROUP BY gate ORDER BY n DESC"
            ).df()
        )
        st.caption(
            "Each cluster becomes an issue; accepted issues add a data rule and a regression test."
        )
    else:
        st.info("No traces yet.")

st.sidebar.markdown(
    "[Grafana telemetry](http://localhost:3000) · [Prometheus](http://localhost:9090)"
)
