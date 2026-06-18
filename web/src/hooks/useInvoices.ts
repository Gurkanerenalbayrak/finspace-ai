import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { InvoiceListResponse, InvoiceDirection, InvoiceStatus } from "../lib/apiTypes";

interface Filters {
  direction?: InvoiceDirection;
  status?: InvoiceStatus;
  dateFrom?: string;
  dateTo?: string;
  cursor?: string;
  limit?: number;
}

export function useInvoices(filters: Filters = {}) {
  return useQuery({
    queryKey: ["invoices", filters],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (filters.direction) params.direction = filters.direction;
      if (filters.status) params.status = filters.status;
      if (filters.dateFrom) params.date_from = filters.dateFrom;
      if (filters.dateTo) params.date_to = filters.dateTo;
      if (filters.cursor) params.cursor = filters.cursor;
      params.limit = String(filters.limit ?? 50);
      const { data } = await api.get<InvoiceListResponse>("/api/v1/invoices", {
        params,
      });
      return data;
    },
  });
}
