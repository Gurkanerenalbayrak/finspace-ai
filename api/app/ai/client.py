from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

import anthropic
from anthropic.types import MessageParam, TextBlock, ToolUseBlock
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.guardrails import build_system_prompt, sanitize_user_input
from app.ai.tools import TOOL_DEFINITIONS, ToolError, execute_tool
from app.config import Settings
from app.observability.metrics import (
    AI_CALLS_TOTAL,
    AI_REQUEST_DURATION,
    AI_TOKENS_TOTAL,
    AI_TOOL_CALLS_TOTAL,
)


@dataclass
class ChatResult:
    answer: str
    tools_used: list[dict[str, Any]]
    input_tokens: int
    output_tokens: int
    model: str


@dataclass
class VarianceSummaryResult:
    summary: str
    actuals: list[dict[str, Any]] = field(default_factory=list)
    forecast: list[dict[str, Any]] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0


_MAX_ITERATIONS = 5


class ClaudeClient:
    def __init__(self, settings: Settings) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.haiku = settings.anthropic_model_haiku
        self.sonnet = settings.anthropic_model_sonnet
        self.max_tokens = settings.anthropic_max_tokens

    async def run_chat(
        self,
        session: AsyncSession,
        org_id: UUID,
        org_currency: str,
        user_message: str,
        history: list[dict[str, Any]],
    ) -> ChatResult:
        safe_message = sanitize_user_input(user_message)
        messages: list[MessageParam] = [
            *history,  # type: ignore[list-item]
            {"role": "user", "content": safe_message},
        ]
        tools_used: list[dict[str, Any]] = []
        total_in = total_out = 0

        for _ in range(_MAX_ITERATIONS):
            t0 = time.perf_counter()
            response = await self._client.messages.create(
                model=self.sonnet,
                max_tokens=self.max_tokens,
                system=build_system_prompt(org_id, org_currency),
                messages=messages,
                tools=TOOL_DEFINITIONS,  # type: ignore[arg-type]  # dicts match ToolParam shape
            )
            AI_REQUEST_DURATION.labels(model=self.sonnet).observe(time.perf_counter() - t0)

            total_in += response.usage.input_tokens
            total_out += response.usage.output_tokens

            if response.stop_reason == "end_turn":
                text_answer = next(
                    (b.text for b in response.content if isinstance(b, TextBlock)), ""
                )
                AI_CALLS_TOTAL.labels(model=self.sonnet, status="success").inc()
                AI_TOKENS_TOTAL.labels(model=self.sonnet, direction="input").inc(total_in)
                AI_TOKENS_TOTAL.labels(model=self.sonnet, direction="output").inc(total_out)
                return ChatResult(
                    answer=text_answer,
                    tools_used=tools_used,
                    input_tokens=total_in,
                    output_tokens=total_out,
                    model=self.sonnet,
                )

            if response.stop_reason == "tool_use":
                tool_results: list[dict[str, Any]] = []
                assistant_content: list[dict[str, Any]] = []

                for block in response.content:
                    if isinstance(block, TextBlock):
                        assistant_content.append({"type": "text", "text": block.text})
                    elif isinstance(block, ToolUseBlock):
                        assistant_content.append(
                            {
                                "type": "tool_use",
                                "id": block.id,
                                "name": block.name,
                                "input": block.input,
                            }
                        )
                        try:
                            result = await execute_tool(
                                session, org_id, block.name, dict(block.input)
                            )
                            tools_used.append({"name": block.name, "input": dict(block.input)})
                            AI_TOOL_CALLS_TOTAL.labels(tool_name=block.name, status="success").inc()
                            content_str = json.dumps(result, default=str)
                        except ToolError as exc:
                            AI_TOOL_CALLS_TOTAL.labels(tool_name=block.name, status="error").inc()
                            content_str = json.dumps({"error": str(exc)})

                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": content_str,
                            }
                        )

                messages.append({"role": "assistant", "content": assistant_content})  # type: ignore[typeddict-item]
                messages.append({"role": "user", "content": tool_results})  # type: ignore[typeddict-item]

        AI_CALLS_TOTAL.labels(model=self.sonnet, status="max_iter").inc()
        return ChatResult(
            answer="Yeterli veri bulunamadı. Lütfen daha spesifik bir soru sorun.",
            tools_used=tools_used,
            input_tokens=total_in,
            output_tokens=total_out,
            model=self.sonnet,
        )

    async def generate_variance_summary(
        self,
        session: AsyncSession,
        org_id: UUID,
        currency: str,
    ) -> VarianceSummaryResult:
        from app.ai.tools import get_cash_position, get_forecast

        actuals_daily = await get_cash_position(session, org_id, currency=currency, days=28)
        forecast_weeks = await get_forecast(session, org_id, weeks=4, currency=currency)

        weekly_actuals = _aggregate_weekly(actuals_daily)

        prompt = _build_variance_prompt(weekly_actuals, forecast_weeks, currency)

        t0 = time.perf_counter()
        response = await self._client.messages.create(
            model=self.haiku,
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        AI_REQUEST_DURATION.labels(model=self.haiku).observe(time.perf_counter() - t0)
        AI_CALLS_TOTAL.labels(model=self.haiku, status="success").inc()

        in_tok = response.usage.input_tokens
        out_tok = response.usage.output_tokens
        AI_TOKENS_TOTAL.labels(model=self.haiku, direction="input").inc(in_tok)
        AI_TOKENS_TOTAL.labels(model=self.haiku, direction="output").inc(out_tok)

        summary_text = next((b.text for b in response.content if isinstance(b, TextBlock)), "")
        return VarianceSummaryResult(
            summary=summary_text,
            actuals=weekly_actuals,
            forecast=forecast_weeks,
            input_tokens=in_tok,
            output_tokens=out_tok,
        )


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _aggregate_weekly(daily: list[dict[str, Any]]) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = {}
    for row in daily:
        d = date.fromisoformat(row["date"])
        week_key = str(_monday(d))
        if week_key not in buckets:
            buckets[week_key] = {
                "week_start": week_key,
                "inflows": Decimal("0"),
                "outflows": Decimal("0"),
                "net": Decimal("0"),
            }
        buckets[week_key]["inflows"] += Decimal(row["inflows"])
        buckets[week_key]["outflows"] += Decimal(row["outflows"])
        buckets[week_key]["net"] += Decimal(row["net"])

    return [
        {
            "week_start": v["week_start"],
            "inflows": str(v["inflows"]),
            "outflows": str(v["outflows"]),
            "net": str(v["net"]),
        }
        for v in sorted(buckets.values(), key=lambda x: x["week_start"])
    ]


def _build_variance_prompt(
    actuals: list[dict[str, Any]],
    forecast: list[dict[str, Any]],
    currency: str,
) -> str:
    actual_rows = "\n".join(
        f"  {a['week_start']}: giriş={a['inflows']}, çıkış={a['outflows']}, net={a['net']}"
        for a in actuals[-4:]
    )
    fc_rows = "\n".join(
        f"  {f['week_start']}: baz_net={f['base_net']}, kapanış={f['base_closing']}"
        for f in forecast
    )

    intro = (
        "Sen bir CFO asistanısın. Aşağıdaki nakit akış verilerini"
        " analiz et ve kısa (3-5 cümle) Türkçe yorum yaz."
    )
    return (
        f"{intro}\n\n"
        f"## Son 4 Hafta Gerçekleşen ({currency})\n"
        f"{actual_rows or '  Veri yok'}\n\n"
        f"## Önümüzdeki 4 Hafta Projeksiyon ({currency} - Baz Senaryo)\n"
        f"{fc_rows or '  Veri yok'}\n\n"
        "Yorumun şunları kapsamalı:\n"
        "- Genel nakit akışı trendi\n"
        "- Dikkat çeken değişimler\n"
        "- Önümüzdeki dönemin en önemli riski veya fırsatı\n\n"
        "Yanıtı yalnızca Türkçe metin olarak ver, başlık veya madde işareti kullanma."
    )
