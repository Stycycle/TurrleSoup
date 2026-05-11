"use client";

import { GameState } from "@/lib/api";

interface RiddleCardProps {
  surface: string;
  difficulty: string;
}

export default function RiddleCard({ surface, difficulty }: RiddleCardProps) {
  const difficultyConfig = {
    easy: { label: "🟢 简单", color: "text-green-700" },
    medium: { label: "🟡 中等", color: "text-amber-700" },
    hard: { label: "🔴 困难", color: "text-red-700" },
  };

  const config = difficultyConfig[difficulty as keyof typeof difficultyConfig] || difficultyConfig.medium;

  return (
    <div className="card-surface">
      <div className="flex justify-between items-center mb-3">
        <span className="text-xs font-medium tracking-wider uppercase text-[var(--color-muted)]">
          📜 汤面
        </span>
        <span className={`text-xs font-medium ${config.color}`}>
          {config.label}
        </span>
      </div>
      <div
        className="text-xl leading-relaxed"
        style={{ fontFamily: "Cormorant Garamond, serif" }}
      >
        {surface}
      </div>
    </div>
  );
}