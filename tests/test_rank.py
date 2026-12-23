"""Test cho src/rank.py: chuẩn hoá theo dòng, gộp điểm, lưới trọng số, chọn trọng số lồng nhau."""

import numpy as np
import pytest

from src.rank import FusionWeights, fuse, fusion_grid, grid_hits, nested_select, zscore_rows


def test_zscore_rows_handles_constant_rows() -> None:
    z = zscore_rows(np.array([[1.0, 2.0, 3.0], [5.0, 5.0, 5.0]]))
    assert np.allclose(z[0].mean(), 0) and np.allclose(z[0].std(), 1)
    assert not z[1].any()


def test_fuse_combines_normalised_components() -> None:
    base = np.array([[3.0, 2.0, 1.0]])
    knn = np.array([[0.0, 0.0, 9.0]])
    only_base = fuse({"base": base, "knn": knn}, FusionWeights("base", {"knn": 0.0}))
    assert np.argmax(only_base) == 0
    with_knn = fuse({"base": base, "knn": knn}, FusionWeights("base", {"knn": 2.0}))
    assert np.argmax(with_knn) == 2


def test_fuse_ignores_missing_component_with_zero_weight() -> None:
    scores = fuse({"base": np.array([[2.0, 1.0]])}, FusionWeights("base", {"centroid": 0.0}))
    assert np.argmax(scores) == 0


def test_fuse_rejects_missing_component() -> None:
    with pytest.raises(KeyError, match="knn"):
        fuse({"base": np.zeros((1, 3))}, FusionWeights("base", {"knn": 1.0}))


def test_fusion_grid_uses_available_components() -> None:
    grid = fusion_grid("dual_encoder", ["knn", "popularity"], {"knn": [0, 1], "popularity": [0, 0.5]})
    assert len(grid) == 4
    assert all(w.base == "dual_encoder" and set(w.extras) == {"knn", "popularity"} for w in grid)


def test_grid_hits_shape_and_values() -> None:
    comps = {"base": np.array([[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]]),
             "knn": np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]])}
    grid = [FusionWeights("base", {"knn": 0.0}), FusionWeights("base", {"knn": 5.0})]
    hits = grid_hits(comps, grid, truth=np.array([2, 0]), k=1)
    assert hits.tolist() == [[0, 1], [1, 0]]


def test_nested_select_picks_weights_without_looking_at_the_fold() -> None:
    # combo 0 tốt ở fold 0, combo 1 tốt ở fold 1: lồng nhau phải chọn chéo
    hits = np.array([[1, 1, 0, 0], [0, 0, 1, 1]], dtype=np.int8)
    folds = [np.array([0, 1]), np.array([2, 3])]
    nested, chosen = nested_select(hits, folds)
    assert chosen == [1, 0]
    assert nested.tolist() == [0, 0, 0, 0]


def test_nested_select_uses_sample_weight_when_choosing() -> None:
    from src.rank import nested_select

    hits = np.array([[1, 1, 0, 1, 1, 0], [0, 0, 1, 0, 0, 1]], dtype=np.int8)
    folds = [np.array([0, 1, 2]), np.array([3, 4, 5])]

    assert nested_select(hits, folds)[1] == [0, 0]
    assert nested_select(hits, folds, np.array([1, 1, 9, 1, 1, 9]))[1] == [1, 1]
