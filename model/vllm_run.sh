#!/bin/bash
# vLLM 启动脚本 - 用于加载微调后的 Qwen3-4B 模型
# 用法: bash vllm_run.sh

# 模型路径（基础模型）
MODEL_PATH="Qwen/Qwen3-4B-Instruct-2507"

# LoRA 适配器路径（微调权重）
ADAPTER_PATH="saves/qwen3-4b/lora/toolcall_zh"

# 服务端口
PORT=8001

# 服务名称
MODEL_NAME="qwen3-toolcall"

echo "🚀 启动 vLLM 服务..."
echo "   模型: $MODEL_PATH"
echo "   LoRA: $ADAPTER_PATH"
echo "   端口: $PORT"

python -m vllm.entrypoints.openai.api_server \
    --model "$MODEL_PATH" \
    --adapter "$ADAPTER_PATH" \
    --served-model-name "$MODEL_NAME" \
    --port "$PORT" \
    --tensor-parallel-size 1 \
    --trust-remote-code

echo "✅ vLLM 服务已停止"
