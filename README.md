# 🐢 海龟汤 (Turtle Soup)

一个基于 LLaMA Factory 微调 Qwen3-4B 模型的中文横向思维推理问答游戏。

## 项目概述

**海龟汤**是一种推理问答游戏：
- AI 主持人讲述一个不完整的故事（**汤面**）
- 玩家通过提出是/否问题来逐步还原真相（**汤底**）
- AI 只能回答四种结果：**是**、**不是**、**是也不是**、**不重要/与此无关**

本项目是一个全栈 Web 应用，使用 Qwen3-4B-Instruct-2507 + LoRA 微调适配器实现 AI 语义判断。

## 技术架构

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐     ┌──────────────┐
│  Next.js 15     │────▶│  FastAPI (Python)│────▶│  LLaMA Factory API  │────▶│ Qwen3-4B     │
│  localhost:3000 │     │  localhost:8000  │     │  localhost:8001     │     │ + LoRA       │
└─────────────────┘     └──────────────────┘     └─────────────────────┘     └──────────────┘
    React 18                 Pydantic 2                  OpenAI-compatible
    TailwindCSS 4            httpx                       vLLM / HuggingFace
    TypeScript 5             自定义 Tool Calling
```

| 层级 | 技术栈 |
|------|--------|
| 前端 | Next.js 15 (App Router), React 18.3, TypeScript 5, TailwindCSS 4 |
| 后端 | FastAPI 0.115, Pydantic 2.9, uvicorn 0.30, httpx 0.27 |
| 模型 | Qwen3-4B-Instruct-2507 + LoRA 适配器 (toolcall_zh) |
| 推理 | LLaMA Factory CLI API (OpenAI-compatible) |
| 数据 | JSON 题库 (32 题) |

## 目录结构

```
turtle-soup/
├── backend/                    # FastAPI 后端
│   ├── main.py                 # FastAPI 入口和路由
│   ├── requirements.txt        # Python 依赖
│   ├── agent/                  # 游戏核心逻辑与模型交互
│   │   ├── game.py             # SessionManager / GameState（多会话支持）
│   │   ├── vllm_client.py      # LLaMA Factory API 客户端
│   │   ├── tools.py            # 工具函数包装器
│   │   └── prompt.py           # 系统提示词
│   └── data/
│       ├── puzzles.json        # 32 道预置题目
│       └── help.md             # 游戏规则帮助文档
├── frontend/                   # Next.js 15 前端
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx        # 主游戏页面
│   │   │   ├── layout.tsx      # 根布局
│   │   │   ├── globals.css     # 设计系统
│   │   │   └── help/page.tsx   # 帮助页面
│   │   ├── components/         # React 组件
│   │   └── lib/api.ts          # 类型化 API 客户端
│   └── package.json
├── model/
│   └── vllm_run.sh             # vLLM 启动脚本
└── docs/
    ├── PROJECT.md              # 项目状态文档
    └── issues.md               # 问题追踪
```

## 部署与启动

### 前置要求

- Python 3.11+
- Node.js 18+
- conda（用于 LLM 环境）
- 约 6GB 内存（用于模型加载）

### 1. 启动 LLaMA Factory API（端口 8001）

```bash
cd /path/to/LlamaFactory
conda activate LLM
DISABLE_VERSION_CHECK=1 API_PORT=8001 API_HOST=0.0.0.0 \
  llamafactory-cli api examples/inference/qwen3_lora_toolcall.yaml
```

等待模型加载完成（约 1-2 分钟），看到 `Visit http://localhost:8001/docs` 即表示成功。

> **注意**：如果启动失败，可能需要修复 peft/accelerate 版本冲突：
> ```bash
> conda run -n LLM pip install "peft==0.18.1" "accelerate==1.4.0"
> ```
> 并手动修复 `accelerate/utils/modeling.py` 第 990 行的 `set()` 类型错误。

### 2. 启动后端（端口 8000）

```bash
cd backend
pip install -r requirements.txt
python main.py
```

或使用热重载模式：
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. 启动前端（端口 3000）

```bash
cd frontend
npm install
npm run dev
```

### 4. 访问

浏览器打开 http://localhost:3000

---

## 使用说明

### 开始游戏

1. 选择难度（简单/中等/困难）
2. 点击「开始游戏」
3. 阅读汤面（题目）

### 提问

- 在输入框中输入问题
- 点击「🔍 提问」按钮
- AI 会回答「是」「不是」「是也不是」或「不重要」

### 提交答案

- 当你认为已经推理出真相时
- 点击「📝 提交答案」按钮
- AI 会判断你的答案是否正确

### 获取提示

- 点击「💡 提示」按钮消耗 1 次机会获取提示

### 游戏规则

| 回答 | 含义 |
|------|------|
| **是** | 问题与汤底事实相符 |
| **不是** | 问题与汤底事实不符 |
| **是也不是** | 问题部分正确，但有多种可能 |
| **不重要** | 问题与汤底无关 |

---

## 核心特性

- ✅ **多会话支持** — 多个玩家可同时游戏，互不干扰
- ✅ **对话历史** — 模型拥有多轮上下文记忆
- ✅ **AI 语义判断** — 使用 Qwen3-4B + LoRA 进行语义理解，不是简单的关键词匹配
- ✅ **原创模式** — 支持 AI 生成全新题目（模型不可用时自动降级到题库）
- ✅ **难度选择** — easy(8次)/medium(6次)/hard(4次)
- ✅ **聊天记录持久化** — 刷新页面不丢失记录
- ✅ **答案安全** — 游戏中不泄露汤底

## 已知问题

1. **Qwen3-4B 模型能力限制** — 4B 参数量较小，对于复杂推理或同义表达的判断可能不够准确
2. **推理速度** — CPU 上运行，每次推理约 5-15 秒（取决于问题复杂度）
3. **无 GPU 加速** — 当前环境无 GPU，模型纯 CPU 推理
4. **浏览器扩展** — 沉浸式翻译等扩展可能导致 React hydration 警告（已添加 `suppressHydrationWarning` 忽略）

## 开发说明

### 后端修改

- **判断逻辑**：`backend/agent/vllm_client.py` — 修改 `chat` 函数和 system prompt
- **会话管理**：`backend/agent/game.py` — `SessionManager` 管理多会话
- **API 路由**：`backend/main.py` — FastAPI 端点定义

### 前端修改

- **主页面**：`frontend/src/app/page.tsx`
- **API 客户端**：`frontend/src/lib/api.ts`
- **组件**：`frontend/src/components/`

### 新增题目

直接编辑 `backend/data/puzzles.json`，遵循现有字段结构：
```json
{
  "id": 33,
  "difficulty": "medium",
  "surface": "汤面故事...",
  "bottom": "汤底真相...",
  "hints": ["提示1", "提示2"],
  "category": "clear",
  "genre": "authentic"
}
```

---

## 环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `LLF_BASE_URL` | `http://localhost:8001` | LLaMA Factory API 地址 |
| `LLF_MODEL_NAME` | `qwen3-toolcall` | 模型名称 |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | 前端调用的后端 API 地址 |

---

## 许可证

MIT License
