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
