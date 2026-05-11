# -*- coding: utf-8 -*-
"""LLaMA Factory 模型客户端 - 调用微调后的 Qwen3-4B"""

import json
import os
import re
from typing import Optional

import httpx

LLF_BASE_URL = os.environ.get("LLF_BASE_URL", "http://localhost:8001")
MODEL_NAME = os.environ.get("LLF_MODEL_NAME", "qwen3-toolcall")

# Tool calling 最大循环轮次，防止模型异常导致无限循环
MAX_TOOL_CALL_ROUNDS = 5

# ============ 工具定义 ============

TOOLS_JSON = json.dumps([
    {
        "type": "function",
        "function": {
            "name": "get_riddle",
            "description": "从题库随机抽取一道海龟汤题目。参数: difficulty (可选, easy/medium/hard)",
            "parameters": {
                "type": "object",
                "properties": {
                    "difficulty": {
                        "type": "string",
                        "enum": ["easy", "medium", "hard"],
                        "description": "难度筛选"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "judge_question",
            "description": "判断玩家问题与当前汤底的匹配关系。参数: question (玩家的问题)。返回: 是/不是/是也不是/不重要",
            "parameters": {
                "type": "object",
                "required": ["question"],
                "properties": {
                    "question": {"type": "string", "description": "玩家的问题"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_final_answer",
            "description": "验证玩家提交的最终答案。参数: answer (玩家提交的答案)。返回: correct (bool), feedback (str)",
            "parameters": {
                "type": "object",
                "required": ["answer"],
                "properties": {
                    "answer": {"type": "string", "description": "玩家提交的答案"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "give_hint",
            "description": "提供提示帮助玩家推理。参数: hint_level (1-3)",
            "parameters": {
                "type": "object",
                "properties": {
                    "hint_level": {"type": "integer", "description": "提示级别 1-3"}
                }
            }
        }
    },
], ensure_ascii=False)


# ============ System Prompt ============

GAME_SYSTEM_PROMPT = f"""你是一个海龟汤游戏的主持人 AI。

游戏规则：
- 玩家提问（问句）时：用「是」「不是」「是也不是」「不重要/与此无关」回答
- 玩家提交答案时（陈述句，包含"因为"、"答案是"等）：必须调用 check_final_answer 工具验证
- 不要主动给提示，不要透露汤底信息

可用工具：
{TOOLS_JSON}

判断问题（问句）：[TOOL_CALL]{{"name": "judge_question", "arguments": {{"question": "玩家的提问"}}}}[/TOOL_CALL]

验证答案（陈述句）：[TOOL_CALL]{{"name": "check_final_answer", "arguments": {{"answer": "玩家提交的答案"}}}}[/TOOL_CALL]
"""


# ============ Chat API ============

def chat(messages: list, max_tokens: int = 256, temperature: float = 0.3) -> dict:
    """调用 LLaMA Factory Chat API"""
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": 0.9,
    }

    try:
        with httpx.Client(timeout=180.0, trust_env=False) as client:
            response = client.post(
                f"{LLF_BASE_URL}/v1/chat/completions",
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()
            result = response.json()

            choices = result.get("choices", [])
            if not choices:
                return {"content": "模型返回为空", "finish_reason": "empty"}

            choice = choices[0]
            message = choice.get("message", {})
            return {
                "content": message.get("content", ""),
                "finish_reason": choice.get("finish_reason", ""),
            }

    except httpx.ConnectError:
        return {"content": f"错误：无法连接到 {LLF_BASE_URL}，请确保 LLaMA Factory API 已启动", "finish_reason": "error"}
    except Exception as e:
        return {"content": f"错误：{str(e)}", "finish_reason": "error"}


def parse_tool_call(text: str) -> Optional[dict]:
    """从模型回复中解析工具调用"""
    # 匹配 [TOOL_CALL]...[/TOOL_CALL] 格式
    pattern = r'\[TOOL_CALL\]\s*(.+?)\s*\[/TOOL_CALL\]'
    match = re.search(pattern, text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # 也支持普通 JSON 格式
    try:
        data = json.loads(text)
        if "name" in data and "arguments" in data:
            return data
    except json.JSONDecodeError:
        pass

    return None


def _make_judge_response(answer: str) -> str:
    """根据判断结果生成自然语言回应"""
    responses = {
        "是": "是的，这个问题与汤底事实相符。",
        "不是": "不是，这个问题与汤底事实不符。",
        "是也不是": "这个问题与汤底有关，但并非直接或完全明确。你可以继续提问，以进一步缩小范围。",
        "不重要": "这个问题与汤底关系不大，不是推理的关键。",
    }
    return responses.get(answer, "请继续提问。")


def execute_tool(tool_name: str, tool_args: dict, session_manager, session_id: str) -> str:
    """执行工具调用（适配 SessionManager）"""

    if tool_name == "get_riddle":
        result = session_manager.get_riddle(session_id)
        return json.dumps(result, ensure_ascii=False)

    elif tool_name == "judge_question":
        question = tool_args.get("question", "")
        result = session_manager.judge_question(session_id, question)
        return json.dumps({
            "answer": result,
            "response": _make_judge_response(result)
        }, ensure_ascii=False)

    elif tool_name == "check_final_answer":
        result = session_manager.check_answer(session_id, tool_args.get("answer", ""))
        return json.dumps(result, ensure_ascii=False)

    elif tool_name == "give_hint":
        result = session_manager.get_hint(session_id, tool_args.get("hint_level", 1))
        return json.dumps(result, ensure_ascii=False)

    else:
        return f"未知工具: {tool_name}"


def _build_system_prompt(surface: str, bottom: str) -> str:
    """构建包含题目上下文的 system prompt"""
    return f"""你是海龟汤游戏的主持人 AI。

当前题目信息（仅供你判断使用，不要透露给玩家）：
- 汤面（题目）：{surface}
- 汤底（真相）：{bottom}

判断规则：
- 玩家问题与汤底事实相符 → 回答"是"
- 玩家问题与汤底事实不符 → 回答"不是"
- 问题部分正确但有多种可能 → 回答"是也不是"
- 问题与汤底完全无关 → 回答"不重要"

重要：
- 你只能回答「是」「不是」「是也不是」「不重要」这四种结果
- 不要主动给提示，不要透露汤底信息
- 不要解释原因，只给出判断结果
"""


def chat_with_tool(
    user_message: str,
    conversation_history: list,
    session_manager,
    session_id: str,
    max_rounds: int = MAX_TOOL_CALL_ROUNDS,
) -> dict:
    """
    带工具调用的对话流程：
    1. 发送用户消息给模型
    2. 如果模型要求调用工具，执行工具并把结果告诉模型
    3. 返回最终回复

    Args:
        user_message: 用户输入
        conversation_history: 历史对话记录
        session_manager: 会话管理器实例
        session_id: 当前会话 ID
        max_rounds: 最大工具调用轮次，防止死循环
    """
    # 获取当前游戏上下文
    session = session_manager.sessions.get(session_id)
    if session:
        gs = session.game_state
        system_prompt = _build_system_prompt(gs.surface, gs.bottom)
    else:
        system_prompt = GAME_SYSTEM_PROMPT

    # 构建消息
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(conversation_history)
    messages.append({"role": "user", "content": user_message})

    tool_call_strs = []
    rounds = 0

    # 第一轮
    result = chat(messages)
    model_output = result["content"]

    # 检查是否有工具调用
    tool_call = parse_tool_call(model_output)

    while tool_call and rounds < max_rounds:
        rounds += 1
        tool_name = tool_call.get("name", "")
        tool_args = tool_call.get("arguments", {})

        # 记录工具调用链
        tool_result = execute_tool(tool_name, tool_args, session_manager, session_id)
        tool_call_strs.append(
            f"{tool_name}({json.dumps(tool_args, ensure_ascii=False)}) → {tool_result}"
        )

        # 把工具调用和结果加入对话
        messages.append({
            "role": "assistant",
            "content": model_output
        })
        messages.append({
            "role": "tool",
            "content": f"工具 {tool_name} 返回: {tool_result}"
        })

        # 继续获取模型回复
        result = chat(messages)
        model_output = result["content"]
        tool_call = parse_tool_call(model_output)

    # 如果是因为达到最大轮次而退出，给出提示
    if tool_call and rounds >= max_rounds:
        model_output = "系统处理中，请稍后再试。"

    return {
        "reply": model_output,
        "tool_call_str": " → ".join(tool_call_strs) if tool_call_strs else "",
    }
