# -*- coding: utf-8 -*-
"""游戏核心逻辑 - 支持多会话管理"""

import json
import random
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).parent.parent
PUZZLES_PATH = BASE_DIR / "data" / "puzzles.json"

# 对话历史最大保留轮数（每轮 = user + assistant 各一条）
MAX_CONVERSATION_HISTORY = 20


class GameState:
    """单局游戏状态"""

    def __init__(self, riddle_id: int, surface: str, bottom: str, difficulty: str, remaining: int):
        self.riddle_id = riddle_id
        self.surface = surface
        self.bottom = bottom
        self.difficulty = difficulty
        self.remaining = remaining
        self.question_count = 0

    def to_dict(self, include_bottom: bool = False):
        """导出为字典。默认不暴露 bottom 防止答案泄露。"""
        result = {
            "riddle_id": self.riddle_id,
            "surface": self.surface,
            "difficulty": self.difficulty,
            "remaining": self.remaining,
            "question_count": self.question_count,
        }
        if include_bottom:
            result["bottom"] = self.bottom
        return result


class GameSession:
    """单个游戏会话，包含状态 + 对话历史"""

    def __init__(self, session_id: str, game_state: GameState):
        self.session_id = session_id
        self.game_state = game_state
        self.conversation_history: list[dict] = []
        self.created_at = datetime.now(timezone.utc)
        self.last_active_at = datetime.now(timezone.utc)

    def add_message(self, role: str, content: str):
        """添加一条对话消息，并裁剪过长历史"""
        self.conversation_history.append({"role": role, "content": content})
        # 保留最近 MAX_CONVERSATION_HISTORY 轮（每轮2条消息）
        max_messages = MAX_CONVERSATION_HISTORY * 2
        if len(self.conversation_history) > max_messages:
            self.conversation_history = self.conversation_history[-max_messages:]
        self.last_active_at = datetime.now(timezone.utc)

    def get_history(self) -> list[dict]:
        """获取当前对话历史的副本"""
        return list(self.conversation_history)


