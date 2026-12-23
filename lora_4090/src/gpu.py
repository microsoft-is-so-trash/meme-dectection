"""Chốt an toàn: chỉ cho encode và train trên GPU đủ lớn, có bf16 thật (RTX 4090), không bao giờ lùi về CPU.

Input: không. Output: in tên GPU, hoặc dừng chương trình kèm lý do.
Vì sao: bản gốc tự chuyển sang CPU khi không thấy GPU, nên chạy nhầm trên laptop sẽ treo máy mà không báo gì.
"""

from __future__ import annotations

import functools

import torch

MIN_MEMORY_GB = 20.0


@functools.cache
def require_gpu(min_memory_gb: float = MIN_MEMORY_GB) -> None:
    if not torch.cuda.is_available():
        raise SystemExit("Không thấy GPU CUDA. Code này chỉ chạy trên máy RTX 4090, không chạy trên laptop hay CPU. "
                         "Nếu đang ở máy 4090: driver có thể cũ hơn bản CUDA của torch, xem mục Lỗi thường gặp trong README.md")
    gpu = torch.cuda.get_device_properties(0)
    memory = gpu.total_memory / 2**30
    if memory < min_memory_gb:
        raise SystemExit(f"{gpu.name} chỉ có {memory:.0f} GB, cần ít nhất {min_memory_gb:.0f} GB. Hãy chạy trên máy RTX 4090")
    if not torch.cuda.is_bf16_supported(including_emulation=False):
        raise SystemExit(f"{gpu.name} không hỗ trợ bf16 bằng phần cứng")
    print(f"GPU: {gpu.name}, {memory:.0f} GB, torch {torch.__version__}, CUDA {torch.version.cuda}", flush=True)
