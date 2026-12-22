"""Xếp lại danh sách ứng viên bằng điểm reranker (không phụ thuộc model).

Input: ứng viên mỗi query (chỉ số meme, điểm tầng 1) và điểm reranker cùng hình dạng. Output: top-k mỗi query.
Hai cách: cộng điểm sau khi chuẩn hoá trong danh sách ứng viên, hoặc giữ đầu danh sách tầng 1 và dành s chỗ cuối
cho meme reranker thích nhất. Trọng số và số chỗ là siêu tham số, chọn bằng nested_select trên A.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.baselines import top_k_indices
from src.rank import zscore_rows
from src.slots import top_k_with_slots


@dataclass(frozen=True)
class RerankRule:
    weight: float = 0.0  # trọng số điểm reranker khi cộng với điểm tầng 1; inf = chỉ dùng reranker
    slots: int = 0  # số chỗ cuối dành cho reranker; chỉ dùng khi weight = 0

    @property
    def name(self) -> str:
        if self.slots:
            return f"dành {self.slots} chỗ cho reranker"
        if np.isinf(self.weight):
            return "chỉ reranker"
        return f"tầng 1 + {self.weight:g} × reranker" if self.weight else "không rerank"


RULES = (RerankRule(), *(RerankRule(weight=w) for w in (0.1, 0.25, 0.5, 1.0, 2.0, float("inf"))),
         *(RerankRule(slots=s) for s in (1, 2, 4)))


def rerank(candidates: np.ndarray, stage1: np.ndarray, reranker: np.ndarray, rule: RerankRule, k: int) -> np.ndarray:
    if not candidates.shape == stage1.shape == reranker.shape:
        raise ValueError("ứng viên, điểm tầng 1 và điểm reranker phải cùng hình dạng")
    if rule.slots:
        order = top_k_with_slots(stage1, reranker, k, rule.slots)
    elif np.isinf(rule.weight):
        order = top_k_indices(reranker, k)
    else:
        order = top_k_indices(zscore_rows(stage1) + rule.weight * zscore_rows(reranker), k)
    return np.take_along_axis(candidates, order, axis=1)
