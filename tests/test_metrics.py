"""Test cho src/metrics.py: Recall@K (= Hit@K), khoảng tin cậy bootstrap, so sánh cặp."""

import numpy as np
import pytest

from src.metrics import bootstrap_ci, hits_at_k, paired_bootstrap, recall_at_k

TRUTH = {"c1": {"A"}, "c2": {"B"}, "c3": {"C", "D"}, "c4": {"E"}}
PREDS = {
    "c1": ["A", "x", "y"],
    "c2": ["x", "y", "B"],
    "c3": ["x", "D"],
    "c4": ["x", "y", "z"],
}


def test_hits_count_any_truth_within_k() -> None:
    assert hits_at_k(PREDS, TRUTH, k=3).tolist() == [1, 1, 1, 0]
    assert hits_at_k(PREDS, TRUTH, k=2).tolist() == [1, 0, 1, 0]


def test_recall_at_k_is_mean_of_hits() -> None:
    assert recall_at_k(PREDS, TRUTH, k=3) == pytest.approx(0.75)


def test_missing_prediction_counts_as_miss() -> None:
    assert recall_at_k({"c1": ["A"]}, TRUTH, k=20) == pytest.approx(0.25)


def test_prediction_for_unknown_context_raises() -> None:
    with pytest.raises(ValueError, match="c9"):
        hits_at_k({"c9": ["A"]}, TRUTH, k=20)


def test_bootstrap_ci_contains_mean_and_is_deterministic() -> None:
    hits = np.array([1] * 60 + [0] * 40)
    low, high = bootstrap_ci(hits, n_boot=2000, seed=0)
    assert low < 0.6 < high
    assert 0.45 < low and high < 0.75
    assert (low, high) == bootstrap_ci(hits, n_boot=2000, seed=0)


def test_paired_bootstrap_detects_clear_improvement() -> None:
    base = np.array([1] * 30 + [0] * 70)
    better = np.array([1] * 30 + [1] * 30 + [0] * 40)
    result = paired_bootstrap(better, base, n_boot=2000, seed=0)
    assert result.diff == pytest.approx(0.30)
    assert result.ci_low > 0
    assert result.p_not_better < 0.01


def test_cluster_bootstrap_is_wider_when_threads_are_correlated() -> None:
    hits = np.array([1] * 50 + [0] * 50)
    groups = np.repeat(np.arange(10), 10)  # 10 thread, mỗi thread toàn trúng hoặc toàn trượt
    plain = bootstrap_ci(hits, n_boot=2000, seed=0)
    clustered = bootstrap_ci(hits, n_boot=2000, seed=0, groups=groups)
    assert clustered[1] - clustered[0] > 1.5 * (plain[1] - plain[0])


def test_paired_bootstrap_accepts_groups() -> None:
    base = np.array([0, 0, 1, 1, 0, 0])
    better = np.array([1, 1, 1, 1, 1, 0])
    result = paired_bootstrap(better, base, n_boot=500, seed=0, groups=np.array([0, 0, 1, 1, 2, 2]))
    assert result.diff == pytest.approx(0.5)


def test_paired_bootstrap_requires_same_length() -> None:
    with pytest.raises(ValueError):
        paired_bootstrap(np.array([1, 0]), np.array([1]), n_boot=10, seed=0)
