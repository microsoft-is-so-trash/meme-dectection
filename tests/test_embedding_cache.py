"""Test cho src/embedding_cache.py: input trùng nhau chỉ encode một lần, kết quả trả về đủ và đúng thứ tự."""

from pathlib import Path

import numpy as np

from src.embedding_cache import encode_with_cache
from src.inputs import EncoderInput


class CountingEncoder:
    dim = 2
    fingerprint = "dem"

    def __init__(self) -> None:
        self.seen: list[str] = []

    def encode(self, inputs, role):
        self.seen += [i.text for i in inputs]
        return np.array([[len(i.text), len(i.image_keys)] for i in inputs], dtype=np.float32)


def test_duplicate_inputs_are_encoded_once_and_expanded_in_order(tmp_path: Path) -> None:
    encoder = CountingEncoder()
    items = [EncoderInput("a", (), ()), EncoderInput("bb", (), ()), EncoderInput("a", (), ()),
             EncoderInput("a", (Path("x.jpg"),), ("sha",))]

    vectors = encode_with_cache(encoder, items, "query", tmp_path)

    assert encoder.seen == ["a", "bb", "a"]
    assert vectors.tolist() == [[1, 0], [2, 0], [1, 0], [1, 1]]


def test_empty_inputs(tmp_path: Path) -> None:
    class Empty(CountingEncoder):
        def encode(self, inputs, role):
            return np.zeros((0, 2), dtype=np.float32)

    assert encode_with_cache(Empty(), [], "query", tmp_path).shape == (0, 2)
