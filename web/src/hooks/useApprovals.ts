import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { ApprovalRequestRow } from "../lib/apiTypes";

export function useApprovals(status?: string) {
  return useQuery({
    queryKey: ["approvals", status ?? "all"],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (status) params.status = status;
      const { data } = await api.get<ApprovalRequestRow[]>("/api/v1/approvals", { params });
      return data;
    },
  });
}

export function useApproveRequest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (approvalId: string) =>
      api.post<ApprovalRequestRow>(`/api/v1/approvals/${approvalId}/approve`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
    },
  });
}

export function useRejectRequest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ approvalId, reason }: { approvalId: string; reason: string }) =>
      api.post<ApprovalRequestRow>(`/api/v1/approvals/${approvalId}/reject`, {
        rejection_reason: reason,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
    },
  });
}
