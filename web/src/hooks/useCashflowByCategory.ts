import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { CategoryFlowRow } from "../lib/apiTypes";

export function useCashflowByCategory(currency?: string) {
  return useQuery({
    queryKey: ["cashflow", "by-category", currency ?? null],
    queryFn: async () => {
      const { data } = await api.get<CategoryFlowRow[]>(
        "/api/v1/cashflow/by-category",
        { params: currency ? { currency } : undefined },
      );
      return data;
    },
  });
}
