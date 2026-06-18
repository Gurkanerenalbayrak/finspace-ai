import { useMutation } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { ImportBatchRow, TransactionSource } from "../lib/apiTypes";

export function useUploadFile() {
  return useMutation({
    mutationFn: async ({
      file,
      source,
    }: {
      file: File;
      source: TransactionSource;
    }) => {
      const form = new FormData();
      form.append("file", file);
      form.append("source", source);
      const { data } = await api.post<ImportBatchRow>("/api/v1/imports", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
  });
}
