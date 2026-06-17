from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    tools_used: list[str]
    input_tokens: int
    output_tokens: int


class VarianceSummaryResponse(BaseModel):
    summary: str
    actuals: list[dict[str, Any]]
    forecast: list[dict[str, Any]]
    currency: str
    cached: bool = False
