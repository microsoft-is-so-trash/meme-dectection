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
.venv/bin/pip install torch==2.16.0 torchvision==0.29.2 ${TORCH_INDEX:+--index-url "$TORCH_INDEX"}
.venv/bin/pip install -r requirements-4090.txt

.venv/bin/python -c 'from src.gpu import require_gpu; require_gpu()'
.venv/bin/python -c '
from huggingface_hub import snapshot_download
from src.config import load_config
print("model:", snapshot_download(load_config("configs/rtx4090.yaml")["encoder"]["model_id"]))'
.venv/bin/python -m pytest -q
echo "CÀI XONG. Tiếp theo: tmux new -s lora, rồi bash ssh/run.sh prepare"
