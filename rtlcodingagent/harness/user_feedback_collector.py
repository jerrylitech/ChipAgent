"""Collect, verify and export user feedback from the local dashboard.

The dashboard posts bilingual feedback to ``POST /feedback``. Records land in a
JSONL store, operators verify or reject them with the CLI, and verified records
with consent are exported as augmentation candidates. Audio is never collected.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import secrets
import threading
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

PROJECT = "rtl-coding-agent"
MAX_BODY_BYTES = 64 * 1024
MAX_TEXT_FIELDS = {
    "summary": 240,
    "details": 4000,
    "expected": 1000,
    "trace_ref": 240,
    "task_id": 160,
    "gate": 160,
    "flow": 160,
    "scenario": 160,
    "language": 32,
    "verification_note": 1000,
}
CATEGORIES = {"bug", "quality", "latency", "safety", "usability", "data", "other"}
SEVERITIES = {"low", "medium", "high", "critical"}
STAGES = {"data", "model", "training", "inference", "harness", "eval", "safety", "ops"}
STATUSES = {"submitted", "triaged", "verified", "rejected"}
REQUIRED_FIELDS = ("category", "severity", "stage", "summary", "details")
WRITE_LOCK = threading.Lock()


class FeedbackValidationError(ValueError):
    """Raised when a feedback payload does not match the public contract."""


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _clean_text(value: Any, field: str, limit: int, required: bool = False) -> str:
    if value is None:
        text = ""
    elif isinstance(value, str):
        text = value.strip()
    else:
        raise FeedbackValidationError(f"{field} must be a string")
    if required and not text:
        raise FeedbackValidationError(f"{field} is required")
    if len(text) > limit:
        raise FeedbackValidationError(f"{field} exceeds {limit} characters")
    return text


def validate_feedback(payload: Any) -> dict[str, Any]:
    """Validate an incoming payload and return the stored record shape."""
    if not isinstance(payload, dict):
        raise FeedbackValidationError("payload must be a JSON object")
    record: dict[str, Any] = {
        "feedback_id": _clean_text(payload.get("feedback_id"), "feedback_id", 80)
        or f"fb-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(4)}",
        "submitted_at": _clean_text(payload.get("submitted_at"), "submitted_at", 40) or _now(),
        "project": PROJECT,
        "source": _clean_text(payload.get("source"), "source", 40) or "dashboard",
        "category": _clean_text(payload.get("category"), "category", 24),
        "severity": _clean_text(payload.get("severity"), "severity", 24).lower(),
        "stage": _clean_text(payload.get("stage"), "stage", 24).lower(),
        "summary": _clean_text(
            payload.get("summary"), "summary", MAX_TEXT_FIELDS["summary"], required=True
        ),
        "details": _clean_text(
            payload.get("details"), "details", MAX_TEXT_FIELDS["details"], required=True
        ),
        "include_in_augmentation": bool(payload.get("include_in_augmentation", False)),
        "status": _clean_text(payload.get("status"), "status", 24).lower() or "submitted",
        "verification_note": _clean_text(
            payload.get("verification_note"),
            "verification_note",
            MAX_TEXT_FIELDS["verification_note"],
        ),
        "augmentation_candidate": False,
    }
    for field in ("expected", "trace_ref", "task_id", "gate", "flow", "scenario", "language"):
        record[field] = _clean_text(payload.get(field), field, MAX_TEXT_FIELDS[field])
    if record["category"] not in CATEGORIES:
        raise FeedbackValidationError(f"category must be one of {sorted(CATEGORIES)}")
    if record["severity"] not in SEVERITIES:
        raise FeedbackValidationError(f"severity must be one of {sorted(SEVERITIES)}")
    if record["stage"] not in STAGES:
        raise FeedbackValidationError(f"stage must be one of {sorted(STAGES)}")
    if record["status"] not in STATUSES:
        raise FeedbackValidationError(f"status must be one of {sorted(STATUSES)}")
    return record


def load_feedback(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def append_feedback(path: pathlib.Path, payload: Any) -> tuple[dict[str, Any], bool]:
    """Append a validated record; return (record, created). Duplicate ids are idempotent."""
    record = validate_feedback(payload)
    with WRITE_LOCK:
        existing = load_feedback(path)
        for current in existing:
            if current.get("feedback_id") == record["feedback_id"]:
                return current, False
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record, True


def update_feedback_status(
    path: pathlib.Path,
    feedback_id: str,
    status: str,
    note: str = "",
) -> dict[str, Any]:
    """Set verification status and rewrite the JSONL store atomically."""
    if status not in STATUSES:
        raise FeedbackValidationError(f"status must be one of {sorted(STATUSES)}")
    clean_note = _clean_text(note, "verification_note", MAX_TEXT_FIELDS["verification_note"])
    with WRITE_LOCK:
        records = load_feedback(path)
        updated = None
        for record in records:
            if record.get("feedback_id") != feedback_id:
                continue
            record["status"] = status
            record["verification_note"] = clean_note
            record["verified_at"] = _now() if status == "verified" else ""
            record["augmentation_candidate"] = bool(
                status == "verified" and record.get("include_in_augmentation")
            )
            updated = record
            break
        if updated is None:
            raise KeyError(f"feedback_id not found: {feedback_id}")
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
            encoding="utf-8",
        )
        temp.replace(path)
    return updated


def feedback_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_status = {status: 0 for status in sorted(STATUSES)}
    by_stage = {stage: 0 for stage in sorted(STAGES)}
    for record in records:
        by_status[record.get("status", "submitted")] = (
            by_status.get(record.get("status", "submitted"), 0) + 1
        )
        by_stage[record.get("stage", "")] = by_stage.get(record.get("stage", ""), 0) + 1
    return {
        "project": PROJECT,
        "total": len(records),
        "by_status": by_status,
        "by_stage": by_stage,
        "augmentation_candidates": sum(
            1 for record in records if record.get("augmentation_candidate")
        ),
    }


def export_augmentation_candidates(
    store_path: pathlib.Path,
    export_path: pathlib.Path,
) -> list[dict[str, Any]]:
    """Export verified, consented feedback for data augmentation and regression work."""
    candidates = [
        record
        for record in load_feedback(store_path)
        if record.get("status") == "verified"
        and record.get("include_in_augmentation")
        and record.get("augmentation_candidate")
    ]
    export_path.parent.mkdir(parents=True, exist_ok=True)
    export_path.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in candidates),
        encoding="utf-8",
    )
    return candidates


class _FeedbackHandler(BaseHTTPRequestHandler):
    store_path: pathlib.Path = pathlib.Path("user-feedback.jsonl")
    server_version = "UserFeedbackCollector/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, body: dict[str, Any]) -> None:
        encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(encoded)

    def do_OPTIONS(self) -> None:
        self._send_json(HTTPStatus.NO_CONTENT, {})

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/healthz":
            self._send_json(HTTPStatus.OK, {"status": "ok", "project": PROJECT})
            return
        if path == "/feedback/summary":
            self._send_json(
                HTTPStatus.OK,
                feedback_summary(load_feedback(self.store_path)),
            )
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path.split("?", 1)[0] != "/feedback":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid Content-Length"})
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "invalid body size"})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            record, created = append_feedback(self.store_path, payload)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid JSON"})
            return
        except FeedbackValidationError as error:
            self._send_json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(error)})
            return
        self._send_json(
            HTTPStatus.CREATED if created else HTTPStatus.OK,
            {"ok": True, "created": created, "feedback_id": record["feedback_id"]},
        )


def make_feedback_server(store_path: pathlib.Path, host: str, port: int) -> ThreadingHTTPServer:
    handler = type(
        "BoundFeedbackHandler",
        (_FeedbackHandler,),
        {"store_path": pathlib.Path(store_path)},
    )
    return ThreadingHTTPServer((host, port), handler)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--store", type=pathlib.Path, default=pathlib.Path("artifacts/user-feedback.jsonl")
    )
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="start the feedback HTTP collector")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8787)

    status = sub.add_parser("status", help="verify or triage one feedback record")
    status.add_argument("--id", required=True, dest="feedback_id")
    status.add_argument("--status", required=True, choices=sorted(STATUSES))
    status.add_argument("--note", default="")

    summary = sub.add_parser("summary", help="print counts by status and stage")
    _ = summary

    export = sub.add_parser("export", help="write verified augmentation candidates")
    export.add_argument(
        "--out", type=pathlib.Path, default=pathlib.Path("artifacts/feedback-augmentation.jsonl")
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "serve":
        server = make_feedback_server(args.store, args.host, args.port)
        print(f"feedback collector: http://{args.host}:{args.port} -> {args.store}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0
    if args.command == "status":
        try:
            record = update_feedback_status(args.store, args.feedback_id, args.status, args.note)
        except (FeedbackValidationError, KeyError) as error:
            print(f"error: {error}")
            return 2
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return 0
    if args.command == "summary":
        print(json.dumps(feedback_summary(load_feedback(args.store)), ensure_ascii=False, indent=2))
        return 0
    if args.command == "export":
        rows = export_augmentation_candidates(args.store, args.out)
        print(f"exported {len(rows)} augmentation candidates -> {args.out}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
