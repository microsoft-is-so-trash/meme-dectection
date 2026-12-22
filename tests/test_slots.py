"""Test cho src/slots.py: chia chỗ top-k giữa hai nguồn điểm."""

import numpy as np
import pytest

from src.slots import top_k_with_slots

PRIMARY = np.array([[9.0, 8.0, 7.0, 1.0, 0.0, 0.0]])
SECONDARY = np.array([[9.0, 0.0, 1.0, 2.0, 5.0, 4.0]])


def test_zero_slots_equals_primary_ranking() -> None:
    assert top_k_with_slots(PRIMARY, SECONDARY, 3, 0).tolist() == [[0, 1, 2]]


def test_slots_are_filled_by_secondary_without_duplicates() -> None:
    assert top_k_with_slots(PRIMARY, SECONDARY, 3, 2).tolist() == [[0, 4, 5]]


def test_allowed_mask_limits_reserved_slots() -> None:
    allowed = np.array([True, True, True, True, False, False])
    assert top_k_with_slots(PRIMARY, SECONDARY, 3, 1, allowed).tolist() == [[0, 1, 3]]


def test_invalid_slot_count_raises() -> None:
    with pytest.raises(ValueError, match="n_slots"):
        top_k_with_slots(PRIMARY, SECONDARY, 3, 4)
