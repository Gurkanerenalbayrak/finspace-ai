import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { ForecastWeek } from "../lib/apiTypes";

export function useForecast(weeks = 13, currency = "TRY") {
  return useQuery({
    queryKey: ["forecast", "cashflow", weeks, currency],
    queryFn: async () => {
      const { data } = await api.get<ForecastWeek[]>("/api/v1/forecast/cashflow", {
        params: { weeks, currency },
      });
      return data;
    },
  });
}
