#!/usr/bin/env bash
# Dựng video: ./tao-video.sh ~/Desktop/thi
python3 "$(dirname "$0")/make_video.py" "${1:-$HOME/Desktop/thi}"
