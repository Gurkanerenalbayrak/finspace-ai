import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { TransactionListResponse } from "../lib/apiTypes";

interface Filters {
  dateFrom?: string;
  dateTo?: string;
  category?: string;
  accountId?: string;
  cursor?: string;
  limit?: number;
}

export function useTransactions(filters: Filters = {}) {
  return useQuery({
    queryKey: ["transactions", filters],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (filters.dateFrom) params.date_from = filters.dateFrom;
      if (filters.dateTo) params.date_to = filters.dateTo;
      if (filters.category) params.category = filters.category;
      if (filters.accountId) params.account_id = filters.accountId;
      if (filters.cursor) params.cursor = filters.cursor;
      params.limit = String(filters.limit ?? 50);
      const { data } = await api.get<TransactionListResponse>(
        "/api/v1/transactions",
        { params }
      );
      return data;
    },
  });
}
