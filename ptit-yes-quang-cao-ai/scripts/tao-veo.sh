#!/usr/bin/env bash
# Tạo clip Veo 3.1 (gốc + extend) qua API rồi tự dựng video: ./tao-veo.sh ~/Desktop/thi
python3 "$(dirname "$0")/veo_extend.py" "${1:-$HOME/Desktop/thi}" --dung-video
