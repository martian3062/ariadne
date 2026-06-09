"use client";

import { useState, useRef, useEffect, FormEvent } from "react";
import { Send, AlertTriangle, Scale, ArrowRightLeft } from "lucide-react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Mode = "emergency" | "legal" | "handoff" | "unknown";

interface Citation {
  act_name: string;
  section: string;
  jurisdiction: string;
  fine_min?: number;
  fine_max?: number;
  source_pdf?: string;
}

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  mode?: Mode;
  urgency?: string;
  citations?: Citation[];
  actions?: string[];
}

const MODE_CONFIG: Record<Mode, { icon: React.ReactNode; color: string; label: string }> = {
  emergency: { icon: <AlertTriangle size={12} />, color: "text-red-400 border-red-500/40 bg-red-950/30", label: "Emergency" },
  legal:     { icon: <Scale size={12} />,         color: "text-blue-400 border-blue-500/40 bg-blue-950/30", label: "Legal" },
  handoff:   { icon: <ArrowRightLeft size={12} />, color: "text-amber-400 border-amber-500/40 bg-amber-950/30", label: "Handoff" },
  unknown:   { icon: null,                          color: "text-gray-400 border-gray-500/40 bg-gray-900/30", label: "" },
};

export default function ChatInterface() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content:
        "Namaste. I am ARIADNE (Legal & Emergency Assistant).\n\nType in any language — I handle road emergencies, traffic law, fines, FIR guidance, and insurance procedures.\n\nIn an accident? Tell me the location and what happened. I'll respond in your language.",
      mode: "unknown",
    },
  ]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage(e: FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);

    try {
      const res = await fetch(`${API_URL}/chat/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, session_id: sessionId }),
      });
      const data = await res.json();

      if (!sessionId) setSessionId(data.session_id);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.response,
          mode: data.mode as Mode,
          urgency: data.urgency,
          citations: data.citations,
          actions: data.actions_taken,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Connection error. Please try again.", mode: "unknown" },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-col flex-1 min-h-0 rounded-xl border border-gray-800 bg-gray-900/50 overflow-hidden">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, i) => (
          <MessageBubble key={i} message={msg} />
        ))}
        {loading && (
          <div className="flex gap-1 pl-2">
            {[0, 1, 2].map((d) => (
              <span
                key={d}
                className="w-2 h-2 rounded-full bg-gray-500 animate-bounce"
                style={{ animationDelay: `${d * 150}ms` }}
              />
            ))}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <form onSubmit={sendMessage} className="border-t border-gray-800 p-3 flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type in any language... (Hindi, Tamil, English, ...)"
          className="flex-1 bg-gray-800 rounded-lg px-4 py-2 text-sm text-gray-100 placeholder:text-gray-500 outline-none focus:ring-1 focus:ring-gray-600"
          disabled={loading}
          autoFocus
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="p-2 rounded-lg bg-gray-700 hover:bg-gray-600 disabled:opacity-40 transition"
        >
          <Send size={18} />
        </button>
      </form>
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  const mode = message.mode ?? "unknown";
  const modeConf = MODE_CONFIG[mode];

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
          isUser
            ? "bg-gray-700 text-gray-100"
            : `border ${modeConf.color}`
        }`}
      >
        {/* Mode badge for assistant */}
        {!isUser && mode !== "unknown" && (
          <div className="flex items-center gap-1 text-xs mb-2 opacity-70">
            {modeConf.icon}
            <span>{modeConf.label}</span>
            {message.urgency && message.urgency !== "medium" && (
              <span className="ml-1 opacity-60">· {message.urgency}</span>
            )}
          </div>
        )}

        {message.content}

        {/* Citations */}
        {message.citations && message.citations.length > 0 && (
          <div className="mt-3 pt-2 border-t border-current/20 space-y-1">
            {message.citations.slice(0, 3).map((c, i) => (
              <div key={i} className="text-xs opacity-60">
                {c.act_name} §{c.section}
                {c.fine_min && ` — ₹${c.fine_min}–${c.fine_max}`}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
