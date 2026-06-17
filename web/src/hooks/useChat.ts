import { useMutation } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { ChatMessage, ChatResponse } from "../lib/apiTypes";

interface SendMessageArgs {
  message: string;
  sessionId?: string;
}

export function useChat() {
  return useMutation({
    mutationFn: async ({ message, sessionId }: SendMessageArgs) => {
      const { data } = await api.post<ChatResponse>("/api/v1/ai/chat", {
        message,
        session_id: sessionId ?? null,
      });
      return data;
    },
  });
}

export type { ChatMessage };
