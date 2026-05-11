# 🐢 海龟汤 Agent - 项目状态

## 项目概述

海龟汤推理游戏全栈应用：Next.js 前端 + FastAPI 后端 + Qwen3-4B 微调模型

## 技术架构

```
frontend (Next.js 3000) → backend (FastAPI 8000) → LLaMA Factory API (8001) → Qwen3-4B
```

## 目录结构

```
turtle-soup/
├── frontend/               # Next.js 15 前端
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx        # 主游戏页面
│   │   │   ├── layout.tsx      # 根布局
│   │   │   └── globals.css     # 设计系统 CSS
│   │   ├── components/
│   │   │   ├── ChatWindow.tsx      # 对话历史
│   │   │   ├── GameStatus.tsx      # 游戏状态栏
│   │   │   ├── AnswerInput.tsx     # 输入框
│   │   │   ├── HelpPanel.tsx       # 帮助弹窗
│   │   │   ├── ToolCallVisual.tsx  # 工具调用可视化
│   │   │   ├── ModeSwitch.tsx      # 原创模式开关
│   │   │   └── RiddleCard.tsx      # 汤面卡片
│   │   └── lib/
│   │       └── api.ts             # API 调用封装
├── backend/
│   ├── main.py                 # FastAPI 入口
│   ├── agent/
│   │   ├── game.py             # 游戏核心逻辑
│   │   └── vllm_client.py      # LLaMA Factory 客户端
│   ├── data/
│   │   ├── puzzles.json        # 32 道题目
│   │   └── help.md             # 游戏帮助文档
│   └── requirements.txt
├── model/
│   ├── vllm_run.sh             # vLLM 启动脚本
│   └── saves/qwen3-4b/lora/toolcall_zh/  # LoRA 适配器
└── docs/
    └── PROJECT_STATUS.md       # 本文档
```

## 启动方式

### 1. LLaMA Factory API (必须先启动)
```bash
cd /home/stycycle/workspace/turtle-soup/model
bash vllm_run.sh
# 或使用 llamafactory-cli（如果已配置 LoRA）
```

### 2. FastAPI 后端
```bash
cd /home/stycycle/workspace/turtle-soup/backend
python main.py
```

### 3. Next.js 前端
```bash
cd /home/stycycle/workspace/turtle-soup/frontend
npm run dev
```

访问 http://localhost:3000

## 已完成功能

- ✅ 题目随机抽取（easy/medium/hard）
- ✅ 提问判断（是/不是/是也不是/不重要）
- ✅ 工具调用可视化
- ✅ 答案验证（关键词匹配）
- ✅ 提示系统
- ✅ 帮助文档弹窗
- ✅ 原创模式开关（UI 完成，后端未实现）
- ✅ Anthropic 风格设计系统

## 已知问题

### 1. 推理速度慢（2-3分钟）
**原因**: Qwen3-4B 在 CPU 上运行，冷启动需要加载模型
**解决方向**:
- 使用 GPU 加速
- 换用更小更快的模型
- 添加加载动画改善体验

### 2. 模型偶尔自由发挥
**现象**: 模型在返回判断结果后，有时会添加额外解释
**现状**: 已通过 `response` 字段强制使用固定回复，基本解决

### 3. 关键词匹配较简单
**现状**: `_extract_core_keywords` 使用正则提取中文词，准确度有限
**解决方向**: 接入 embedding 语义匹配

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

## 设计系统

使用 Anthropic 风格设计：
- 画布色: `#faf9f5`
- 珊瑚主色: `#cc785c`
- 深色表面: `#181715`
- 字体: Cormorant Garamond (标题) + Inter (正文)

## 待完成

- [ ] 原创模式后端实现（AI 生成新题目）
- [ ] GPU 加速推理
- [ ] 答案匹配算法优化
- [ ] 单元测试