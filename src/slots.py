"""Dành riêng một số chỗ trong top-k cho nguồn điểm thứ hai (ví dụ dual-encoder tìm meme hiếm).

Input: điểm chính và điểm phụ (số context, số meme), số chỗ dành riêng, mặt nạ meme được phép vào chỗ riêng.
Output: chỉ số top-k mỗi context, không trùng meme.
Vì sao: cộng điểm khiến popularity/centroid chiếm gần hết top-20, meme hiếm không chen vào được dù
dual-encoder xếp cao; chia chỗ bảo đảm chúng có mặt, đổi lại mất vài chỗ cuối của điểm chính.
"""

from __future__ import annotations

import numpy as np

from src.baselines import top_k_indices


def top_k_with_slots(primary: np.ndarray, secondary: np.ndarray, k: int, n_slots: int,
                     allowed: np.ndarray | None = None) -> np.ndarray:
    """k - n_slots meme đầu của primary, rồi n_slots meme tốt nhất của secondary chưa có mặt."""
    if not 0 <= n_slots <= k:
        raise ValueError(f"n_slots phải trong 0..{k}, nhận {n_slots}")
    if n_slots == 0:
        return top_k_indices(primary, k)
    masked = np.array(secondary, dtype=np.float32, copy=True)
    if allowed is not None:
        if int(np.sum(allowed)) < k:
            raise ValueError("số meme được phép vào chỗ riêng ít hơn k")
        masked[:, ~allowed] = -np.inf
    if n_slots == k:
        return top_k_indices(masked, k)
    head = top_k_indices(primary, k - n_slots)
    np.put_along_axis(masked, head, -np.inf, axis=1)
    return np.concatenate([head, top_k_indices(masked, n_slots)], axis=1)
