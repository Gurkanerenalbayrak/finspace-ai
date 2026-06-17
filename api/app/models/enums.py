import enum


class UserRole(enum.StrEnum):
    OWNER = "owner"
    FINANCE = "finance"
    VIEWER = "viewer"


class TransactionSource(enum.StrEnum):
    BANK_CSV = "bank_csv"
    EFATURA = "efatura"
    MANUAL = "manual"


class ImportBatchStatus(enum.StrEnum):
    RECEIVED = "received"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class InvoiceDirection(enum.StrEnum):
    SALES = "sales"
    PURCHASE = "purchase"


class InvoiceStatus(enum.StrEnum):
    OPEN = "open"
    PAID = "paid"
    CANCELLED = "cancelled"


class CashflowEntryStatus(enum.StrEnum):
    EXPECTED = "expected"
    ACTUAL = "actual"


class AnomalySeverity(enum.StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AlertStatus(enum.StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class ApprovalStatus(enum.StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
