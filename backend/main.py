# -*- coding: utf-8 -*-
"""FastAPI 主入口 - 支持多会话管理"""

import os
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent.game import session_manager

app = FastAPI(title="海龟汤 Agent API", version="2.0.0")

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# LLaMA Factory API 配置
LLF_BASE_URL = os.environ.get("LLF_BASE_URL", "http://localhost:8001")


# ============ 请求/响应模型 ============

class StartGameRequest(BaseModel):
    difficulty: str = None
    creative_mode: bool = False


class AskRequest(BaseModel):
    question: str


class AnswerRequest(BaseModel):
    answer: str


class HintRequest(BaseModel):
    hint_level: int = 1


# ============ 辅助函数 ============

def _get_session_id(x_session_id: str = Header(None)) -> str:
    """从 Header 获取 session_id，如果不存在则报错"""
    if not x_session_id:
        raise HTTPException(status_code=400, detail="缺少 X-Session-ID Header，请先调用 /api/game/start")
    return x_session_id


# ============ API 路由 ============

@app.get("/")
def root():
    return {
        "message": "🐢 海龟汤 Agent API",
        "version": "2.0.0",
        "llf_url": LLF_BASE_URL,
        "features": ["multi-session", "conversation-history", "creative-mode"],
    }


@app.post("/api/game/start")
def start_game(req: StartGameRequest):
    """开始新游戏"""
    result = session_manager.start_game(req.difficulty, req.creative_mode)
    if "error" in result:
        return {"success": False, "message": result["error"]}
    return {"success": True, **result}


@app.post("/api/game/ask")
def ask_question(req: AskRequest, x_session_id: str = Header(None)):
    """玩家提问 - 使用模型判断（支持对话历史）"""
    from agent.vllm_client import chat_with_tool, parse_tool_call, execute_tool
    import json

    session_id = _get_session_id(x_session_id)

    # 获取当前会话的对话历史
    conversation_history = session_manager.get_history(session_id)

    result = chat_with_tool(req.question, conversation_history, session_manager, session_id)
    tool_call_str = result["tool_call_str"]

    # 记录本轮对话到历史
    session_manager.add_message(session_id, "user", req.question)

    # 如果有工具调用，使用工具返回的结果
    if tool_call_str and " → " in tool_call_str:
        tool_result_str = tool_call_str.split(" → ")[-1]
        try:
            result_data = json.loads(tool_result_str)
            if isinstance(result_data, dict) and "response" in result_data:
                answer = result_data["response"]
            else:
                answer = result["reply"]
        except (json.JSONDecodeError, ValueError):
            answer = result["reply"]
    elif result["reply"] in ["是", "不是", "是也不是", "不重要"]:
        # 模型直接回答了四种结果之一，直接使用
        answer = result["reply"]
        tool_call_str = f"ai_direct_answer → {answer}"
    else:
        # 没有有效回答，降级到规则判断
        answer = session_manager.judge_question(session_id, req.question)
        tool_call_str = f"judge_question(question='{req.question}') → {answer}"

    # 记录 AI 回复到历史
    session_manager.add_message(session_id, "assistant", answer)

    status = session_manager.get_status(session_id)
    return {
        "answer": answer,
        "remaining": status["remaining"],
        "tool_call": tool_call_str,
    }


@app.post("/api/game/answer")
def submit_answer(req: AnswerRequest, x_session_id: str = Header(None)):
    """提交答案 - 优先使用 AI 语义判断，降级到关键词匹配"""
    from agent.vllm_client import chat
    import json

    session_id = _get_session_id(x_session_id)
    session = session_manager.sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=400, detail="会话不存在")

    bottom = session.game_state.bottom
    player_answer = req.answer

    # 尝试用 AI 模型做语义判断
    correct = False
    ai_judged = False
    try:
        judge_prompt = f"""你是海龟汤游戏的裁判。判断玩家答案是否与汤底核心意思一致（允许同义词和不同表达方式）。

汤底：{bottom}
玩家答案：{player_answer}

如果核心意思相符，只回答"正确"。
如果完全不符，只回答"错误"。
不要解释。"""
        result = chat([{"role": "user", "content": judge_prompt}], max_tokens=20, temperature=0.1)
        ai_reply = result.get("content", "").strip().lower()
        if "正确" in ai_reply or ai_reply == "正确":
            correct = True
            ai_judged = True
        elif "错误" in ai_reply or ai_reply == "错误":
            correct = False
            ai_judged = True
    except Exception:
        pass

    # AI 判断失败时，降级到关键词匹配
    if not ai_judged:
        tool_result = session_manager.check_answer(session_id, player_answer)
        correct = tool_result.get("correct", False)

    # 记录对话历史
    session_manager.add_message(session_id, "user", f"【提交答案】{player_answer}")
    feedback = "🎉 恭喜答对！你真是个推理大师！" if correct else "❌ 答案不对，继续加油！"
    session_manager.add_message(session_id, "assistant", feedback)

    status = session_manager.get_status(session_id)
    return {
        "correct": correct,
        "bottom": session.game_state.bottom if correct else None,
        "message": feedback,
        "remaining": status["remaining"],
        "tool_call": f"ai_judge(answer='{player_answer}') → {'正确' if correct else '错误'}" if ai_judged else f"keyword_check(answer='{player_answer}') → {'正确' if correct else '错误'}",
    }


@app.post("/api/game/hint")
def request_hint(req: HintRequest, x_session_id: str = Header(None)):
    """使用提示"""
    from agent.vllm_client import execute_tool
    import json

    session_id = _get_session_id(x_session_id)

    tool_result = execute_tool("give_hint", {"hint_level": req.hint_level}, session_manager, session_id)
    try:
        hint_data = json.loads(tool_result)
        hint = hint_data.get("hint", tool_result)
    except:
        hint = tool_result

    # 记录对话历史
    session_manager.add_message(session_id, "user", "【请求提示】")
    session_manager.add_message(session_id, "assistant", f"💡 提示：{hint}")

    status = session_manager.get_status(session_id)
    return {
        "hint": hint,
        "remaining": status["remaining"],
        "tool_call": f"give_hint(hint_level={req.hint_level}) → {tool_result}",
    }


@app.get("/api/game/status")
def get_status(session_id: str):
    """获取游戏状态"""
    return session_manager.get_status(session_id)


@app.get("/api/help")
def get_help():
    """获取帮助文档"""
    from pathlib import Path
    help_path = Path(__file__).parent / "data" / "help.md"
    with open(help_path, "r", encoding="utf-8") as f:
        content = f.read()
    return {"content": content}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
