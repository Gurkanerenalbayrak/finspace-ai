import { useRef, useState } from "react";
import { Button, Card, Text, TextInput } from "@tremor/react";
import { useChat } from "../../hooks/useChat";
import type { ChatMessage } from "../../lib/apiTypes";

export function ChatBox() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>(undefined);
  const bottomRef = useRef<HTMLDivElement>(null);
  const chat = useChat();

  async function handleSend() {
    const text = input.trim();
    if (!text || chat.isPending) return;

    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");

    try {
      const result = await chat.mutateAsync({ message: text, sessionId });
      setSessionId(result.session_id);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: result.answer },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Bir hata oluştu. Lütfen tekrar deneyin." },
      ]);
    }

    setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
  }

  return (
    <Card className="flex flex-col h-[600px]">
      <div className="flex-1 overflow-y-auto space-y-3 p-2 mb-3">
        {messages.length === 0 && (
          <div className="flex items-center justify-center h-full">
            <Text className="text-gray-400">
              Finspace CFO Asistanına bir soru sorun…
            </Text>
          </div>
        )}
        {messages.map((msg, i) => (
          <div
            key={i}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-xl px-4 py-2 text-sm whitespace-pre-wrap ${
                msg.role === "user"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-100 text-gray-800"
              }`}
            >
              {msg.content}
            </div>
          </div>
        ))}
        {chat.isPending && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-xl px-4 py-2 text-sm text-gray-400 animate-pulse">
              Yanıt hazırlanıyor…
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="flex gap-2 pt-2 border-t border-gray-100">
        <TextInput
          placeholder="Sorunuzu yazın…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              void handleSend();
            }
          }}
          className="flex-1"
        />
        <Button
          onClick={() => void handleSend()}
          loading={chat.isPending}
          disabled={!input.trim()}
        >
          Gönder
        </Button>
      </div>
    </Card>
  );
}
