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
