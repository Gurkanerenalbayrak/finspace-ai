from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import org_scoped
from app.models import Transaction


@dataclass
class DedupResult:
    new_transactions: list[Transaction]
    skipped_count: int


async def filter_duplicates(
    session: AsyncSession, org_id: UUID, transactions: list[Transaction]
) -> DedupResult:
    """Drop transactions whose dedup_hash already exists for this org.

    Also drops duplicate hashes within `transactions` itself (keeps the
    first occurrence) — re-uploading the same file must not create
    duplicate rows, and a hash collision is always treated as "skip + sayaç"
    per the roadmap, whether the collision is against an existing row or
    another row in the same batch.
    """
    if not transactions:
        return DedupResult(new_transactions=[], skipped_count=0)

    hashes = [t.dedup_hash for t in transactions]
    stmt = org_scoped(Transaction, org_id).where(Transaction.dedup_hash.in_(hashes))
    existing_hashes = {t.dedup_hash for t in (await session.execute(stmt)).scalars().all()}

    new_transactions: list[Transaction] = []
    seen_hashes: set[str] = set()
    skipped_count = 0
    for transaction in transactions:
        if transaction.dedup_hash in existing_hashes or transaction.dedup_hash in seen_hashes:
            skipped_count += 1
            continue
        seen_hashes.add(transaction.dedup_hash)
        new_transactions.append(transaction)

    return DedupResult(new_transactions=new_transactions, skipped_count=skipped_count)
