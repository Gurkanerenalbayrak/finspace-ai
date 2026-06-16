"""add_materialized_views

Revision ID: 974502a2aeba
Revises: 87467b34b9a7
Create Date: 2026-06-16 13:28:56.055597

"""

from collections.abc import Sequence

from alembic import op

revision: str = "974502a2aeba"
down_revision: str | None = "87467b34b9a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE MATERIALIZED VIEW mv_daily_cash_position AS
        SELECT
            t.org_id,
            t.currency,
            t.value_date                                                        AS date,
            COALESCE(SUM(t.amount) FILTER (WHERE t.amount > 0), 0)             AS inflows,
            COALESCE(ABS(SUM(t.amount) FILTER (WHERE t.amount < 0)), 0)        AS outflows,
            SUM(t.amount)                                                       AS net,
            SUM(SUM(t.amount)) OVER (
                PARTITION BY t.org_id, t.currency
                ORDER BY t.value_date
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            )                                                                   AS closing_balance
        FROM transactions t
        GROUP BY t.org_id, t.currency, t.value_date
        WITH NO DATA
        """
    )
    op.execute(
        "CREATE INDEX ix_mv_daily_cash_org_currency_date "
        "ON mv_daily_cash_position (org_id, currency, date DESC)"
    )

    op.execute(
        """
        CREATE MATERIALIZED VIEW mv_cashflow_by_category AS
        SELECT
            t.org_id,
            t.currency,
            COALESCE(t.category, 'Kategorisiz')                                 AS category,
            COALESCE(SUM(t.amount) FILTER (WHERE t.amount > 0), 0)              AS total_inflow,
            COALESCE(ABS(SUM(t.amount) FILTER (WHERE t.amount < 0)), 0)         AS total_outflow,
            COUNT(*)                                                             AS transaction_count
        FROM transactions t
        GROUP BY t.org_id, t.currency, COALESCE(t.category, 'Kategorisiz')
        WITH NO DATA
        """
    )
    op.execute(
        "CREATE INDEX ix_mv_cashflow_by_cat_org ON mv_cashflow_by_category (org_id)"
    )

    op.execute(
        """
        CREATE MATERIALIZED VIEW mv_ar_aging AS
        SELECT
            i.org_id,
            i.currency,
            i.direction,
            CASE
                WHEN i.due_date IS NULL OR i.due_date >= CURRENT_DATE THEN 'current'
                WHEN CURRENT_DATE - i.due_date <= 30                  THEN '1_30'
                WHEN CURRENT_DATE - i.due_date <= 60                  THEN '31_60'
                WHEN CURRENT_DATE - i.due_date <= 90                  THEN '61_90'
                ELSE                                                       '90_plus'
            END                                                             AS bucket,
            COUNT(*)                                                        AS invoice_count,
            SUM(i.total_amount)                                             AS total_amount
        FROM invoices i
        WHERE i.status = 'OPEN'::invoice_status
        GROUP BY
            i.org_id, i.currency, i.direction,
            CASE
                WHEN i.due_date IS NULL OR i.due_date >= CURRENT_DATE THEN 'current'
                WHEN CURRENT_DATE - i.due_date <= 30                  THEN '1_30'
                WHEN CURRENT_DATE - i.due_date <= 60                  THEN '31_60'
                WHEN CURRENT_DATE - i.due_date <= 90                  THEN '61_90'
                ELSE                                                       '90_plus'
            END
        WITH NO DATA
        """
    )
    op.execute("CREATE INDEX ix_mv_ar_aging_org ON mv_ar_aging (org_id)")

    # Populate all three views on first deploy.
    op.execute("REFRESH MATERIALIZED VIEW mv_daily_cash_position")
    op.execute("REFRESH MATERIALIZED VIEW mv_cashflow_by_category")
    op.execute("REFRESH MATERIALIZED VIEW mv_ar_aging")


def downgrade() -> None:
    op.execute("DROP MATERIALIZED VIEW IF EXISTS mv_ar_aging")
    op.execute("DROP MATERIALIZED VIEW IF EXISTS mv_cashflow_by_category")
    op.execute("DROP MATERIALIZED VIEW IF EXISTS mv_daily_cash_position")
