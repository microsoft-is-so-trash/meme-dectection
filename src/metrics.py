"""Metric đánh giá: Recall@K (= Hit@K vì mỗi context test chỉ có 1 đáp án), CI bootstrap, so sánh cặp.

Input: dự đoán {context_id: [sha theo thứ hạng]}, đáp án {context_id: {sha đúng}}.
Output: mảng hit 0/1 theo context, điểm trung bình, khoảng tin cậy 95%.
Vì sao so theo SHA: Đề chấm ảnh tương đương theo SHA-256. Vì sao bootstrap: với 100 context,
chênh vài % có thể chỉ là ngẫu nhiên; CI và paired bootstrap cho biết chênh lệch có thật không.
Context validation có thể có nhiều đáp án (nhiều meme cùng trả lời một context): trúng một là đủ (Hit@K).
Query B có nhiều đáp án đúng nên thêm Recall@K theo tỷ lệ đáp án tìm được và MRR (thứ hạng đáp án đúng đầu tiên).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

import numpy as np

DEFAULT_K = 20
DEFAULT_N_BOOT = 10_000
CI_LEVEL = 0.95


def hits_at_k(
    predictions: Mapping[str, Sequence[str]], truth: Mapping[str, Collection[str]], k: int = DEFAULT_K
) -> np.ndarray:
    """Mảng 0/1 theo thứ tự các key của truth; context không có dự đoán tính là trượt."""
    unknown = set(predictions) - set(truth)
    if unknown:
        raise ValueError(f"có dự đoán cho context không có đáp án: {sorted(unknown)[:5]}")
    return np.array(
        [int(bool(set(predictions.get(cid, ())[:k]) & set(answers))) for cid, answers in truth.items()],
        dtype=np.int8,
    )


def recall_at_k(
    predictions: Mapping[str, Sequence[str]], truth: Mapping[str, Collection[str]], k: int = DEFAULT_K
) -> float:
    return float(hits_at_k(predictions, truth, k).mean())


def _check_known(predictions: Mapping[str, Sequence[str]], truth: Mapping[str, Collection[str]]) -> None:
    unknown = set(predictions) - set(truth)
    if unknown:
        raise ValueError(f"có dự đoán cho context không có đáp án: {sorted(unknown)[:5]}")


def answer_recall_at_k(
    predictions: Mapping[str, Sequence[str]], truth: Mapping[str, Collection[str]], k: int = DEFAULT_K
) -> np.ndarray:
    """Theo từng context: tỷ lệ đáp án đúng nằm trong top-k, chia cho min(k, số đáp án)
    để context có hơn k đáp án vẫn đạt được 1,0."""
    _check_known(predictions, truth)
    values = []
    for cid, answers in truth.items():
        answers = set(answers)
        if not answers:
            raise ValueError(f"context {cid} không có đáp án")
        found = len(set(predictions.get(cid, ())[:k]) & answers)
        values.append(found / min(k, len(answers)))
    return np.array(values, dtype=float)


def reciprocal_ranks(
    predictions: Mapping[str, Sequence[str]], truth: Mapping[str, Collection[str]], k: int = DEFAULT_K
) -> np.ndarray:
    """Theo từng context: 1/rank của đáp án đúng đầu tiên trong top-k, 0 nếu không có (MRR@k)."""
    _check_known(predictions, truth)
    values = []
    for cid, answers in truth.items():
        answers = set(answers)
        rank = next((r for r, item in enumerate(predictions.get(cid, ())[:k], start=1) if item in answers), None)
        values.append(1.0 / rank if rank else 0.0)
    return np.array(values, dtype=float)


@dataclass(frozen=True)
class MetricSummary:
    """Điểm trung bình và CI 95% bootstrap của một metric."""

    mean: float
    ci_low: float
    ci_high: float


def summarize_multi(
    predictions: Mapping[str, Sequence[str]],
    truth: Mapping[str, Collection[str]],
    k: int = DEFAULT_K,
    n_boot: int = DEFAULT_N_BOOT,
    seed: int = 0,
) -> dict[str, MetricSummary]:
    """Hit@k, Recall@k (tỷ lệ đáp án) và MRR@k kèm CI, dùng cho tập có nhiều đáp án đúng."""
    per_context = {
        f"hit@{k}": hits_at_k(predictions, truth, k).astype(float),
        f"recall@{k}": answer_recall_at_k(predictions, truth, k),
        f"mrr@{k}": reciprocal_ranks(predictions, truth, k),
    }
    return {
        name: MetricSummary(float(v.mean()), *bootstrap_ci(v, n_boot=n_boot, seed=seed))
        for name, v in per_context.items()
    }


def _bootstrap_means(values: np.ndarray, n_boot: int, seed: int, groups: np.ndarray | None = None) -> np.ndarray:
    """Trung bình của các mẫu bootstrap. Có groups thì lấy mẫu lại theo cụm (thread), không theo dòng:
    các occurrence cùng thread không độc lập, lấy mẫu theo dòng sẽ cho CI hẹp giả tạo."""
    rng = np.random.default_rng(seed)
    if groups is None:
        idx = rng.integers(0, len(values), size=(n_boot, len(values)))
        return values[idx].mean(axis=1)
    _, inverse = np.unique(np.asarray(groups), return_inverse=True)
    sums = np.bincount(inverse, weights=values)
    counts = np.bincount(inverse).astype(float)
    idx = rng.integers(0, len(sums), size=(n_boot, len(sums)))
    return sums[idx].sum(axis=1) / counts[idx].sum(axis=1)


def bootstrap_ci(
    hits: np.ndarray, n_boot: int = DEFAULT_N_BOOT, seed: int = 0, groups: np.ndarray | None = None
) -> tuple[float, float]:
    """Khoảng tin cậy percentile 95% cho trung bình của hits (theo cụm nếu có groups)."""
    means = _bootstrap_means(np.asarray(hits, dtype=float), n_boot, seed, groups)
    alpha = (1 - CI_LEVEL) / 2
    return float(np.quantile(means, alpha)), float(np.quantile(means, 1 - alpha))


@dataclass(frozen=True)
class PairedResult:
    diff: float
    ci_low: float
    ci_high: float
    p_not_better: float


def paired_bootstrap(
    hits_a: np.ndarray,
    hits_b: np.ndarray,
    n_boot: int = DEFAULT_N_BOOT,
    seed: int = 0,
    groups: np.ndarray | None = None,
) -> PairedResult:
    """So sánh hệ A với hệ B trên CÙNG tập context: lấy mẫu lại theo context, giữ nguyên cặp.

    p_not_better = tỷ lệ mẫu bootstrap mà A không hơn B (càng nhỏ càng chắc A tốt hơn).
    """
    a, b = np.asarray(hits_a, dtype=float), np.asarray(hits_b, dtype=float)
    if a.shape != b.shape:
        raise ValueError(f"hai hệ phải chấm trên cùng tập context: {a.shape} khác {b.shape}")
    diffs = _bootstrap_means(a - b, n_boot, seed, groups)
    alpha = (1 - CI_LEVEL) / 2
    return PairedResult(
        diff=float((a - b).mean()),
        ci_low=float(np.quantile(diffs, alpha)),
        ci_high=float(np.quantile(diffs, 1 - alpha)),
        p_not_better=float((diffs <= 0).mean()),
    )
