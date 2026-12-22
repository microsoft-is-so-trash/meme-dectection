"""Bốn baseline (không train tham số nào) để so với mô hình chính. Mọi điểm tính trên không gian SHA.

Input: FoldData = embedding context train + meme đúng của chúng, embedding context val, embedding meme.
Output: ma trận điểm (số context val, số meme); điểm cao = phù hợp hơn.
  B1 popularity : log(1 + số lần meme được dùng trong train). Giống nhau cho mọi context.
  B2 zero_shot  : cosine(context, meme) bằng encoder pretrained, không học gì (content-based).
  B3 centroid   : cosine(context, trung bình các context train đã dùng meme đó). Meme chưa gặp → -1.
  B4 knn        : 50 context train gần nhất bỏ phiếu cho meme của chúng, trọng số sim².
Vì sao 4 baseline: B1 là mốc bắt buộc (long-tail làm popularity rất mạnh), B2 đo sức của encoder
thuần, B3/B4 đo giá trị của lịch sử sử dụng (collaborative). Mô hình chính phải thắng rõ chúng.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

DEFAULT_NEIGHBORS = 50
UNSEEN_SCORE = -1.0


@dataclass(frozen=True)
class FoldData:
    train_contexts: np.ndarray  # (n_train, d), chuẩn hoá L2
    train_meme_idx: np.ndarray  # (n_train,), chỉ số meme trong bảng meme
    val_contexts: np.ndarray  # (n_val, d)
    memes: np.ndarray  # (n_memes, d)
    train_groups: np.ndarray | None = None  # khoá thread của context train (mô hình có train cần để chia val nội bộ)

    @property
    def n_memes(self) -> int:
        return self.memes.shape[0]


def popularity_scores(fold: FoldData) -> np.ndarray:
    counts = np.bincount(fold.train_meme_idx, minlength=fold.n_memes).astype(np.float32)
    return np.tile(np.log1p(counts), (fold.val_contexts.shape[0], 1))


def zero_shot_scores(fold: FoldData) -> np.ndarray:
    return fold.val_contexts @ fold.memes.T


def centroid_scores(fold: FoldData) -> np.ndarray:
    dim = fold.train_contexts.shape[1]
    sums = np.zeros((fold.n_memes, dim), dtype=np.float32)
    np.add.at(sums, fold.train_meme_idx, fold.train_contexts)
    norms = np.linalg.norm(sums, axis=1, keepdims=True)
    seen = norms[:, 0] > 0
    centroids = np.divide(sums, norms, out=np.zeros_like(sums), where=norms > 0)
    scores = fold.val_contexts @ centroids.T
    scores[:, ~seen] = UNSEEN_SCORE
    return scores


def knn_scores(fold: FoldData, n_neighbors: int = DEFAULT_NEIGHBORS) -> np.ndarray:
    sims = fold.val_contexts @ fold.train_contexts.T
    k = min(n_neighbors, sims.shape[1])
    neighbors = np.argpartition(-sims, k - 1, axis=1)[:, :k]
    scores = np.zeros((sims.shape[0], fold.n_memes), dtype=np.float32)
    rows = np.repeat(np.arange(sims.shape[0]), k)
    weights = np.clip(np.take_along_axis(sims, neighbors, axis=1), 0, None) ** 2
    np.add.at(scores, (rows, fold.train_meme_idx[neighbors].ravel()), weights.ravel())
    return scores


def top_k_indices(scores: np.ndarray, k: int) -> np.ndarray:
    """Chỉ số k meme điểm cao nhất mỗi dòng, sắp giảm dần; hoà điểm thì lấy chỉ số nhỏ hơn.

    Phải xử lý hoà tất định: popularity có nhiều meme cùng số lần dùng, argpartition chọn khác nhau
    giữa các phiên bản numpy (từng ra 0,425 trên máy và 0,415 trên Kaggle)."""
    if k > scores.shape[1]:
        raise ValueError(f"k={k} lớn hơn số meme trong thư viện ({scores.shape[1]})")
    return np.argsort(-scores, axis=1, kind="stable")[:, :k]


Scorer = Callable[[FoldData], np.ndarray]
BASELINES: dict[str, Scorer] = {
    "popularity": popularity_scores,
    "zero_shot": zero_shot_scores,
    "centroid": centroid_scores,
    "knn": knn_scores,
}
