export interface DailyPositionRow {
  date: string;
  currency: string;
  inflows: string;
  outflows: string;
  net: string;
  closing_balance: string;
}

export interface CategoryFlowRow {
  category: string;
  currency: string;
  total_inflow: string;
  total_outflow: string;
  transaction_count: number;
}

export interface ForecastWeek {
  week_start: string;
  week_end: string;
  currency: string;
  planned_net: string;
  base_net: string;
  optimistic_net: string;
  pessimistic_net: string;
  base_closing: string;
  optimistic_closing: string;
  pessimistic_closing: string;
}

export interface ARWorklistItem {
  invoice_id: string;
  invoice_number: string;
  counterparty_name: string;
  total_amount: string;
  currency: string;
  due_date: string | null;
  overdue_days: number;
  risk_score: string;
}

export interface FXExposureRow {
  currency: string;
  receivable: string;
  payable: string;
  net_exposure: string;
}

export interface AnomalyRow {
  id: string;
  rule_code: string;
  severity: "low" | "medium" | "high";
  explanation: string;
  related_entity_type: string | null;
  related_entity_id: string | null;
  created_at: string;
}

export interface AnomalyEmbedded {
  id: string;
  rule_code: string;
  severity: "low" | "medium" | "high";
  explanation: string;
}

export interface AlertRow {
  id: string;
  anomaly_id: string;
  channel: string;
  status: "open" | "acknowledged" | "resolved";
  sent_at: string | null;
  acknowledged_at: string | null;
  resolved_at: string | null;
  created_at: string;
  anomaly: AnomalyEmbedded;
}

export interface OrgAlertConfigRow {
  enabled: boolean;
  alert_min_severity: "low" | "medium" | "high";
  throttle_minutes: number;
  slack_webhook_url: string | null;
  generic_webhook_url: string | null;
  email_to: string | null;
}

export type ApprovalStatus = "pending" | "approved" | "rejected";

export interface ApprovalRequestRow {
  id: string;
  org_id: string;
  entity_type: string;
  entity_id: string | null;
  action: string;
  payload: Record<string, unknown>;
  status: ApprovalStatus;
  requested_by: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  tools_used: string[];
  input_tokens: number;
  output_tokens: number;
}

export interface VarianceSummaryRow {
  summary: string;
  actuals: Record<string, string>[];
  forecast: Record<string, string>[];
  currency: string;
  cached: boolean;
}

// --- Import / Batch ---
export type ImportBatchStatus = "received" | "processing" | "done" | "failed";
export type TransactionSource = "bank_csv" | "efatura" | "manual";

export interface ImportBatchRow {
  id: string;
  org_id: string;
  source: TransactionSource;
  status: ImportBatchStatus;
  file_path: string;
  original_filename: string | null;
  row_count: number | null;
  error_count: number | null;
  errors: Record<string, unknown>[] | null;
  created_at: string;
  updated_at: string;
}

// --- Bank Account ---
export interface BankAccountRow {
  id: string;
  org_id: string;
  bank_name: string;
  account_name: string;
  iban: string | null;
  currency: string;
  created_at: string;
}

// --- Transaction ---
export interface TransactionRow {
  id: string;
  org_id: string;
  bank_account_id: string | null;
  source: TransactionSource;
  value_date: string;
  amount: string;
  currency: string;
  description: string;
  category: string | null;
  created_at: string;
}

export interface TransactionListResponse {
  items: TransactionRow[];
  next_cursor: string | null;
  has_next: boolean;
}

// --- Invoice ---
export type InvoiceDirection = "SALES" | "PURCHASE";
export type InvoiceStatus = "OPEN" | "PAID" | "CANCELLED" | "DISPUTED";

export interface InvoiceLineRow {
  id: string;
  description: string;
  quantity: string;
  unit_price: string;
  tax_rate: string;
  line_total: string;
}

export interface InvoiceRow {
  id: string;
  org_id: string;
  direction: InvoiceDirection;
  invoice_number: string;
  issue_date: string;
  due_date: string | null;
  currency: string;
  subtotal_amount: string;
  tax_amount: string;
  total_amount: string;
  status: InvoiceStatus;
  lines: InvoiceLineRow[];
  created_at: string;
}

export interface InvoiceListResponse {
  items: InvoiceRow[];
  next_cursor: string | null;
  has_next: boolean;
}

// --- Profile / Me ---
export interface DataExportResponse {
  user: {
    id: string;
    email: string;
    full_name: string;
    role: string;
    is_active: boolean;
    created_at: string | null;
  };
  organization: {
    id: string | null;
    name: string | null;
    tax_id: string | null;
    base_currency: string | null;
    data_retention_days: number | null;
  };
  summary: {
    transaction_count: number;
    invoice_count: number;
  };
}
