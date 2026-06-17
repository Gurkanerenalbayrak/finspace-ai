import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { VarianceSummaryRow } from "../lib/apiTypes";

export function useVarianceSummary(currency: string = "TRY") {
  return useQuery({
    queryKey: ["variance-summary", currency],
    queryFn: async () => {
      const { data } = await api.get<VarianceSummaryRow>(
        "/api/v1/ai/variance-summary",
        { params: { currency } }
      );
      return data;
    },
    staleTime: 60 * 60 * 1000, // 1h — mirrors backend Redis TTL
    retry: false,
  });
}
