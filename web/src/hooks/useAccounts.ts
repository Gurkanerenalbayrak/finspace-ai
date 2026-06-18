import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { BankAccountRow } from "../lib/apiTypes";

export function useAccounts() {
  return useQuery({
    queryKey: ["accounts"],
    queryFn: async () => {
      const { data } = await api.get<BankAccountRow[]>("/api/v1/accounts");
      return data;
    },
  });
}
