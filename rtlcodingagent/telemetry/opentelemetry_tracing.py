"""Shared OTel + Prometheus instrumentation and the Parquet trace store."""

from __future__ import annotations

import json
import os
import pathlib
import time
import uuid

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

TRACES = pathlib.Path("artifacts/traces")
_BUFFER: list[dict] = []


def setup(service: str) -> trace.Tracer:
    provider = TracerProvider(resource=Resource.create({"service.name": service}))
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces"))
    )
    trace.set_tracer_provider(provider)
    return trace.get_tracer(service)


def record_span(name: str, attributes: dict, reward: float | None = None, gate: str = "") -> None:
    _BUFFER.append(
        {
            "span_id": uuid.uuid4().hex,
            "ts": time.time(),
            "name": name,
            "attributes": json.dumps(attributes),
            "reward": reward,
            "gate": gate,
        }
    )
    if len(_BUFFER) >= 256:
        flush()


def flush() -> None:
    if not _BUFFER:
        return
    import pyarrow as pa
    import pyarrow.parquet as pq

    TRACES.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(_BUFFER), TRACES / f"{uuid.uuid4().hex}.parquet")
    _BUFFER.clear()
