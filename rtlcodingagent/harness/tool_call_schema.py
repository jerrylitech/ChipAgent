"""Standardized tool-call / return contract shared by agents, harness and sandboxes."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    id: str
    name: Literal["compile", "sim", "ppa", "lint"]
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolReturn(BaseModel):
    id: str
    name: str
    status: Literal["ok", "error"]
    content: str = ""
    metrics: dict[str, Any] = Field(default_factory=dict)
    semantic_mode: str = ""


class EpisodeTrace(BaseModel):
    task_id: str
    turns: list[dict[str, Any]] = Field(default_factory=list)
    final_rtl: str = ""
    final_reasoning: str = ""
    reward: float | None = None
    gate: str = ""


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "compile",
            "description": "Compile RTL sources",
            "parameters": {
                "type": "object",
                "properties": {"sources": {"type": "object"}, "top": {"type": "string"}},
                "required": ["sources"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sim",
            "description": "Run cocotb testbench",
            "parameters": {
                "type": "object",
                "properties": {
                    "sources": {"type": "object"},
                    "top": {"type": "string"},
                    "simulator": {"type": "string"},
                },
                "required": ["sources"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ppa",
            "description": "Synthesis + STA + power",
            "parameters": {
                "type": "object",
                "properties": {
                    "sources": {"type": "object"},
                    "top": {"type": "string"},
                    "clock_ns": {"type": "number"},
                    "liberty": {"type": "string"},
                },
                "required": ["sources"],
            },
        },
    },
]
