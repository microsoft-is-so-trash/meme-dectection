#!/usr/bin/env bash
# Chạy TRÊN MÁY 4090: train bản 2 của tầng xếp lại (scripts/xep_lai_v2.py), kết quả ở nop_reply/v2/.
#   bash ssh/v2.sh          (đã nạp dữ liệu rồi thì dùng lại; NAP_LAI=1 để nạp lại, cần khi đề hoặc dữ liệu A đổi)
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 PYTHONPATH=.
PY="${VENV:-.venv}/bin/python"
T=nop_reply/v2/tam
mkdir -p "$T"
rm -f "$T"/hoc_*.npz   # lượt này lỗi thì không chấm nhầm kết quả của lượt trước
if [ ! -f "$T/du_lieu.npz" ] || [ -n "${NAP_LAI:-}" ]; then "$PY" scripts/xep_lai_v2.py nap; fi
"$PY" scripts/xep_lai_v2.py dac_trung
pids=()
for v in goc can can_dt can_dt_rong; do   # 4 biến thể × 5 luồng = 20 nhân CPU
  "$PY" scripts/xep_lai_v2.py hoc "$v" > "$T/hoc_$v.log" 2>&1 & pids+=($!)
done
ok=0
for p in "${pids[@]}"; do wait "$p" || ok=1; done
tail -n 2 "$T"/hoc_*.log
[ "$ok" -eq 0 ] || { echo "LỖI khi học, xem $T/hoc_*.log" >&2; exit 1; }
"$PY" scripts/xep_lai_v2.py chot
echo XONG
