"use client";

import { useState, useEffect, useCallback } from "react";
import {
  StartResponse,
  AskResponse,
  AnswerResponse,
  startGame,
  askQuestion,
  submitAnswer,
  requestHint,
  getGameStatus,
  getSessionId,
  setSessionId,
  clearSession,
  saveMessages,
  loadMessages,
  clearMessages,
  Message,
  API_BASE,
} from "@/lib/api";
import ChatWindow from "@/components/ChatWindow";
import GameStatus from "@/components/GameStatus";
import AnswerInput, { SendMode } from "@/components/AnswerInput";
import HelpPanel from "@/components/HelpPanel";
import ToolCallVisual from "@/components/ToolCallVisual";
import ModeSwitch from "@/components/ModeSwitch";
import RiddleCard from "@/components/RiddleCard";

interface GameResult {
  won: boolean;
  bottom: string;
}

type Difficulty = "easy" | "medium" | "hard";

const DIFFICULTY_LABELS: Record<Difficulty, string> = {
  easy: "🟢 简单",
  medium: "🟡 中等",
  hard: "🔴 困难",
};

export default function Home() {
  const [gameState, setGameState] = useState<StartResponse | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [lastToolCall, setLastToolCall] = useState<string | null>(null);
  const [showHelp, setShowHelp] = useState(false);
  const [creativeMode, setCreativeMode] = useState(false);
  const [difficulty, setDifficulty] = useState<Difficulty>("medium");
  const [isLoading, setIsLoading] = useState(false);
  const [helpContent, setHelpContent] = useState("");
  const [gameResult, setGameResult] = useState<GameResult | null>(null);
  const [restoring, setRestoring] = useState(true);

  // 加载帮助文档
  useEffect(() => {
    if (showHelp && !helpContent) {
      fetch(`${API_BASE}/api/help`)
        .then((r) => r.json())
        .then((d) => setHelpContent(d.content))
        .catch(() => setHelpContent("加载失败"));
    }
  }, [showHelp, helpContent]);

  // 页面加载时尝试恢复游戏状态
  useEffect(() => {
    const restore = async () => {
      const sid = getSessionId();
      if (sid) {
        try {
          const status = await getGameStatus();
          if (status && status.remaining > 0) {
            setGameState({
              success: true,
              session_id: sid,
              riddle_id: status.riddle_id,
              surface: status.surface,
              difficulty: status.difficulty,
              remaining: status.remaining,
            });
            const saved = loadMessages(sid);
            if (saved.length > 0) {
              setMessages(saved);
            }
          } else {
            clearSession();
          }
        } catch {
          clearSession();
        }
      }
      setRestoring(false);
    };
    restore();
  }, []);

  // 聊天记录变化时持久化
  useEffect(() => {
    if (gameState?.session_id && messages.length > 0) {
      saveMessages(gameState.session_id, messages);
    }
  }, [messages, gameState?.session_id]);

  // 监听剩余次数，用完时自动显示游戏结束
  useEffect(() => {
    if (gameState && gameState.remaining <= 0 && !gameResult) {
      // 获取最终状态（包含汤底）
      getGameStatus().then((status) => {
        const bottom = status?.bottom || "（汤底未知）";
        setGameResult({ won: false, bottom });
        setMessages((prev) => [
          ...prev,
          { role: "ai", content: `❌ 游戏结束！你已经用完了所有提问次数。\n\n汤底是：${bottom}` },
        ]);
      });
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gameState?.remaining, gameResult]);

  const resetGame = useCallback(() => {
    if (gameState?.session_id) {
      clearMessages(gameState.session_id);
    }
    clearSession();
    setGameState(null);
    setMessages([]);
    setLastToolCall(null);
    setGameResult(null);
  }, [gameState?.session_id]);

  const handleStartGame = async () => {
    setIsLoading(true);
    // 清除旧状态
    resetGame();
    try {
      const state = await startGame(difficulty, creativeMode);
      if (state.success) {
        setGameState(state);
        // 显示原创模式降级提示
        if (state._notice) {
          setMessages([{ role: "ai", content: `ℹ️ ${state._notice}` }]);
        }
      } else {
        alert(state.message || "开始游戏失败");
      }
    } catch (e) {
      console.error("startGame error:", e);
      alert(`后端连接失败: ${(e as any)?.message || "未知错误"}\n请确保 FastAPI 服务已启动 (python main.py)`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRequestHint = async () => {
    if (!gameState || gameResult) return;
    if (gameState.remaining <= 0) {
      alert("已经没有剩余次数了！");
      return;
    }
    setIsLoading(true);
    try {
      const res = await requestHint(1);
      setMessages((prev) => [
        ...prev,
        { role: "player", content: "【请求提示】" },
        { role: "ai", content: `💡 提示：${res.hint}` },
      ]);
      setGameState((prev) =>
        prev ? { ...prev, remaining: res.remaining } : null
      );
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "ai", content: "获取提示失败，请重试" },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSend = async (text: string, mode: SendMode) => {
    if (!gameState || gameResult) {
      alert("游戏已结束，请点击「🔄 新游戏」开始新的游戏");
      return;
    }

    if (mode === "answer") {
      // 提交答案
      setMessages((prev) => [...prev, { role: "player", content: `【提交答案】${text}` }]);
      setIsLoading(true);
      try {
        const res: AnswerResponse = await submitAnswer(text);
        setMessages((prev) => [
          ...prev,
          { role: "ai", content: res.message },
        ]);
        setGameState((prev) =>
          prev ? { ...prev, remaining: res.remaining } : null
        );
        if (res.correct && res.bottom) {
          setGameResult({ won: true, bottom: res.bottom });
          setMessages((prev) => [
            ...prev,
            { role: "ai", content: `🍲 汤底：${res.bottom}` },
          ]);
        }
      } catch {
        setMessages((prev) => [
          ...prev,
          { role: "ai", content: "提交答案出错，请重试" },
        ]);
      } finally {
        setIsLoading(false);
      }
    } else {
      // 提问
      if (gameState.remaining <= 0) {
        alert("已经没有剩余次数了！");
        return;
      }
      setMessages((prev) => [...prev, { role: "player", content: text }]);
      setIsLoading(true);
      try {
        const res: AskResponse = await askQuestion(text);
        setMessages((prev) => [...prev, { role: "ai", content: res.answer }]);
        setLastToolCall(res.tool_call);
        setGameState((prev) =>
          prev
            ? { ...prev, remaining: res.remaining }
            : null
        );

        // 游戏结束检查由 useEffect 处理
      } catch {
        setMessages((prev) => [
          ...prev,
          { role: "ai", content: "出错了，请重试" },
        ]);
      } finally {
        setIsLoading(false);
      }
    }
  };

  if (restoring) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-[var(--color-muted)]">恢复游戏中...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col">
      {/* 头部导航 */}
      <header
        className="sticky top-0 z-40 border-b"
        style={{
          backgroundColor: "var(--color-canvas)",
          borderColor: "var(--color-hairline)",
        }}
      >
        <div className="max-w-3xl mx-auto px-6 h-16 flex justify-between items-center">
          <h1
            className="text-2xl tracking-tight"
            style={{ fontFamily: "Cormorant Garamond, serif" }}
          >
            🐢 海龟汤
          </h1>
          <div className="flex items-center gap-3">
            <ModeSwitch enabled={creativeMode} onChange={setCreativeMode} />
            <button
              onClick={() => setShowHelp(true)}
              className="btn-secondary text-sm"
            >
              ❓ 帮助
            </button>
          </div>
        </div>
      </header>

      {/* 主内容 */}
      <main className="flex-1 max-w-3xl w-full mx-auto px-6 py-8 flex flex-col">
        {/* 开始游戏 - 未开始状态 */}
        {!gameState && (
          <div className="flex-1 flex flex-col items-center justify-center gap-8 py-16">
            <div className="text-center">
              <h2
                className="text-5xl mb-4"
                style={{
                  fontFamily: "Cormorant Garamond, serif",
                  letterSpacing: "-0.02em",
                }}
              >
                推理游戏
              </h2>
              <p className="text-[var(--color-muted)] text-base">
                AI 出题，你来推理。揭示汤底真相。
              </p>
            </div>

            {/* 难度选择 */}
            <div className="flex flex-col items-center gap-4 w-full" style={{ maxWidth: "400px" }}>
              <p className="text-sm text-[var(--color-muted)] tracking-wide">
                选择难度
              </p>
              <div className="flex gap-2 w-full">
                {(["easy", "medium", "hard"] as Difficulty[]).map((d) => (
                  <button
                    key={d}
                    onClick={() => setDifficulty(d)}
                    className={`flex-1 py-2 rounded-lg text-sm font-medium transition-colors border ${
                      difficulty === d
                        ? "border-[var(--color-primary)] bg-[var(--color-primary)] text-[var(--color-on-primary)]"
                        : "border-[var(--color-hairline)] bg-[var(--color-surface-card)] text-[var(--color-body)] hover:bg-[var(--color-surface-cream-strong)]"
                    }`}
                  >
                    {DIFFICULTY_LABELS[d]}
                  </button>
                ))}
              </div>
              <button
                onClick={handleStartGame}
                disabled={isLoading}
                className="btn-primary px-10 py-3 text-base w-full"
              >
                {isLoading ? "加载中..." : "开始游戏"}
              </button>
            </div>

            {/* 装饰性卡片 */}
            <div
              className="card-surface w-full text-center mt-8 px-10 py-8"
              style={{ maxWidth: "680px" }}
            >
              <p
                className="text-base leading-relaxed"
                style={{ color: "var(--color-muted)", wordBreak: "break-word" }}
              >
                海龟汤是一种推理问答游戏。由出题者讲述一个不完整的故事（汤面），玩家通过不断提问来还原真相（汤底）。
              </p>
              <div className="mt-6 flex justify-center gap-4 flex-wrap">
                <span className="badge-pill">是</span>
                <span className="badge-pill">不是</span>
                <span className="badge-pill">是也不是</span>
                <span className="badge-pill">不重要</span>
              </div>
            </div>
          </div>
        )}

        {/* 游戏状态栏 */}
        {gameState && (
          <div
            className="mb-6 pb-4 border-b"
            style={{ borderColor: "var(--color-hairline-soft)" }}
          >
            <GameStatus
              difficulty={gameState.difficulty}
              remaining={gameState.remaining}
              questionCount={messages.filter((m) => m.role === "player" && !m.content.startsWith("【")).length}
            />
          </div>
        )}

        {/* 汤面卡片 */}
        {gameState && (
          <div className="mb-6">
            <RiddleCard
              surface={gameState.surface}
              difficulty={gameState.difficulty}
            />
          </div>
        )}

        {/* 聊天窗口 */}
        {gameState && <ChatWindow messages={messages} />}

        {/* 工具调用可视化 */}
        {lastToolCall && (
          <div className="mt-4">
            <ToolCallVisual toolCall={lastToolCall} />
          </div>
        )}

        {/* 游戏结果 */}
        {gameResult && (
          <div
            className="mt-6 p-6 rounded-xl text-center"
            style={{
              backgroundColor: gameResult.won
                ? "rgba(93, 184, 166, 0.1)"
                : "rgba(204, 120, 92, 0.1)",
              border: `1px solid ${gameResult.won ? "#5db8a6" : "#cc785c"}`,
            }}
          >
            <p className="text-lg font-medium mb-2">
              {gameResult.won ? "🎉 恭喜通关！" : "💔 游戏结束"}
            </p>
            {gameResult.won && (
              <p className="text-sm text-[var(--color-muted)] mb-4">
                汤底：{gameResult.bottom}
              </p>
            )}
            <button onClick={handleStartGame} className="btn-primary">
              🔄 再来一局
            </button>
          </div>
        )}

        {/* 输入区域 */}
        {gameState && !gameResult && (
          <div
            className="mt-6 pt-4 border-t flex flex-col gap-3"
            style={{ borderColor: "var(--color-hairline)" }}
          >
            <div className="flex gap-3 items-center">
              <button
                onClick={handleStartGame}
                className="btn-secondary text-sm"
              >
                🔄 新游戏
              </button>
              <button
                onClick={handleRequestHint}
                disabled={isLoading || gameState.remaining <= 0}
                className="btn-secondary text-sm"
                title="消耗1次机会获取提示"
              >
                💡 提示
              </button>
            </div>
            <AnswerInput
              onSend={handleSend}
              disabled={isLoading || gameState.remaining <= 0}
            />
          </div>
        )}
      </main>

      {/* 帮助弹窗 */}
      <HelpPanel
        isOpen={showHelp}
        onClose={() => setShowHelp(false)}
        content={helpContent}
      />
    </div>
  );
}
