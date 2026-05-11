"use client";

import { useState } from "react";

export type SendMode = "question" | "answer";

interface AnswerInputProps {
  onSend: (text: string, mode: SendMode) => void;
  disabled?: boolean;
}

export default function AnswerInput({ onSend, disabled }: AnswerInputProps) {
  const [text, setText] = useState("");

  const handleSubmit = (mode: SendMode) => {
    const trimmed = text.trim();
    if (trimmed && !disabled) {
      onSend(trimmed, mode);
      setText("");
    }
  };

  return (
    <div className="flex flex-col gap-3 flex-1">
      <input
        type="text"
        value={text}
        onChange={(e) => setText(e.target.value)}
        disabled={disabled}
        placeholder="输入你的推理..."
        className="input-text w-full"
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            // 默认回车为提问
            handleSubmit("question");
          }
        }}
      />
      <div className="flex gap-3">
        <button
          onClick={() => handleSubmit("question")}
          disabled={disabled || !text.trim()}
          className="btn-primary flex-1 whitespace-nowrap"
          title="提出一个可以用「是/不是」回答的问题"
        >
          🔍 提问
        </button>
        <button
          onClick={() => handleSubmit("answer")}
          disabled={disabled || !text.trim()}
          className="btn-secondary flex-1 whitespace-nowrap"
          style={{
            backgroundColor: "var(--color-primary)",
            color: "var(--color-on-primary)",
            opacity: disabled || !text.trim() ? 0.5 : 1,
          }}
          title="提交你对汤底的完整推理"
        >
          📝 提交答案
        </button>
      </div>
    </div>
  );
}
