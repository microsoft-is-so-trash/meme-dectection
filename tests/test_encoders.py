"""Test cho src/encoders.py (HashingEncoder, build_encoder) và src/embedding_cache.py."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from src.embedding_cache import encode_with_cache
from src.encoders import HashingEncoder, build_encoder
from src.inputs import EncoderInput


def _image(path: Path, color: tuple[int, int, int]) -> Path:
    Image.new("RGB", (16, 16), color).save(path)
    return path


def _text(text: str) -> EncoderInput:
    return EncoderInput(text, (), ())


def test_output_shape_dtype_and_unit_norm(tmp_path: Path) -> None:
    enc = HashingEncoder(dim=64)
    img = _image(tmp_path / "a.png", (200, 10, 10))
    vecs = enc.encode([_text("mèo cười"), EncoderInput("", (img,), ("k",)), EncoderInput("x", (img,), ("k",))],
                      role="query")
    assert vecs.shape == (3, 64)
    assert vecs.dtype == np.float32
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0, atol=1e-5)


def test_empty_input_gives_zero_vector() -> None:
    vec = HashingEncoder(dim=32).encode([_text("")], role="document")
    assert not vec.any()


def test_deterministic_across_instances() -> None:
    a = HashingEncoder(dim=32, seed=1).encode([_text("thi cuối kỳ")], role="query")
    b = HashingEncoder(dim=32, seed=1).encode([_text("thi cuối kỳ")], role="query")
    assert np.array_equal(a, b)


def test_similar_inputs_are_closer(tmp_path: Path) -> None:
    enc = HashingEncoder(dim=128)
    red, red2, blue = (_image(tmp_path / f"{n}.png", c) for n, c in
                       (("r", (220, 20, 20)), ("r2", (210, 30, 25)), ("b", (20, 20, 220))))
    v = enc.encode([EncoderInput("", (p,), (p.name,)) for p in (red, red2, blue)], role="document")
    assert v[0] @ v[1] > v[0] @ v[2]
    t = enc.encode([_text("con mèo cười"), _text("con mèo ngủ"), _text("bóng đá tối qua")], role="query")
    assert t[0] @ t[1] > t[0] @ t[2]


def test_build_encoder_from_config() -> None:
    assert isinstance(build_encoder({"name": "hashing", "dim": 16}), HashingEncoder)
    with pytest.raises(ValueError, match="khong_co"):
        build_encoder({"name": "khong_co"})


class _CountingEncoder(HashingEncoder):
    def __init__(self) -> None:
        super().__init__(dim=8)
        self.calls = 0

    def encode(self, inputs, role):
        self.calls += 1
        return super().encode(inputs, role)


def test_cache_reuses_result_and_separates_roles(tmp_path: Path) -> None:
    enc = _CountingEncoder()
    items = [_text("a"), _text("b")]

    first = encode_with_cache(enc, items, "query", tmp_path)
    second = encode_with_cache(enc, items, "query", tmp_path)
    assert enc.calls == 1
    assert np.array_equal(first, second)

    encode_with_cache(enc, items, "document", tmp_path)
    encode_with_cache(enc, [_text("a"), _text("c")], "query", tmp_path)
    assert enc.calls == 3
    assert len(list(tmp_path.glob("*.npy"))) == 3


def test_cache_key_ignores_file_path_but_not_image_content(tmp_path: Path) -> None:
    enc = _CountingEncoder()
    img = _image(tmp_path / "x.png", (1, 2, 3))
    encode_with_cache(enc, [EncoderInput("", (img,), ("sha1",))], "query", tmp_path / "c")
    encode_with_cache(enc, [EncoderInput("", (tmp_path / "copy.png",), ("sha1",))], "query", tmp_path / "c")
    assert enc.calls == 1
