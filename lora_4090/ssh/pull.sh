#!/usr/bin/env bash
# Chạy TRÊN LAPTOP: tải điểm, adapter và log về lora_4090/outputs/rtx4090/exp_lora. Checkpoint train dở để lại trên máy 4090.
#   bash ssh/pull.sh user@host [thư mục trên máy 4090, mặc định lora_4090]
set -euo pipefail
HOST="${1:?cần địa chỉ, ví dụ: bash ssh/pull.sh user@host}"
DIR="${2:-lora_4090}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SSH=(ssh ${PORT:+-p "$PORT"})

mkdir -p "$HERE/outputs/rtx4090"
rsync -az --info=progress2 -e "${SSH[*]}" --exclude='ckpt_*' "$HOST:$DIR/outputs/rtx4090/exp_lora" "$HERE/outputs/rtx4090/"
echo "Đã tải về $HERE/outputs/rtx4090/exp_lora"
