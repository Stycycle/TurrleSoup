# -*- coding: utf-8 -*-
"""工具定义 - 适配 SessionManager"""

from typing import Literal


def get_riddle(session_manager, session_id: str, difficulty: Literal["easy", "medium", "hard"] = None) -> dict:
    """
    从题库随机抽取一道题目

    Args:
        session_manager: 会话管理器实例
        session_id: 当前会话 ID
        difficulty: 难度筛选，可选 easy/medium/hard

    Returns:
        {"id": int, "surface": str, "difficulty": str}
    """
    return session_manager.get_riddle(session_id)


def judge_question(session_manager, session_id: str, question: str) -> str:
    """
    判断玩家问题与汤底的匹配关系

    Args:
        session_manager: 会话管理器实例
        session_id: 当前会话 ID
        question: 玩家的问题

    Returns:
        "是" / "不是" / "是也不是" / "不重要"
    """
    return session_manager.judge_question(session_id, question)


def check_final_answer(session_manager, session_id: str, answer: str) -> dict:
    """
    验证玩家提交的最终答案

    Args:
        session_manager: 会话管理器实例
        session_id: 当前会话 ID
        answer: 玩家提交的答案

    Returns:
        {"correct": bool, "feedback": str}
    """
    return session_manager.check_answer(session_id, answer)


def give_hint(session_manager, session_id: str, hint_level: int = 1) -> dict:
    """
    提供提示

    Args:
        session_manager: 会话管理器实例
        session_id: 当前会话 ID
        hint_level: 提示级别 (1-3)

    Returns:
        {"hint": str}
    """
    return session_manager.get_hint(session_id, hint_level)


def create_riddle(session_manager, difficulty: Literal["easy", "medium", "hard"] = "medium") -> dict:
    """
    原创模式：让AI生成全新题目（已由 SessionManager.start_game 实现）

    Args:
        session_manager: 会话管理器实例
        difficulty: 难度

    Returns:
        {"surface": str, "bottom": str}
    """
    return session_manager._create_creative_riddle(difficulty)
