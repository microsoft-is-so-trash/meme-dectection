"""GradCache: train contrastive với batch lớn trên GPU nhỏ, gradient đúng bằng khi đưa cả batch vào một lần.

Input: hàm encode một mảnh, các tháp (mỗi tháp là danh sách mảnh), hàm loss nhận vector của từng tháp.
Output: loss; gradient được cộng vào tham số. Theo https://arxiv.org/abs/2101.06983: (1) encode không giữ đồ thị,
(2) tính loss và gradient theo vector, (3) encode lại từng mảnh có đồ thị rồi truyền gradient đã lưu.
Encoder phải tất định (không dropout), nếu không vector ở bước 1 và 3 khác nhau.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import torch


def grad_cache_step(encode: Callable[[Any], torch.Tensor], towers: Sequence[Sequence[Any]],
                    loss_fn: Callable[..., torch.Tensor], scale: Callable[[torch.Tensor], torch.Tensor] = lambda x: x) -> float:
    """scale: GradScaler.scale khi train fp16; gradient đã lưu mang sẵn hệ số này nên không nhân lại ở bước 3."""
    with torch.no_grad():
        chunks = [[encode(chunk) for chunk in tower] for tower in towers]
    leaves = [torch.cat(parts).detach().requires_grad_() for parts in chunks]
    loss = loss_fn(*leaves)
    scale(loss).backward()
    for tower, parts, leaf in zip(towers, chunks, leaves):
        for chunk, grad in zip(tower, leaf.grad.split([len(p) for p in parts])):
            (encode(chunk) * grad).sum().backward()
    return float(loss.detach())
