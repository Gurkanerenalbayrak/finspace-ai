"""Unit tests for core/alerting.py — no real HTTP or SMTP calls."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.alerting import _is_throttled, dispatch_alert
from app.models.alert import Alert
from app.models.anomaly import Anomaly
from app.models.enums import AlertStatus, AnomalySeverity
from app.models.org_alert_config import OrgAlertConfig
from app.models.organization import Organization


def _make_anomaly(org_id: object, rule_code: str = "LARGE_TRANSACTION") -> Anomaly:
    return Anomaly(
        org_id=org_id,
        rule_code=rule_code,
        severity=AnomalySeverity.HIGH,
        explanation="Test explanation",
    )


def _make_config(
    org_id: object,
    *,
    slack: str | None = None,
    webhook: str | None = None,
    email: str | None = None,
    throttle_minutes: int = 60,
    enabled: bool = True,
) -> OrgAlertConfig:
    cfg = OrgAlertConfig(
        org_id=org_id,
        enabled=enabled,
        throttle_minutes=throttle_minutes,
        slack_webhook_url=slack,
        generic_webhook_url=webhook,
        email_to=email,
    )
    return cfg


# ---------------------------------------------------------------------------
# _is_throttled
# ---------------------------------------------------------------------------


async def test_is_throttled_no_prior_alerts(db_session: AsyncSession, org: Organization) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    result = await _is_throttled(db_session, org.id, "LARGE_TRANSACTION", "slack", 60)
    assert result is False


async def test_is_throttled_recent_alert(db_session: AsyncSession, org: Organization) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    alert = Alert(
        org_id=org.id,
        anomaly_id=anomaly.id,
        channel="slack",
        status=AlertStatus.OPEN,
        sent_at=None,
    )
    db_session.add(alert)
    await db_session.commit()

    result = await _is_throttled(db_session, org.id, "LARGE_TRANSACTION", "slack", 60)
    assert result is True


async def test_is_throttled_different_channel_not_throttled(
    db_session: AsyncSession, org: Organization
) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    alert = Alert(
        org_id=org.id,
        anomaly_id=anomaly.id,
        channel="slack",
        status=AlertStatus.OPEN,
        sent_at=None,
    )
    db_session.add(alert)
    await db_session.commit()

    result = await _is_throttled(db_session, org.id, "LARGE_TRANSACTION", "email", 60)
    assert result is False


# ---------------------------------------------------------------------------
# dispatch_alert
# ---------------------------------------------------------------------------


async def test_dispatch_alert_no_channels_no_alerts(
    db_session: AsyncSession, org: Organization
) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    config = _make_config(org.id)  # no channels
    alerts = await dispatch_alert(db_session, org.id, anomaly, config)
    assert alerts == []


async def test_dispatch_alert_slack_creates_alert(
    db_session: AsyncSession, org: Organization
) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    config = _make_config(org.id, slack="https://hooks.slack.com/fake")

    with patch("app.core.alerting._dispatch_slack", new_callable=AsyncMock, return_value=True):
        alerts = await dispatch_alert(db_session, org.id, anomaly, config)

    assert len(alerts) == 1
    assert alerts[0].channel == "slack"
    assert alerts[0].status == AlertStatus.OPEN
    assert alerts[0].sent_at is not None


async def test_dispatch_alert_two_channels_two_alerts(
    db_session: AsyncSession, org: Organization
) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    config = _make_config(
        org.id,
        slack="https://hooks.slack.com/fake",
        webhook="https://example.com/hook",
    )

    with (
        patch("app.core.alerting._dispatch_slack", new_callable=AsyncMock, return_value=True),
        patch("app.core.alerting._dispatch_webhook", new_callable=AsyncMock, return_value=True),
    ):
        alerts = await dispatch_alert(db_session, org.id, anomaly, config)

    assert len(alerts) == 2
    channels = {a.channel for a in alerts}
    assert channels == {"slack", "webhook"}


async def test_dispatch_alert_throttled_skips(db_session: AsyncSession, org: Organization) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    # First dispatch
    config = _make_config(org.id, slack="https://hooks.slack.com/fake", throttle_minutes=60)
    with patch("app.core.alerting._dispatch_slack", new_callable=AsyncMock, return_value=True):
        first = await dispatch_alert(db_session, org.id, anomaly, config)
    await db_session.commit()

    assert len(first) == 1

    # Second dispatch — same rule_code, same channel, within throttle window
    anomaly2 = _make_anomaly(org.id, rule_code="LARGE_TRANSACTION")
    db_session.add(anomaly2)
    await db_session.flush()

    with patch("app.core.alerting._dispatch_slack", new_callable=AsyncMock, return_value=True):
        second = await dispatch_alert(db_session, org.id, anomaly2, config)

    assert second == []


async def test_dispatch_alert_dispatch_failure_still_creates_alert(
    db_session: AsyncSession, org: Organization
) -> None:
    anomaly = _make_anomaly(org.id)
    db_session.add(anomaly)
    await db_session.flush()

    config = _make_config(org.id, slack="https://hooks.slack.com/fake")
    with patch("app.core.alerting._dispatch_slack", new_callable=AsyncMock, return_value=False):
        alerts = await dispatch_alert(db_session, org.id, anomaly, config)

    assert len(alerts) == 1
    assert alerts[0].sent_at is None  # not sent, but alert row created
