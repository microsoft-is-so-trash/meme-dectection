#!/usr/bin/env bash
# Chạy trên máy 4090, trong tmux:
#   bash ssh/run.sh prepare       encode dữ liệu, tạo mốc 3 seed và kế hoạch chia fold (một lần)
#   bash ssh/run.sh probe         train thử vài bước để đo bộ nhớ và ước tính thời gian
#   bash ssh/run.sh train 0 1     train lần lượt fold 0 và 1; bị ngắt thì chạy lại đúng lệnh này để train tiếp
#   bash ssh/run.sh score         so LoRA với mốc 3 seed
# Đổi tham số bằng biến môi trường, ví dụ: CHUNK=8 EPOCHS=2 MAX_HOURS=10 bash ssh/run.sh train 0
set -euo pipefail
cd "$(dirname "$0")/.."

CONFIG=configs/rtx4090.yaml
OUT=outputs/rtx4090
LORA="$OUT/exp_lora"
PLAN="$LORA/plan.npz"
CHUNK="${CHUNK:-16}"
EPOCHS="${EPOCHS:-2}"
MAX_HOURS="${MAX_HOURS:-inf}"
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false PYTORCH_ALLOC_CONF=expandable_segments:True

# log <tên> <lệnh python...>: vừa in ra màn hình vừa ghi thêm vào file log
log() {
  local name="$1"; shift
  mkdir -p "$LORA/logs"
  .venv/bin/python "$@" 2>&1 | tee -a "$LORA/logs/$name.txt"
}

command="${1:-}"
if [ $# -gt 0 ]; then shift; fi
case "$command" in
  prepare)
    log prepare -m src.encode --config "$CONFIG"
    log prepare scripts/exp_dual_tuning.py --config "$CONFIG" --base-only
    log prepare scripts/train_lora.py plan --config "$CONFIG" --plan "$PLAN"
    ;;
  probe)
    log "probe_f${1:-0}" scripts/train_lora.py train --config "$CONFIG" --plan "$PLAN" --fold "${1:-0}" --out "$LORA" \
      --chunk "$CHUNK" --epochs "$EPOCHS" --probe 5
    ;;
  train)
    [ $# -gt 0 ] || { echo "cần số fold, ví dụ: bash ssh/run.sh train 0 1" >&2; exit 2; }
    for fold in "$@"; do
      log "train_f$fold" scripts/train_lora.py train --config "$CONFIG" --plan "$PLAN" --fold "$fold" --out "$LORA" \
        --chunk "$CHUNK" --epochs "$EPOCHS" --max-hours "$MAX_HOURS" --resume
    done
    ;;
  score)
    log score scripts/exp_lora.py --config "$CONFIG"
    ;;
  *)
    sed -n '2,7p' "$0"; exit 2
    ;;
esac
