import { useMutation } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { DataExportResponse } from "../lib/apiTypes";

export function useDataExport() {
  return useMutation({
    mutationFn: async () => {
      const { data } = await api.get<DataExportResponse>("/api/v1/me/data-export");
      return data;
    },
  });
}

export function useDeleteAccount() {
  return useMutation({
    mutationFn: async () => {
      await api.delete("/api/v1/me");
    },
  });
}
