"""Import all models so they register on Base.metadata (Alembic autogenerate)."""

from app.models.alert import Alert
from app.models.anomaly import Anomaly
from app.models.approval_request import ApprovalRequest
from app.models.audit_log import AuditLog
from app.models.bank_account import BankAccount
from app.models.cashflow_entry import CashflowEntry
from app.models.counterparty import Counterparty
from app.models.import_batch import ImportBatch
from app.models.invoice import Invoice, InvoiceLine
from app.models.org_alert_config import OrgAlertConfig
from app.models.organization import Organization
from app.models.transaction import Transaction
from app.models.user import User

__all__ = [
    "Alert",
    "Anomaly",
    "ApprovalRequest",
    "AuditLog",
    "BankAccount",
    "CashflowEntry",
    "Counterparty",
    "ImportBatch",
    "Invoice",
    "InvoiceLine",
    "OrgAlertConfig",
    "Organization",
    "Transaction",
    "User",
]
