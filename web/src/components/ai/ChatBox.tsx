import { useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, Loader2, Bot, User } from "lucide-react";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Badge } from "../ui/badge";
import { Card, CardContent } from "../ui/card";
import { useChat } from "../../hooks/useChat";
import type { ChatMessage, ChatResponse } from "../../lib/apiTypes";

interface MessageWithMeta extends ChatMessage {
  tools_used?: string[];
}

export function ChatBox() {
  const [messages, setMessages] = useState<MessageWithMeta[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>(undefined);
  const bottomRef = useRef<HTMLDivElement>(null);
  const chat = useChat();

  const scrollToBottom = () => {
    setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }), 80);
  };

  async function handleSend() {
    const text = input.trim();
    if (!text || chat.isPending) return;

    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setInput("");
    scrollToBottom();

    try {
      const result: ChatResponse = await chat.mutateAsync({ message: text, sessionId });
      setSessionId(result.session_id);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: result.answer, tools_used: result.tools_used },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Bir hata oluştu. Lütfen tekrar deneyin." },
      ]);
    }

    scrollToBottom();
  }

  return (
    <Card className="flex flex-col" style={{ height: "calc(100vh - 8rem)" }}>
      {/* Messages */}
      <CardContent className="flex-1 overflow-y-auto py-4 space-y-4 min-h-0">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full gap-3 text-center">
            <div className="w-12 h-12 rounded-2xl bg-indigo-50 flex items-center justify-center">
              <Bot className="h-6 w-6 text-indigo-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-700">AI CFO Asistanı</p>
              <p className="text-xs text-slate-400 mt-0.5">Finansal verileriniz hakkında soru sorun</p>
            </div>
            <div className="flex flex-wrap gap-2 justify-center mt-2">
              {[
                "Son 30 günlük nakit durumu nedir?",
                "En büyük gider kategorim hangisi?",
                "Nakit runwayım ne kadar?",
              ].map((q) => (
                <button
                  key={q}
                  onClick={() => { setInput(q); }}
                  className="text-xs text-indigo-600 bg-indigo-50 hover:bg-indigo-100 px-3 py-1.5 rounded-full transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        <AnimatePresence initial={false}>
          {messages.map((msg, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2, ease: "easeOut" }}
              className={`flex gap-2.5 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {msg.role === "assistant" && (
                <div className="w-7 h-7 rounded-full bg-indigo-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Bot className="h-3.5 w-3.5 text-indigo-500" />
                </div>
              )}

              <div className={`max-w-[78%] space-y-1.5 ${msg.role === "user" ? "items-end" : "items-start"} flex flex-col`}>
                <div
                  className={`rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap leading-relaxed ${
                    msg.role === "user"
                      ? "bg-indigo-500 text-white rounded-tr-sm"
                      : "bg-slate-100 text-slate-800 rounded-tl-sm"
                  }`}
                >
                  {msg.content}
                </div>
                {msg.tools_used && msg.tools_used.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {msg.tools_used.map((tool) => (
                      <Badge key={tool} variant="secondary" className="text-[10px] px-1.5 py-0">
                        {tool}
                      </Badge>
                    ))}
                  </div>
                )}
              </div>

              {msg.role === "user" && (
                <div className="w-7 h-7 rounded-full bg-slate-200 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <User className="h-3.5 w-3.5 text-slate-500" />
                </div>
              )}
            </motion.div>
          ))}
        </AnimatePresence>

        {chat.isPending && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex gap-2.5 justify-start"
          >
            <div className="w-7 h-7 rounded-full bg-indigo-100 flex items-center justify-center flex-shrink-0">
              <Bot className="h-3.5 w-3.5 text-indigo-500" />
            </div>
            <div className="bg-slate-100 rounded-2xl rounded-tl-sm px-4 py-3 flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:-0.3s]" />
              <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:-0.15s]" />
              <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce" />
            </div>
          </motion.div>
        )}

        <div ref={bottomRef} />
      </CardContent>

      {/* Input */}
      <div className="px-5 pb-5 pt-3 border-t border-slate-100">
        <div className="flex gap-2">
          <Input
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
            disabled={!input.trim() || chat.isPending}
            size="icon"
            className="flex-shrink-0"
          >
            {chat.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </div>
      </div>
    </Card>
  );
}
