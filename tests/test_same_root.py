"""Test cho src/same_root.py: ưu tiên meme đã dùng dưới cùng bài gốc, không tra lại context trùng y hệt."""

from pathlib import Path

import numpy as np
import pytest

from src.data_io import ImageHasher
from src.same_root import SameRootIndex, context_keys, top_k_with_same_root
from src.schema import Context


@pytest.fixture()
def hasher(tmp_path: Path) -> ImageHasher:
    for name, content in {"a.jpg": b"a", "a_copy.jpg": b"a", "b.jpg": b"b"}.items():
        (tmp_path / name).write_bytes(content)
    return ImageHasher(tmp_path)


def ctx(root: str = "bài gốc", parent: str = "", root_images=(), parent_images=()) -> Context:
    return Context("c", None, root, tuple(root_images), parent, tuple(parent_images))


def test_same_context_is_never_used_as_candidate(hasher: ImageHasher) -> None:
    index = SameRootIndex.build([ctx(parent="x"), ctx(parent="y")], [7, 8], hasher)
    found = index.lookup(ctx(parent="x"), hasher)
    assert dict(found.counts) == {8: 1}
    assert found.n_same_context == 1


def test_counts_usages_of_each_meme_under_the_root(hasher: ImageHasher) -> None:
    index = SameRootIndex.build([ctx(parent=p) for p in "xyz"] + [ctx("bài khác", "x")], [7, 7, 8, 9], hasher)
    assert dict(index.lookup(ctx(parent="mới"), hasher).counts) == {7: 2, 8: 1}


def test_root_match_ignores_case_spacing_and_image_filename(hasher: ImageHasher) -> None:
    index = SameRootIndex.build([ctx("Bài  Gốc ", "x", ["a.jpg"])], [7], hasher)
    assert dict(index.lookup(ctx("bài gốc", "y", ["a_copy.jpg"]), hasher).counts) == {7: 1}
    assert not index.lookup(ctx("bài gốc", "y", ["b.jpg"]), hasher).counts


def test_parent_equal_to_root_means_no_parent(hasher: ImageHasher) -> None:
    repeated = ctx("bài gốc", "bài gốc", ["a.jpg"], ["a.jpg"])
    assert context_keys(repeated, hasher) == context_keys(ctx("bài gốc", "", ["a.jpg"]), hasher)


def test_empty_root_never_matches(hasher: ImageHasher) -> None:
    index = SameRootIndex.build([ctx("", "x")], [7], hasher)
    found = index.lookup(ctx(" ", "y"), hasher)
    assert not found.counts and found.n_same_context == 0


def test_build_rejects_mismatched_lengths(hasher: ImageHasher) -> None:
    with pytest.raises(ValueError, match="số context"):
        SameRootIndex.build([ctx()], [1, 2], hasher)


SCORES = np.array([[9.0, 8.0, 7.0, 3.0, 2.0, 1.0]])


def test_no_candidate_keeps_base_ranking() -> None:
    assert top_k_with_same_root(SCORES, [{}], 3, 2).tolist() == [[0, 1, 2]]


def test_zero_slots_keeps_base_ranking() -> None:
    assert top_k_with_same_root(SCORES, [{5: 4}], 3, 0).tolist() == [[0, 1, 2]]


def test_candidates_come_first_by_count_then_score() -> None:
    assert top_k_with_same_root(SCORES, [{5: 2, 4: 1, 3: 1}], 4, 2).tolist() == [[5, 3, 0, 1]]


def test_result_has_no_duplicates_when_candidate_is_already_ranked() -> None:
    assert top_k_with_same_root(SCORES, [{1: 1, 5: 1}], 4, 4).tolist() == [[1, 5, 0, 2]]


def test_rows_are_independent_and_inputs_unchanged() -> None:
    scores, counts = np.vstack([SCORES, SCORES]), [{5: 1}, {}]
    before = scores.copy()
    assert top_k_with_same_root(scores, counts, 2, 1).tolist() == [[5, 0], [0, 1]]
    assert np.array_equal(scores, before) and counts == [{5: 1}, {}]


@pytest.mark.parametrize("slots", [-1, 4])
def test_invalid_slot_count_raises(slots: int) -> None:
    with pytest.raises(ValueError, match="max_slots"):
        top_k_with_same_root(SCORES, [{}], 3, slots)


def test_row_count_must_match() -> None:
    with pytest.raises(ValueError, match="số dòng"):
        top_k_with_same_root(SCORES, [{}, {}], 3, 1)
