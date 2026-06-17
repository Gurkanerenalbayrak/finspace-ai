import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { FXExposureRow } from "../lib/apiTypes";

export function useFXExposure() {
  return useQuery({
    queryKey: ["fx", "exposure"],
    queryFn: async () => {
      const { data } = await api.get<FXExposureRow[]>("/api/v1/fx/exposure");
      return data;
    },
  });
}
