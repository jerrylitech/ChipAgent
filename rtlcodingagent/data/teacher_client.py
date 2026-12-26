"""OpenAI-compatible teacher client shared by the data stages."""

from __future__ import annotations

import json
import os

from openai import OpenAI


def teacher_client() -> OpenAI:
    return OpenAI(
        base_url=os.environ.get("TEACHER_BASE_URL", "http://localhost:8000/v1"),
        api_key=os.environ.get("TEACHER_API_KEY", "local"),
    )


def teacher_extra_body() -> dict:
    """Extra JSON body sent with every teacher call (TEACHER_EXTRA_BODY).

    DeepSeek-style APIs enable thinking mode by default; the reasoning tokens consume
    the output budget and may leave `content` empty. Set
    `TEACHER_EXTRA_BODY='{"thinking":{"type":"disabled"}}'` for those endpoints. Surrounding
    single quotes are stripped so the same line works under `make include .env` and `source`.
    """
    raw = os.environ.get("TEACHER_EXTRA_BODY", "").strip().strip("'")
    return json.loads(raw) if raw else {}
