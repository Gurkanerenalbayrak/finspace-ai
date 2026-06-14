"""Seed the local database with a demo organization for development.

Run from api/: `uv run python -m scripts.seed`
"""

import asyncio
import hashlib
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models import BankAccount, Organization, Transaction, User
from app.models.enums import TransactionSource, UserRole

DEMO_TAX_ID = "1234567890"


def _placeholder_password_hash(password: str) -> str:
    """Stand-in until T6.1 wires up real password hashing (fastapi-users)."""
    return hashlib.sha256(password.encode()).hexdigest()


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        existing = await session.scalar(
            select(Organization).where(Organization.tax_id == DEMO_TAX_ID)
        )
        if existing is not None:
            print(f"Demo org already seeded (id={existing.id}), skipping.")
            return

        org = Organization(name="Finspace Demo A.Ş.", tax_id=DEMO_TAX_ID, base_currency="TRY")
        session.add(org)
        await session.flush()

        session.add_all(
            [
                User(
                    org_id=org.id,
                    email="owner@finspace.dev",
                    hashed_password=_placeholder_password_hash("owner123"),
                    full_name="Demo Owner",
                    role=UserRole.OWNER,
                ),
                User(
                    org_id=org.id,
                    email="finance@finspace.dev",
                    hashed_password=_placeholder_password_hash("finance123"),
                    full_name="Demo Finance",
                    role=UserRole.FINANCE,
                ),
            ]
        )

        account = BankAccount(
            org_id=org.id,
            bank_name="Garanti BBVA",
            account_name="Ana Hesap",
            iban="TR000006200000000123456789",
            currency="TRY",
        )
        session.add(account)
        await session.flush()

        session.add(
            Transaction(
                org_id=org.id,
                bank_account_id=account.id,
                source=TransactionSource.MANUAL,
                value_date=date.today(),
                amount=Decimal("1500.00"),
                currency="TRY",
                description="Demo gelir",
                dedup_hash=hashlib.sha256(f"{org.id}|seed-tx-1".encode()).hexdigest(),
            )
        )

        await session.commit()
        print(f"Seeded org '{org.name}' (id={org.id}): 2 users, 1 account, 1 transaction.")


if __name__ == "__main__":
    asyncio.run(seed())
