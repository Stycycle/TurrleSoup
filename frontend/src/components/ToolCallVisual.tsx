"use client";

interface ToolCallVisualProps {
  toolCall: string | null;
}

export default function ToolCallVisual({ toolCall }: ToolCallVisualProps) {
  if (!toolCall) return null;

  return (
    <div className="tool-call-card">
      <div className="text-xs tracking-wider uppercase mb-2" style={{ color: "var(--color-muted-soft)" }}>
        🔧 工具调用
      </div>
      <div style={{ color: "var(--color-accent-teal)" }}>{toolCall}</div>
    </div>
  );
}