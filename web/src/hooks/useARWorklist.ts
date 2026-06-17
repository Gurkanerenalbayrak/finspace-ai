import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { ApprovalRequestRow, ARWorklistItem } from "../lib/apiTypes";

export function useARWorklist() {
  return useQuery({
    queryKey: ["ar", "worklist"],
    queryFn: async () => {
      const { data } = await api.get<ARWorklistItem[]>("/api/v1/ar/worklist");
      return data;
    },
  });
}

export function useARReminder(invoiceId: string | null) {
  return useQuery({
    queryKey: ["ar", "reminder", invoiceId],
    queryFn: async () => {
      const { data } = await api.get<{ invoice_id: string; reminder_text: string }>(
        `/api/v1/ar/${invoiceId}/reminder`,
      );
      return data;
    },
    enabled: !!invoiceId,
  });
}

export function useSendReminder() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (invoiceId: string) =>
      api.post<ApprovalRequestRow>(`/api/v1/ar/${invoiceId}/reminder/send`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
    },
  });
}
