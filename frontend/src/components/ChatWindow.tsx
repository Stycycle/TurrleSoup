"use client";

interface ChatWindowProps {
  messages: { role: "player" | "ai"; content: string }[];
}

export default function ChatWindow({ messages }: ChatWindowProps) {
  return (
    <div className="flex-1 overflow-y-auto space-y-4 py-4">
      {/* 对话历史 */}
      {messages.map((msg, i) => (
        <div
          key={i}
          className={`flex ${msg.role === "player" ? "justify-end" : "justify-start"}`}
        >
          <div
            className={msg.role === "player" ? "bubble-player" : "bubble-ai"}
          >
            <span className="text-xs opacity-70 mr-2 block mb-1">
              {msg.role === "player" ? "👤 你" : "🤖 助手"}
            </span>
            <span className="text-sm leading-relaxed">{msg.content}</span>
          </div>
        </div>
      ))}

      {messages.length === 0 && (
        <div className="text-center text-[var(--color-muted)] py-8">
          <p className="text-sm">开始你的推理吧！</p>
        </div>
      )}
    </div>
  );
}