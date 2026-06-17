from __future__ import annotations

import smtplib
import ssl
from datetime import UTC, datetime, timedelta
from email.mime.text import MIMEText
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.alert import Alert
from app.models.anomaly import Anomaly
from app.models.enums import AlertStatus
from app.models.org_alert_config import OrgAlertConfig


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _build_alert_payload(anomaly: Anomaly) -> dict[str, Any]:
    return {
        "text": (f"[{anomaly.severity.value.upper()}] {anomaly.rule_code}: {anomaly.explanation}"),
        "rule_code": anomaly.rule_code,
        "severity": anomaly.severity.value,
        "explanation": anomaly.explanation,
        "anomaly_id": str(anomaly.id),
        "created_at": anomaly.created_at.isoformat(),
    }


async def _dispatch_slack(webhook_url: str, payload: dict[str, Any]) -> bool:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(webhook_url, json=payload)
            return r.status_code == 200
    except Exception:
        return False


async def _dispatch_webhook(url: str, payload: dict[str, Any]) -> bool:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(url, json=payload)
            return r.status_code < 400
    except Exception:
        return False


def _dispatch_email_sync(to: str, subject: str, body: str) -> bool:
    if not settings.smtp_host:
        return False
    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from
        msg["To"] = to
        ctx = ssl.create_default_context()
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.starttls(context=ctx)
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.sendmail(settings.smtp_from, [to], msg.as_string())
        return True
    except Exception:
        return False


async def _is_throttled(
    session: AsyncSession,
    org_id: UUID,
    rule_code: str,
    channel: str,
    throttle_minutes: int,
) -> bool:
    cutoff = _now() - timedelta(minutes=throttle_minutes)
    q = (
        select(Alert)
        .join(Anomaly, Alert.anomaly_id == Anomaly.id)
        .where(
            Alert.org_id == org_id,
            Alert.channel == channel,
            Anomaly.rule_code == rule_code,
            Alert.created_at >= cutoff,
        )
        .limit(1)
    )
    result = await session.execute(q)
    return result.scalar_one_or_none() is not None


async def dispatch_alert(
    session: AsyncSession,
    org_id: UUID,
    anomaly: Anomaly,
    config: OrgAlertConfig,
) -> list[Alert]:
    """Check throttle, dispatch to configured channels, add Alert rows to session.

    Caller is responsible for committing the session.
    """
    payload = _build_alert_payload(anomaly)
    alerts_created: list[Alert] = []

    channels: list[tuple[str, str]] = []
    if config.slack_webhook_url:
        channels.append(("slack", config.slack_webhook_url))
    if config.generic_webhook_url:
        channels.append(("webhook", config.generic_webhook_url))
    if config.email_to:
        channels.append(("email", config.email_to))

    for channel, url in channels:
        throttled = await _is_throttled(
            session, org_id, anomaly.rule_code, channel, config.throttle_minutes
        )
        if throttled:
            continue

        sent = False
        if channel == "slack":
            sent = await _dispatch_slack(url, payload)
        elif channel == "webhook":
            sent = await _dispatch_webhook(url, payload)
        elif channel == "email":
            subject = f"[Finspace Alert] {anomaly.rule_code}"
            sent = _dispatch_email_sync(url, subject, payload["text"])

        alert = Alert(
            org_id=org_id,
            anomaly_id=anomaly.id,
            channel=channel,
            status=AlertStatus.OPEN,
            sent_at=_now() if sent else None,
        )
        session.add(alert)
        alerts_created.append(alert)

    if alerts_created:
        await session.flush()
        for a in alerts_created:
            await session.refresh(a)

    return alerts_created
