from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import audit
from app.core.deps import get_current_org_id, get_current_user
from app.db.session import get_db, org_scoped
from app.models import User
from app.models.approval_request import ApprovalRequest
from app.models.counterparty import Counterparty
from app.models.enums import ApprovalStatus, InvoiceDirection, InvoiceStatus
from app.models.invoice import Invoice
from app.schemas.approval import ApprovalRequestSchema
from app.schemas.ar import ARWorklistItem, ReminderResponse

router = APIRouter(prefix="/ar", tags=["ar"])


def _overdue_days(due: date | None) -> int:
    if due is None:
        return 0
    delta = (date.today() - due).days
    return max(delta, 0)


@router.get("/worklist", response_model=list[ARWorklistItem])
async def ar_worklist(
    limit: int = Query(50, ge=1, le=200),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> list[ARWorklistItem]:
    q = (
        select(Invoice, Counterparty)
        .join(Counterparty, Invoice.counterparty_id == Counterparty.id)
        .where(Invoice.org_id == org_id)
        .where(Invoice.status == InvoiceStatus.OPEN)
        .where(Invoice.direction == InvoiceDirection.SALES)
        .limit(limit)
    )
    result = await session.execute(q)
    rows = result.all()

    items: list[ARWorklistItem] = []
    for invoice, counterparty in rows:
        days = _overdue_days(invoice.due_date)
        risk = (invoice.total_amount * Decimal(days)).quantize(Decimal("0.01"))
        items.append(
            ARWorklistItem(
                invoice_id=invoice.id,
                invoice_number=invoice.invoice_number,
                counterparty_name=counterparty.name,
                total_amount=invoice.total_amount,
                currency=invoice.currency,
                due_date=invoice.due_date,
                overdue_days=days,
                risk_score=risk,
            )
        )

    items.sort(key=lambda x: x.risk_score, reverse=True)
    return items


@router.get("/{invoice_id}/reminder", response_model=ReminderResponse)
async def get_reminder(
    invoice_id: UUID,
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> ReminderResponse:
    q = (
        org_scoped(Invoice, org_id)
        .where(Invoice.id == invoice_id)
        .join(Counterparty, Invoice.counterparty_id == Counterparty.id)
    )
    result = await session.execute(q)
    invoice = result.scalars().first()
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    cp_result = await session.get(Counterparty, invoice.counterparty_id)
    if cp_result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Counterparty not found")

    due_str = invoice.due_date.strftime("%d.%m.%Y") if invoice.due_date else "belirtilmemiş"
    amount_str = f"{invoice.total_amount:,.2f} {invoice.currency}"

    text = (
        f"Sayın {cp_result.name},\n\n"
        f"{invoice.invoice_number} numaralı ve {amount_str} tutarlı faturanızın "
        f"vadesi {due_str} tarihinde geçmiştir.\n\n"
        "Ödemenizi en kısa sürede gerçekleştirmenizi rica ederiz.\n\n"
        "Saygılarımızla"
    )

    return ReminderResponse(invoice_id=invoice_id, reminder_text=text)


@router.post("/{invoice_id}/reminder/send", response_model=ApprovalRequestSchema)
async def send_reminder(
    invoice_id: UUID,
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> ApprovalRequest:
    q = org_scoped(Invoice, org_id).where(Invoice.id == invoice_id)
    result = await session.execute(q)
    invoice = result.scalars().first()
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    cp_result = await session.get(Counterparty, invoice.counterparty_id)
    if cp_result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Counterparty not found")

    due_str = invoice.due_date.strftime("%d.%m.%Y") if invoice.due_date else "belirtilmemiş"
    amount_str = f"{invoice.total_amount:,.2f} {invoice.currency}"
    reminder_text = (
        f"Sayın {cp_result.name},\n\n"
        f"{invoice.invoice_number} numaralı ve {amount_str} tutarlı faturanızın "
        f"vadesi {due_str} tarihinde geçmiştir.\n\n"
        "Ödemenizi en kısa sürede gerçekleştirmenizi rica ederiz.\n\n"
        "Saygılarımızla"
    )

    approval = ApprovalRequest(
        org_id=org_id,
        entity_type="reminder",
        entity_id=invoice_id,
        action="send_reminder",
        payload={
            "reminder_text": reminder_text,
            "invoice_number": invoice.invoice_number,
            "counterparty_name": cp_result.name,
        },
        status=ApprovalStatus.PENDING,
        requested_by=current_user.id,
    )
    session.add(approval)
    await session.flush()

    await audit.record(
        session,
        org_id=org_id,
        actor=current_user.email,
        action="approval.requested",
        entity="ApprovalRequest",
        entity_id=approval.id,
        payload={"action": "send_reminder", "invoice_id": str(invoice_id)},
    )
    await session.commit()
    await session.refresh(approval)
    return approval
