#!/bin/bash
# 启动 vLLM + Open WebUI 聊天服务
# RTX 4090 D (24GB) - Qwen3-14B-AWQ

MODEL_PATH="/root/autodl-tmp/models/models/Qwen--Qwen3-14B-AWQ/snapshots/master"
VLLM_PORT=8000
WEBUI_PORT=6006

echo "=== 启动 vLLM 服务 (端口 ${VLLM_PORT}) ==="
python3 -m vllm.entrypoints.openai.api_server \
  --model "${MODEL_PATH}" \
  --served-model-name qwen3-14b \
  --quantization awq \
  --dtype auto \
  --max-model-len 16384 \
  --gpu-memory-utilization 0.92 \
  --host 0.0.0.0 \
  --port ${VLLM_PORT} \
  --trust-remote-code \
  --enable-auto-tool-choice \
  --tool-call-parser hermes &
VLLM_PID=$!

# 等待 vLLM 就绪
echo "等待 vLLM 启动..."
for i in $(seq 1 60); do
  if curl -s http://localhost:${VLLM_PORT}/health > /dev/null 2>&1; then
    echo "vLLM 已就绪!"
    break
  fi
  sleep 5
done

echo "=== 启动 Open WebUI (端口 ${WEBUI_PORT}) ==="
DATA_DIR=/root/autodl-tmp/open-webui-data \
HF_ENDPOINT=https://hf-mirror.com \
ENABLE_RAG=True \
OPENAI_API_BASE_URLS="http://localhost:${VLLM_PORT}/v1" \
OPENAI_API_KEYS="dummy" \
TOOLS_PATH=/root/autodl-tmp/open-webui-tools \
open-webui serve --port ${WEBUI_PORT} &
WEBUI_PID=$!

echo ""
echo "====================================="
echo "  vLLM API:  http://localhost:${VLLM_PORT}/v1"
echo "  Open WebUI: http://localhost:${WEBUI_PORT}"
echo "  模型名称:   qwen3-14b"
echo "====================================="
echo ""
echo "停止服务: kill ${VLLM_PID} ${WEBUI_PID}"

wait
