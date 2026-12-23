"""Tầng xếp hạng: gộp điểm nhiều nguồn và chọn trọng số gộp một cách trung thực.

Input: điểm của từng nguồn (dual-encoder hoặc zero-shot làm gốc; kNN, popularity, centroid làm phụ),
mỗi nguồn là ma trận (số context, số meme). Output: điểm gộp, hoặc ma trận hit theo từng bộ trọng số.
Công thức: điểm = z(gốc) + Σ w_i · z(nguồn_i), z = chuẩn hoá theo dòng (trung bình 0, độ lệch 1)
để các nguồn có thang điểm khác nhau cộng được với nhau.
Vì sao chọn trọng số LỒNG NHAU: nếu chọn trọng số rồi chấm trên cùng dữ liệu thì kết quả bị lạc quan.
Ở đây fold f dùng trọng số tốt nhất trên các fold KHÁC f → ước lượng không lạc quan.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

DEFAULT_GRID: dict[str, tuple[float, ...]] = {
    "knn": (0.0, 0.25, 0.5, 1.0, 2.0),
    "popularity": (0.0, 0.1, 0.25, 0.5, 1.0),
    "centroid": (0.0, 0.5, 1.0),
}


@dataclass(frozen=True)
class FusionWeights:
    base: str
    extras: Mapping[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"base": self.base, "extras": dict(self.extras)}


def zscore_rows(scores: np.ndarray) -> np.ndarray:
    mean = scores.mean(axis=1, keepdims=True)
    std = scores.std(axis=1, keepdims=True)
    return np.divide(scores - mean, std, out=np.zeros_like(scores, dtype=np.float32), where=std > 0)


def fuse(components: Mapping[str, np.ndarray], weights: FusionWeights) -> np.ndarray:
    for name in (weights.base, *(n for n, w in weights.extras.items() if w)):
        if name not in components:
            raise KeyError(f"thiếu nguồn điểm '{name}' để gộp")
    total = zscore_rows(components[weights.base]).astype(np.float32)
    for name, w in weights.extras.items():
        if w:
            total = total + w * zscore_rows(components[name])
    return total


def fusion_grid(base: str, extras: Sequence[str], grid: Mapping[str, Sequence[float]] = DEFAULT_GRID
                ) -> list[FusionWeights]:
    names = [n for n in extras if n in grid]
    return [FusionWeights(base, dict(zip(names, combo)))
            for combo in itertools.product(*(grid[n] for n in names))]


def _top_k(scores: np.ndarray, k: int) -> np.ndarray:
    return np.argpartition(-scores, k - 1, axis=1)[:, :k]


def grid_hits(components: Mapping[str, np.ndarray], grid: Sequence[FusionWeights], truth: np.ndarray,
              k: int) -> np.ndarray:
    """Ma trận hit (số bộ trọng số, số context): 1 nếu meme đúng nằm trong top-k điểm gộp."""
    z = {name: zscore_rows(s) for name, s in components.items()}
    out = np.zeros((len(grid), len(truth)), dtype=np.int8)
    for g, weights in enumerate(grid):
        total = z[weights.base] + sum(w * z[n] for n, w in weights.extras.items() if w)
        out[g] = (_top_k(total, k) == truth[:, None]).any(axis=1)
    return out


def nested_select(hits: np.ndarray, fold_val_idx: Sequence[np.ndarray],
                  sample_weight: np.ndarray | None = None) -> tuple[np.ndarray, list[int]]:
    """Với mỗi fold, chọn bộ trọng số tốt nhất trên các fold còn lại rồi lấy hit của fold đó.
    sample_weight: trọng số từng context khi chọn (mặc định bằng nhau)."""
    weight = np.ones(hits.shape[1]) if sample_weight is None else np.asarray(sample_weight, dtype=float)
    nested = np.zeros(hits.shape[1], dtype=np.int8)
    chosen = []
    for f, val_idx in enumerate(fold_val_idx):
        others = np.concatenate([idx for g, idx in enumerate(fold_val_idx) if g != f])
        best = int(np.argmax(hits[:, others] @ weight[others]))
        chosen.append(best)
        nested[val_idx] = hits[best, val_idx]
    return nested, chosen
