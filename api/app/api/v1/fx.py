from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.db.session import get_db
from app.models.enums import InvoiceDirection, InvoiceStatus
from app.models.invoice import Invoice
from app.schemas.fx import FXExposureRow

router = APIRouter(prefix="/fx", tags=["fx"])


@router.get("/exposure", response_model=list[FXExposureRow])
async def fx_exposure(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> list[FXExposureRow]:
    # Receivable: open SALES invoices grouped by currency
    receivable_q = (
        select(
            Invoice.currency,
            func.sum(Invoice.total_amount).label("receivable"),
        )
        .where(Invoice.org_id == org_id)
        .where(Invoice.status == InvoiceStatus.OPEN)
        .where(Invoice.direction == InvoiceDirection.SALES)
        .group_by(Invoice.currency)
    )
    # Payable: open PURCHASE invoices grouped by currency
    payable_q = (
        select(
            Invoice.currency,
            func.sum(Invoice.total_amount).label("payable"),
        )
        .where(Invoice.org_id == org_id)
        .where(Invoice.status == InvoiceStatus.OPEN)
        .where(Invoice.direction == InvoiceDirection.PURCHASE)
        .group_by(Invoice.currency)
    )

    recv_result = await session.execute(receivable_q)
    pay_result = await session.execute(payable_q)

    by_currency: dict[str, dict[str, Decimal]] = {}

    for row in recv_result.mappings():
        cur = row["currency"]
        by_currency.setdefault(cur, {"receivable": Decimal("0"), "payable": Decimal("0")})
        by_currency[cur]["receivable"] = Decimal(str(row["receivable"]))

    for row in pay_result.mappings():
        cur = row["currency"]
        by_currency.setdefault(cur, {"receivable": Decimal("0"), "payable": Decimal("0")})
        by_currency[cur]["payable"] = Decimal(str(row["payable"]))

    zero = Decimal("0.01")
    return [
        FXExposureRow(
            currency=cur,
            receivable=vals["receivable"].quantize(zero),
            payable=vals["payable"].quantize(zero),
            net_exposure=(vals["receivable"] - vals["payable"]).quantize(zero),
        )
        for cur, vals in sorted(by_currency.items())
    ]
