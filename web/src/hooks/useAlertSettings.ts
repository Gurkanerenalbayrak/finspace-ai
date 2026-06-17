import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { OrgAlertConfigRow } from "../lib/apiTypes";

export function useAlertSettings() {
  return useQuery({
    queryKey: ["alert-settings"],
    queryFn: async () => {
      const { data } = await api.get<OrgAlertConfigRow>("/api/v1/alerts/settings");
      return data;
    },
  });
}

export function useUpdateAlertSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: Partial<OrgAlertConfigRow>) =>
      api.put<OrgAlertConfigRow>("/api/v1/alerts/settings", body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alert-settings"] });
    },
  });
}