class SessionManager:
    """会话管理器 - 支持多玩家并行游戏"""

    def __init__(self):
        self.puzzles: list = []
        self.sessions: dict[str, GameSession] = {}
        self._load_puzzles()

    def _load_puzzles(self):
        """加载题库"""
        with open(PUZZLES_PATH, "r", encoding="utf-8") as f:
            self.puzzles = json.load(f)
        print(f"✅ 题库加载完成，共 {len(self.puzzles)} 道题目")

    def _create_session_id(self) -> str:
        """生成唯一会话 ID"""
        return uuid.uuid4().hex[:16]

    def _get_or_raise(self, session_id: str) -> GameSession:
        """获取会话，不存在则抛出异常"""
        session = self.sessions.get(session_id)
        if not session:
            raise ValueError("会话不存在或已过期，请重新开始游戏")
        return session

    def start_game(self, difficulty: str = None, creative_mode: bool = False) -> dict:
        """
        开始新游戏

        Args:
            difficulty: 难度筛选 (easy/medium/hard)
            creative_mode: 是否原创模式

        Returns:
            {"session_id": str, "riddle_id": int, "surface": str,
             "remaining": int, "difficulty": str}
        """
        session_id = self._create_session_id()

        if creative_mode:
            puzzle = self._create_creative_riddle(difficulty)
            if "error" in puzzle:
                # 降级：从题库随机选题
                puzzle = self._pick_random_puzzle(difficulty)
                puzzle["_creative_fallback"] = True
        else:
            puzzle = self._pick_random_puzzle(difficulty)

        # 剩余次数
        remaining_map = {"easy": 8, "medium": 6, "hard": 4}
        remaining = remaining_map.get(puzzle.get("difficulty", "medium"), 6)

        game_state = GameState(
            riddle_id=puzzle.get("id", 0),
            surface=puzzle["surface"],
            bottom=puzzle["bottom"],
            difficulty=puzzle.get("difficulty", "medium"),
            remaining=remaining,
        )

        session = GameSession(session_id, game_state)
        self.sessions[session_id] = session

        result = game_state.to_dict()
        result["session_id"] = session_id
        if creative_mode and puzzle.get("_creative_fallback"):
            result["_notice"] = "原创模式：模型服务暂不可用，已使用题库题目"
        return result

    def _pick_random_puzzle(self, difficulty: str = None) -> dict:
        """从题库随机抽取一道题"""
        candidates = self.puzzles
        if difficulty:
            candidates = [p for p in self.puzzles if p.get("difficulty") == difficulty]
        if not candidates:
            candidates = self.puzzles
        return dict(random.choice(candidates))

    def _create_creative_riddle(self, difficulty: str = "medium") -> dict:
        """
        原创模式：调用模型生成新题目
        失败时返回 {"error": ...}
        """
        from agent.vllm_client import chat
        from agent.prompt import CREATE_RIDDLE_PROMPT

        prompt = CREATE_RIDDLE_PROMPT.format(difficulty=difficulty or "medium")
        messages = [
            {"role": "system", "content": "你是一个海龟汤出题专家。请严格按要求的JSON格式返回。"},
            {"role": "user", "content": prompt},
        ]
        result = chat(messages, max_tokens=512, temperature=0.9)
        content = result.get("content", "")

        if result.get("finish_reason") == "error":
            return {"error": content}

        # 尝试从回复中提取 JSON
        try:
            # 先尝试直接解析
            data = json.loads(content)
            if "surface" in data and "bottom" in data:
                data["id"] = 0
                data["difficulty"] = difficulty or "medium"
                data["hints"] = ["请仔细推理..."]
                data["category"] = "clear"
                data["genre"] = "variation"
                return data
        except json.JSONDecodeError:
            pass

        # 尝试从代码块中提取
        import re
        match = re.search(r'\{[^}]*"surface"[^}]*"bottom"[^}]*\}', content, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                data["id"] = 0
                data["difficulty"] = difficulty or "medium"
                data["hints"] = ["请仔细推理..."]
                data["category"] = "clear"
                data["genre"] = "variation"
                return data
            except json.JSONDecodeError:
                pass

        return {"error": "模型生成题目失败，格式不正确"}

    def get_riddle(self, session_id: str) -> dict:
        """获取当前题目（供工具调用）"""
        session = self._get_or_raise(session_id)
        gs = session.game_state
        return {"id": gs.riddle_id, "surface": gs.surface}

    def judge_question(self, session_id: str, question: str) -> str:
        """
        判断玩家问题

        规则：
        - 是：问题与汤底事实相符
        - 不是：问题与汤底事实不符
        - 是也不是：包含多种可能
        - 不重要：问题与汤底无关
        """
        session = self._get_or_raise(session_id)
        gs = session.game_state

        gs.question_count += 1
        gs.remaining -= 1
        session.last_active_at = datetime.now(timezone.utc)

        # 简单的关键词匹配判断（后续可接入模型提升准确性）
        answer = self._keyword_judge(question, gs.bottom, gs.surface)
        return answer

    def _keyword_judge(self, question: str, bottom: str, surface: str) -> str:
        """
        基于关键词的简单判断逻辑（降级方案）
        核心修复：使用滑动窗口提取所有2-4字子串，避免贪婪匹配导致整个句子作为一个词
        """
        q_clean = question.replace("吗", "").replace("?", "").replace("？", "").replace("吗", "")
        q_lower = q_clean.lower()

        # 检测否定词（先移除疑问结构"是不是/是否"，避免误判）
        negations = ["没有", "不是", "不在", "不会", "不能", "不可", "并未", "不曾", "从不"]
        q_for_negation = q_lower.replace("是不是", "").replace("是否", "")
        has_negation = any(n in q_for_negation for n in negations)

        # 提取所有中文字符，然后用滑动窗口生成2-4字子串
        chars = re.findall(r"[\u4e00-\u9fa5]", q_clean)
        ignore = {"是不是", "有没有", "什么", "怎么", "为什么", "一个", "知道", "认为", "觉得", "如果", "是否"}
        q_meaningful = set()
        for i in range(len(chars)):
            for j in range(i + 2, min(i + 5, len(chars) + 1)):
                word = "".join(chars[i:j])
                if word not in ignore and len(word) >= 2:
                    q_meaningful.add(word)
        q_meaningful = list(q_meaningful)

        # 同时匹配 bottom（汤底）和 surface（汤面）
        matched_bottom = sum(1 for s in q_meaningful if s in bottom)
        matched_surface = sum(1 for s in q_meaningful if s in surface)

        # 规则1：同时命中汤面和汤底核心 → "是"
        if matched_surface >= 1 and matched_bottom >= 2:
            return "是" if not has_negation else "不是"

        # 规则2：命中汤底核心 ≥2 次 → "是"
        if matched_bottom >= 2:
            return "是" if not has_negation else "不是"

        # 规则3：命中汤底1次 → "是也不是"
        if matched_bottom == 1:
            return "是也不是"

        # 规则4：只命中汤面（已知信息）→ "是也不是"（方向相关但无法确认）
        if matched_surface >= 1:
            return "是也不是"

        # 规则5：完全没有命中 → 根据问题类型给出不同回答，避免总是"不是"
        if any(w in q_lower for w in ["谁", "哪里", "什么", "为什么", "怎么"]):
            return "不重要"
        if random.random() < 0.3:
            return "不重要"
        return "不是"


    def check_answer(self, session_id: str, answer: str) -> dict:
        """验证最终答案"""
        session = self._get_or_raise(session_id)
        gs = session.game_state

        bottom = gs.bottom.lower()
        player_answer = answer.lower().strip()

        # 简单匹配：答案中包含汤底的核心关键词即算对
        keywords = self._extract_core_keywords(gs.bottom)

        matched = sum(1 for kw in keywords if kw in player_answer)
        correct = matched >= 1  # 至少匹配1个核心词就算对

        if correct:
            feedback = "🎉 恭喜答对！你真是个推理大师！"
        else:
            feedback = "❌ 答案不对，继续加油！"

        return {"correct": correct, "feedback": feedback}

    def _extract_core_keywords(self, text: str) -> list:
        """提取核心关键词 - 提取2-4字的独立词语"""
        # 停用词
        stop_words = {
            "的", "是", "了", "在", "和", "与", "有", "一个", "我", "他", "她", "它",
            "们", "这", "那", "都", "被", "把", "来", "去", "到", "为", "上", "下",
            "中", "内", "外", "前", "后", "里", "时", "会", "能", "就", "也", "很",
            "要", "可", "但", "而", "而且", "但是", "因为", "所以", "如果", "虽然",
            "自己", "什么", "怎么", "为什么", "是不是", "有没有", "吗", "呢", "吧", "啊",
            "然后", "但是", "所以", "因为", "可以", "没有", "一下", "什么", "怎么",
            "自己", "别人", "大家", "这里", "那里", "这么", "那么", "一定", "可能",
        }

        # 提取连续2-4个汉字的词（而非长句子）
        words = re.findall(r"[\u4e00-\u9fa5]{2,4}", text)
        filtered = [w for w in words if w not in stop_words]

        # 去重
        seen = set()
        result = []
        for w in filtered:
            if w not in seen:
                seen.add(w)
                result.append(w)

        return result

    def get_hint(self, session_id: str, level: int = 1) -> dict:
        """获取提示"""
        session = self._get_or_raise(session_id)
        gs = session.game_state

        gs.remaining -= 1
        session.last_active_at = datetime.now(timezone.utc)

        hints = [
            "这是一个有故事背景的情况",
            "需要仔细思考人物动机",
            "可能和某个关键事件有关",
        ]

        # 汤底本身包含的关键词提示
        bottom_keywords = ["时间", "地点", "人物", "原因", "结果"]
        kw_hint = None
        for kw in bottom_keywords:
            if kw in gs.bottom:
                kw_hint = f"可能和「{kw}」有关"
                break

        if kw_hint:
            hints[0] = kw_hint

        idx = min(level - 1, len(hints) - 1)
        return {"hint": hints[idx], "remaining": gs.remaining}

    def get_status(self, session_id: str) -> dict:
        """获取当前游戏状态。次数用完时返回汤底。"""
        session = self.sessions.get(session_id)
        if not session:
            return {"remaining": 0, "difficulty": None, "question_count": 0}
        gs = session.game_state
        result = {
            "remaining": gs.remaining,
            "difficulty": gs.difficulty,
            "question_count": gs.question_count,
            "surface": gs.surface,
            "riddle_id": gs.riddle_id,
        }
        # 游戏结束（次数用完）时返回汤底
        if gs.remaining <= 0:
            result["bottom"] = gs.bottom
        return result

    def cleanup_expired_sessions(self, max_age_minutes: int = 60):
        """清理过期会话（可选，可定时调用）"""
        now = datetime.now(timezone.utc)
        expired = [
            sid for sid, s in self.sessions.items()
            if now - s.last_active_at > timedelta(minutes=max_age_minutes)
        ]
        for sid in expired:
            del self.sessions[sid]

    def add_message(self, session_id: str, role: str, content: str):
        """向指定会话添加对话消息"""
        session = self.sessions.get(session_id)
        if session:
            session.add_message(role, content)

    def get_history(self, session_id: str) -> list[dict]:
        """获取指定会话的对话历史"""
        session = self.sessions.get(session_id)
        return session.get_history() if session else []


# 全局会话管理器实例
session_manager = SessionManager()
