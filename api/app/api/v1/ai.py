from __future__ import annotations

import json
from typing import Any
from uuid import UUID, uuid4

import redis
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import ClaudeClient
from app.config import settings
from app.core import audit
from app.core.deps import get_claude_client, get_current_org_id
from app.core.rbac import require_role
from app.db.session import get_db
from app.models import User
from app.models.enums import UserRole
from app.models.organization import Organization
from app.schemas.ai import ChatRequest, ChatResponse, VarianceSummaryResponse

router = APIRouter(prefix="/ai", tags=["ai"])

_HISTORY_TTL = 86400  # 24h
_HISTORY_MAX = 20  # mesaj sayısı (10 tur)
_VARIANCE_CACHE_TTL = 3600  # 1h


def _redis() -> Any:
    return redis.from_url(settings.redis_url)  # type: ignore[no-untyped-call]


def _history_key(org_id: UUID, user_id: UUID, session_id: str) -> str:
    return f"ai:history:{org_id}:{user_id}:{session_id}"


def _load_history(org_id: UUID, user_id: UUID, session_id: str) -> list[dict[str, Any]]:
    r = _redis()
    raw = r.get(_history_key(org_id, user_id, session_id))
    if not raw:
        return []
    return json.loads(raw)  # type: ignore[no-any-return]


def _save_history(
    org_id: UUID,
    user_id: UUID,
    session_id: str,
    history: list[dict[str, Any]],
    user_msg: str,
    assistant_msg: str,
) -> None:
    history.append({"role": "user", "content": user_msg})
    history.append({"role": "assistant", "content": assistant_msg})
    trimmed = history[-_HISTORY_MAX:]
    r = _redis()
    r.set(
        _history_key(org_id, user_id, session_id),
        json.dumps(trimmed),
        ex=_HISTORY_TTL,
    )


def _variance_cache_key(org_id: UUID, currency: str) -> str:
    return f"ai:variance:{org_id}:{currency}"


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.FINANCE)),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
    claude: ClaudeClient = Depends(get_claude_client),
) -> ChatResponse:
    if settings.anthropic_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI servisi yapılandırılmamış.",
        )

    org = await session.get(Organization, org_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Org bulunamadı.")

    session_id = body.session_id or str(uuid4())
    history = _load_history(org_id, current_user.id, session_id)

    result = await claude.run_chat(
        session,
        org_id,
        org.base_currency,
        body.message,
        history,
    )

    _save_history(org_id, current_user.id, session_id, history, body.message, result.answer)

    await audit.record(
        session,
        org_id=org_id,
        actor=current_user.email,
        action="ai.chat",
        entity="AIChat",
        payload={
            "question": body.message[:200],
            "session_id": session_id,
            "tools_used": [t["name"] for t in result.tools_used],
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "model": result.model,
        },
    )
    await session.commit()

    return ChatResponse(
        session_id=session_id,
        answer=result.answer,
        tools_used=[t["name"] for t in result.tools_used],
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
    )


@router.get("/variance-summary", response_model=VarianceSummaryResponse)
async def variance_summary(
    currency: str = Query("TRY"),
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.FINANCE)),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
    claude: ClaudeClient = Depends(get_claude_client),
) -> VarianceSummaryResponse:
    if settings.anthropic_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI servisi yapılandırılmamış.",
        )

    cache_key = _variance_cache_key(org_id, currency)
    r = _redis()
    cached_raw = r.get(cache_key)
    if cached_raw:
        data = json.loads(cached_raw)
        return VarianceSummaryResponse(**data, cached=True)

    result = await claude.generate_variance_summary(session, org_id, currency)

    await audit.record(
        session,
        org_id=org_id,
        actor=current_user.email,
        action="ai.variance_summary",
        entity="VarianceSummary",
        payload={
            "currency": currency,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
        },
    )
    await session.commit()

    response_data = VarianceSummaryResponse(
        summary=result.summary,
        actuals=result.actuals,
        forecast=result.forecast,
        currency=currency,
        cached=False,
    )
    r.set(cache_key, response_data.model_dump_json(), ex=_VARIANCE_CACHE_TTL)

    return response_data
