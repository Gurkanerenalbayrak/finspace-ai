import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { DailyPositionRow } from "../lib/apiTypes";

interface Params {
  dateFrom: string;
  dateTo: string;
}

export function useCashflowPosition(params: Params) {
  return useQuery({
    queryKey: ["cashflow", "position", params.dateFrom, params.dateTo],
    queryFn: async () => {
      const { data } = await api.get<DailyPositionRow[]>(
        "/api/v1/cashflow/position",
        { params: { date_from: params.dateFrom, date_to: params.dateTo } },
      );
      return data;
    },
  });
}
