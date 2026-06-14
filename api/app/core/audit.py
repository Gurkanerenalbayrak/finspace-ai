from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


async def record(
    session: AsyncSession,
    *,
    org_id: UUID,
    actor: str,
    action: str,
    entity: str,
    entity_id: UUID | None = None,
    source_ref: str | None = None,
    payload: dict[str, Any] | None = None,
) -> AuditLog:
    """Append an AuditLog row in the caller's transaction.

    Does not commit: the caller's write and this audit entry persist (or roll
    back) together. AuditLog is append-only — never update or delete rows.
    """
    entry = AuditLog(
        org_id=org_id,
        actor=actor,
        action=action,
        entity=entity,
        entity_id=entity_id,
        source_ref=source_ref,
        payload=payload,
    )
    session.add(entry)
    await session.flush()
    return entry
