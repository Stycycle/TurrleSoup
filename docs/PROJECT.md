# 海龟汤项目 - 完整状态文档

## 项目概述

海龟汤推理游戏全栈应用：Next.js 前端 + FastAPI 后端 + Qwen3-4B 微调模型 (LlamaFactory)

**场景**: AI 出题，玩家通过提问（是/不是/是也不是/不重要）还原汤底真相

## 目录结构

```
turtle-soup/
├── frontend/               # Next.js 15 前端
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx        # 主游戏页面
│   │   │   ├── layout.tsx      # 根布局
│   │   │   ├── globals.css     # Anthropic风格设计系统
│   │   │   └── help/page.tsx   # 帮助页面
│   │   ├── components/
│   │   │   ├── ChatWindow.tsx      # 对话历史
│   │   │   ├── GameStatus.tsx      # 游戏状态栏
│   │   │   ├── AnswerInput.tsx     # 输入框
│   │   │   ├── HelpPanel.tsx       # 帮助弹窗
│   │   │   ├── ToolCallVisual.tsx  # 工具调用可视化
│   │   │   ├── ModeSwitch.tsx      # 原创模式开关
│   │   │   └── RiddleCard.tsx      # 汤面卡片
│   │   └── lib/
│   │       └── api.ts             # API调用封装
│   └── package.json
├── backend/
│   ├── main.py                 # FastAPI入口
│   ├── agent/
│   │   ├── game.py             # 游戏核心逻辑
│   │   ├── vllm_client.py      # LlamaFactory API客户端
│   │   ├── tools.py            # 工具定义
│   │   └── prompt.py            # 提示词
│   ├── data/
│   │   ├── puzzles.json        # 32道题目
│   │   └── help.md             # 帮助文档
│   └── requirements.txt
├── model/
│   ├── vllm_run.sh             # vLLM启动脚本(未使用)
│   └── saves/qwen3-4b/lora/toolcall_zh/  # LoRA适配器
└── docs/
    ├── PROJECT_STATUS.md       # 项目状态(旧)
    └── issues.md               # 问题列表
```

## 技术架构

```
frontend (:3000) → FastAPI (:8000) → LlamaFactory API (:8001) → Qwen3-4B + LoRA
```

## 启动顺序

### 1. 启动 LlamaFactory API 服务（端口 8001）

```bash
cd /home/stycycle/workspace/LlamaFactory
conda activate LLM
DISABLE_VERSION_CHECK=1 API_PORT=8001 API_HOST=0.0.0.0 llamafactory-cli api examples/inference/qwen3_lora_toolcall.yaml
```

等待模型加载完成（约1-2分钟），看到 "Visit http://localhost:8001/docs" 表示启动成功。

### 2. 启动后端（端口 8000）

新开终端：

```bash
cd /home/stycycle/workspace/turtle-soup/backend
pip install -r requirements.txt  # 首次需要
python main.py
```

### 3. 启动前端（端口 3000）

再开终端：

```bash
cd /home/stycycle/workspace/turtle-soup/frontend
npm install  # 首次需要
npm run dev
```

### 4. 访问

http://localhost:3000

---

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 服务信息 |
| POST | `/api/game/start` | 开始游戏 |
| POST | `/api/game/ask` | 玩家提问 |
| POST | `/api/game/answer` | 提交答案 |
| POST | `/api/game/hint` | 获取提示 |
| GET | `/api/game/status` | 游戏状态 |
| GET | `/api/help` | 帮助文档 |

---

## 已修复的问题

1. ✅ **remaining重复扣减** - `check_answer`失败时不再额外扣
2. ✅ **MODEL_NAME默认值** - 改为`qwen3-toolcall`
3. ✅ **帮助URL硬编码** - 使用`API_BASE`常量
4. ✅ **`execute_tool`参数未使用** - 直接使用`game_manager`
5. ✅ **`re`模块导入位置** - 移至文件顶部
6. ✅ **`to_dict`包含bottom** - 返回完整的游戏状态
7. ✅ **游戏结束显示汤底** - 次数用完自动显示
8. ✅ **重复return None死代码** - 已删除

---

## 🔴 当前阻塞问题

### 1. accelerate/peft 版本冲突

**问题**: `peft==0.18.1` 与 `accelerate==1.11.0` 不兼容
```
TypeError: unhashable type: 'set'
  File ".../peft/peft_model.py", line 1415, in load_adapter
    max_memory = get_balanced_memory(...)
```

**原因**: `accelerate.utils.modeling.get_balanced_memory` 新版本API变化

**解决方案**（未执行，需要用户确认）:
```bash
conda activate LLM
pip install "peft>=0.14.0"
```

---

### 2. GPU内存不足（之前vLLM模式）

**问题**: vLLM加载Qwen3-4B需要~7.5GB，机器只有~7.68GB RAM

**现状**: 使用LlamaFactory的Huggingface引擎模式，暂时不需要vLLM

---

## ⚠️ 已知局限

### 规则判断模式（LlamaFactory API不可用时）

当LlamaFactory API无法启动时，后端会降级到 `_keyword_judge()` 使用简单子串匹配：

- 永远返回"不是"/"是也不是"/"是"
- 无法真正理解语义，匹配不准确
- **建议**: 确保LlamaFactory API正常启动

---

## 环境要求

- **Python**: 3.11
- **Conda环境**: LLM
- **关键依赖**:
  - transformers==5.2.0（注意版本限制 4.55.0-5.2.0）
  - peft>=0.14.0（建议升级以修复accelerate兼容）
  - fastapi, uvicorn, pydantic, httpx
  - llamafactory (项目内)

---

## 设计系统

Anthropic风格：
- 画布色: `#faf9f5`
- 珊瑚主色: `#cc785c`
- 深色表面: `#181715`
- 字体: Cormorant Garamond (标题) + Inter (正文)

---

## 待完成

- [ ] 修复peft/accelerate兼容性，启动LlamaFactory API
- [ ] 原创模式后端实现（AI生成新题目）
- [ ] GPU加速推理
- [ ] 答案匹配算法优化
- [ ] 单元测试

---

## 最近修改记录

### 2026-05-08

1. 修复 `_keyword_judge()` - 改用子串匹配替代永远返回"是也不是"
2. 修复前端游戏结束逻辑 - 次数用完显示汤底
3. 修复 `remaining` 扣减逻辑
4. 修复多个代码问题（死代码、参数未使用等）
5. 安装 transformers==5.2.0 修复 LlamaFactory 版本要求
6. 尝试启动 LlamaFactory API，遇到 peft/accelerate 兼容性问题

---

## 文件路径速查

| 文件 | 用途 |
|------|------|
| `backend/agent/game.py` | 游戏逻辑（判断、答案验证、提示） |
| `backend/agent/vllm_client.py` | LlamaFactory API调用 |
| `backend/main.py` | FastAPI入口和路由 |
| `frontend/src/app/page.tsx` | 主游戏页面（状态管理） |
| `frontend/src/lib/api.ts` | API客户端 |
| `model/saves/qwen3-4b/lora/toolcall_zh/` | 微调LoRA适配器 |
| `LlamaFactory/examples/inference/qwen3_lora_toolcall.yaml` | 模型推理配置 |
