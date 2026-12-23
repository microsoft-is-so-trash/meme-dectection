#!/usr/bin/env bash
# Chạy MỘT LẦN trên máy 4090: tạo .venv, cài thư viện, kiểm tra GPU, tải Qwen3-VL-Embedding-2B.
# Tuỳ chọn: PY=python3.12 bash ssh/setup.sh
#           TORCH_VERSION=... VISION_VERSION=... TORCH_INDEX=https://download.pytorch.org/whl/<bản CUDA> bash ssh/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv
PY="${PY:-python3}"
"$PY" -c 'import sys; sys.version_info >= (3, 11) or sys.exit("cần Python từ 3.11, đang có " + sys.version)'
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
# Bản CUDA 12.6 chạy được với driver nhánh CUDA 12.x (máy hiện tại: 555.42, CUDA 12.5). Bản mặc định trên PyPI cần driver CUDA 13.
.venv/bin/pip install "torch==${TORCH_VERSION:-2.14.1}" "torchvision==${VISION_VERSION:-0.29.1}" \
  --index-url "${TORCH_INDEX:-https://download.pytorch.org/whl/cu126}"
.venv/bin/pip install -r requirements-4090.txt

.venv/bin/python -c 'from src.gpu import require_gpu; require_gpu()'
.venv/bin/python -c '
from huggingface_hub import snapshot_download
from src.config import load_config
print("model:", snapshot_download(load_config("configs/rtx4090.yaml")["encoder"]["model_id"]))'
.venv/bin/python -m pytest -q
echo "CÀI XONG. Tiếp theo: tmux new -s lora, rồi bash ssh/run.sh prepare"
