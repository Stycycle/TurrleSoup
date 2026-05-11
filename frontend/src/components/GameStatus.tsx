"use client";

interface GameStatusProps {
  difficulty: string;
  remaining: number;
  questionCount: number;
}

export default function GameStatus({ difficulty, remaining, questionCount }: GameStatusProps) {
  const difficultyLabels = {
    easy: "🟢 简单",
    medium: "🟡 中等",
    hard: "🔴 困难",
  };

  const remainingColor =
    remaining > 6
      ? "text-green-700"
      : remaining > 3
      ? "text-amber-700"
      : "text-red-700";

  return (
    <div className="flex items-center gap-6 text-sm">
      <span className="text-[var(--color-muted)]">
        {difficultyLabels[difficulty as keyof typeof difficultyLabels] || "🟡 中等"}
      </span>
      <span className={`font-medium ${remainingColor}`}>
        剩余 {remaining} 次
      </span>
      <span className="text-[var(--color-muted-soft)]">
        第 {questionCount + 1} 问
      </span>
    </div>
  );
}