"""Các loss contrastive của hướng 4 cho dual-encoder: nhiều positive theo cụm ảnh (a) và hiệu chỉnh logQ (b).

Input: vector context, vector các cột meme (n dòng đầu là đáp án của từng context, còn lại là negative ngẫu nhiên).
Output: loss vô hướng. Tắt cả hai lựa chọn thì đúng bằng info_nce_loss của src/dual_encoder.py.
(a) SupCon, tổng ngoài log: https://arxiv.org/abs/2004.11362. Bản gần trùng của đáp án là positive thay vì negative.
(b) logQ bản sửa: https://arxiv.org/abs/2507.09331. Positive không nằm trong mẫu số, mỗi dòng nhân sg(1 - P(p|c)).
Lưu ý về (b): negative trong batch lấy theo độ phổ biến, nên loss gốc học độ hợp ĐÃ TRỪ độ phổ biến; (b) học P(m|c) có
cả độ phổ biến. Vì vậy khi so (b) phải chọn lại trọng số popularity.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch

NEG_INF = float("-inf")


@dataclass(frozen=True)
class LossOptions:
    use_clusters: bool = False
    use_logq: bool = False


def _multi_positive(logits: torch.Tensor, positive: torch.Tensor, ignored: torch.Tensor) -> torch.Tensor:
    """Trung bình -log softmax trên các positive của từng dòng; cột bị bỏ không vào mẫu số."""
    log_prob = logits.masked_fill(ignored, NEG_INF).log_softmax(dim=1)
    weight = positive.float() / positive.sum(dim=1, keepdim=True)
    return -(log_prob.masked_fill(~positive, 0.0) * weight).sum(dim=1).mean()


def _corrected_logq(logits: torch.Tensor, positive: torch.Tensor, ignored: torch.Tensor, log_q: torch.Tensor) -> torch.Tensor:
    negatives = (logits - log_q[None, :]).masked_fill(positive | ignored, NEG_INF).logsumexp(dim=1, keepdim=True)
    with torch.no_grad():
        weight = 1 - torch.sigmoid(logits - negatives)
    per_pair = weight * (negatives - logits)
    share = positive.float() / positive.sum(dim=1, keepdim=True)
    return (per_pair * share).sum(dim=1).mean()


def contrastive_loss(ctx: torch.Tensor, cols: torch.Tensor, row_ids: torch.Tensor, col_ids: torch.Tensor, tau: torch.Tensor,
                     clusters: torch.Tensor, options: LossOptions, log_q: torch.Tensor | None = None) -> torch.Tensor:
    """clusters: cụm của từng meme. log_q: log số lần kỳ vọng mỗi CỘT xuất hiện trong batch (chỉ cần khi use_logq)."""
    n = ctx.shape[0]
    logits = ctx @ cols.T / tau
    own = torch.zeros_like(logits, dtype=torch.bool)
    own[torch.arange(n), torch.arange(n)] = True
    same_sha = row_ids[:, None] == col_ids[None, :]
    if options.use_clusters:
        positive, ignored = clusters[row_ids][:, None] == clusters[col_ids][None, :], torch.zeros_like(own)
    else:
        positive, ignored = own, same_sha & ~own
    if options.use_logq:
        if log_q is None:
            raise ValueError("use_logq cần log_q")
        context_to_meme = _corrected_logq(logits, positive, ignored, log_q)
    else:
        context_to_meme = _multi_positive(logits, positive, ignored)
    meme_to_context = _multi_positive(logits[:, :n].T, positive[:, :n].T, ignored[:, :n].T)
    return (context_to_meme + meme_to_context) / 2
