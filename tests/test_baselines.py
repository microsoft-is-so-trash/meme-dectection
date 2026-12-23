"""Test cho src/baselines.py trên ma trận nhỏ dựng tay."""

import numpy as np
import pytest

from src.baselines import (
    BASELINES,
    FoldData,
    centroid_scores,
    knn_scores,
    popularity_scores,
    top_k_indices,
    zero_shot_scores,
)

# 3 meme trên 2 trục: meme 0 ~ trục x, meme 1 ~ trục y, meme 2 ~ chéo
MEMES = np.array([[1.0, 0.0], [0.0, 1.0], [0.7071, 0.7071]], dtype=np.float32)
TRAIN_CTX = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0], [0.1, 0.9], [0.0, 1.0]], dtype=np.float32)
TRAIN_MEME = np.array([0, 0, 1, 1, 1])
VAL_CTX = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
FOLD = FoldData(TRAIN_CTX, TRAIN_MEME, VAL_CTX, MEMES)


def test_popularity_same_for_all_contexts_and_ordered_by_count() -> None:
    s = popularity_scores(FOLD)
    assert s.shape == (2, 3)
    assert np.array_equal(s[0], s[1])
    assert s[0, 1] > s[0, 0] > s[0, 2]


def test_zero_shot_is_cosine_to_meme_embeddings() -> None:
    s = zero_shot_scores(FOLD)
    assert np.argmax(s[0]) == 0 and np.argmax(s[1]) == 1


def test_centroid_uses_train_contexts_and_penalises_unseen_memes() -> None:
    s = centroid_scores(FOLD)
    assert np.argmax(s[0]) == 0 and np.argmax(s[1]) == 1
    assert s[0, 2] < s[0, 1]


def test_knn_votes_for_memes_of_nearest_train_contexts() -> None:
    s = knn_scores(FOLD, n_neighbors=2)
    assert np.argmax(s[0]) == 0 and np.argmax(s[1]) == 1
    assert s[0, 2] == 0


def test_top_k_indices_sorted_descending() -> None:
    scores = np.array([[0.1, 0.9, 0.5, 0.7]])
    assert top_k_indices(scores, 3).tolist() == [[1, 3, 2]]


def test_top_k_rejects_k_larger_than_library() -> None:
    with pytest.raises(ValueError):
        top_k_indices(np.zeros((1, 3)), 5)


def test_registry_has_four_baselines() -> None:
    assert set(BASELINES) == {"popularity", "zero_shot", "centroid", "knn"}
    for scorer in BASELINES.values():
        assert scorer(FOLD).shape == (2, 3)


def test_top_k_breaks_ties_by_lowest_index() -> None:
    from src.baselines import top_k_indices

    scores = np.array([[1.0, 3.0, 2.0, 2.0, 2.0, 2.0]])
    assert top_k_indices(scores, 3).tolist() == [[1, 2, 3]]
