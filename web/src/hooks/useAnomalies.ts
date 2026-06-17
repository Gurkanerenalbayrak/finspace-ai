import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { AnomalyRow } from "../lib/apiTypes";

export function useAnomalies(severity?: string) {
  return useQuery({
    queryKey: ["anomalies", severity ?? "all"],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (severity) params.severity = severity;
      const { data } = await api.get<AnomalyRow[]>("/api/v1/anomalies", { params });
      return data;
    },
  });
}
