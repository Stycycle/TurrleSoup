export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const SESSION_KEY = "turtle-soup-session-id";
const MESSAGES_KEY = "turtle-soup-messages";

export interface GameState {
  riddle_id: number;
  surface: string;
  bottom?: string;
  difficulty: string;
  remaining: number;
  question_count?: number;
}

export interface StartResponse {
  success: boolean;
  session_id: string;
  riddle_id: number;
  surface: string;
  difficulty: string;
  remaining: number;
  message?: string;
  _notice?: string;
}

export interface AskResponse {
  answer: string;
  remaining: number;
  tool_call: string;
}

export interface AnswerResponse {
  correct: boolean;
  bottom: string | null;
  message: string;
  remaining: number;
}

export interface HintResponse {
  hint: string;
  remaining: number;
}

export interface GameStatus {
  remaining: number;
  difficulty: string;
  question_count: number;
  surface: string;
  riddle_id: number;
  bottom?: string;
}

// ============ Session ID 管理 ============

export function getSessionId(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(SESSION_KEY);
}

export function setSessionId(id: string) {
  if (typeof window !== "undefined") {
    localStorage.setItem(SESSION_KEY, id);
  }
}

export function clearSession() {
  if (typeof window !== "undefined") {
    localStorage.removeItem(SESSION_KEY);
    localStorage.removeItem(MESSAGES_KEY);
  }
}

// ============ 聊天记录持久化 ============

export interface Message {
  role: "player" | "ai";
  content: string;
}

export function saveMessages(sessionId: string, messages: Message[]) {
  if (typeof window === "undefined") return;
  localStorage.setItem(`${MESSAGES_KEY}:${sessionId}`, JSON.stringify(messages));
}

export function loadMessages(sessionId: string): Message[] {
  if (typeof window === "undefined") return [];
  const raw = localStorage.getItem(`${MESSAGES_KEY}:${sessionId}`);
  return raw ? JSON.parse(raw) : [];
}

export function clearMessages(sessionId: string) {
  if (typeof window !== "undefined") {
    localStorage.removeItem(`${MESSAGES_KEY}:${sessionId}`);
  }
}

// ============ API 调用 ============

function getHeaders(): Record<string, string> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const sid = getSessionId();
  if (sid) {
    headers["X-Session-ID"] = sid;
  }
  return headers;
}

export async function startGame(
  difficulty?: string,
  creativeMode = false
): Promise<StartResponse> {
  const res = await fetch(`${API_BASE}/api/game/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ difficulty, creative_mode: creativeMode }),
  });
  const data = await res.json();
  if (data.success && data.session_id) {
    setSessionId(data.session_id);
  }
  return data;
}

export async function askQuestion(question: string): Promise<AskResponse> {
  const res = await fetch(`${API_BASE}/api/game/ask`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ question }),
  });
  return res.json();
}

export async function submitAnswer(answer: string): Promise<AnswerResponse> {
  const res = await fetch(`${API_BASE}/api/game/answer`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ answer }),
  });
  return res.json();
}

export async function requestHint(level = 1): Promise<HintResponse> {
  const res = await fetch(`${API_BASE}/api/game/hint`, {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ hint_level: level }),
  });
  return res.json();
}

export async function getGameStatus(): Promise<GameStatus | null> {
  const sid = getSessionId();
  if (!sid) return null;
  const res = await fetch(`${API_BASE}/api/game/status?session_id=${encodeURIComponent(sid)}`);
  return res.json();
}

export async function getHelp(): Promise<string> {
  const res = await fetch(`${API_BASE}/api/help`);
  const data = await res.json();
  return data.content;
}
