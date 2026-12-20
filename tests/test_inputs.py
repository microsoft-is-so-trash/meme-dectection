"""Test cho src/inputs.py: ghép input cho tháp context và tháp meme."""

from pathlib import Path

import pytest

from src.adapters import load_dataset
from src.data_io import ImageHasher, build_meme_table
from src.fake_data import FakeSpec, generate
from src.inputs import context_input, meme_inputs, ocr_by_sha
from src.schema import Context


def _hasher_with_images(tmp_path: Path) -> ImageHasher:
    (tmp_path / "root.jpg").write_bytes(b"root")
    (tmp_path / "same_as_root.jpg").write_bytes(b"root")
    (tmp_path / "parent.jpg").write_bytes(b"parent")
    (tmp_path / "extra.jpg").write_bytes(b"extra")
    return ImageHasher(tmp_path)


def test_context_drops_parent_text_equal_to_root(tmp_path: Path) -> None:
    ctx = Context("c", "t", "Bài gốc", ("root.jpg",), "Bài gốc", ("root.jpg",))
    item = context_input(ctx, tmp_path, _hasher_with_images(tmp_path))
    assert item.text == "Bài đăng: Bài gốc"
    assert item.image_paths == (tmp_path / "root.jpg",)


def test_context_keeps_distinct_parent_and_dedupes_images_by_content(tmp_path: Path) -> None:
    ctx = Context("c", "t", "Bài gốc", ("root.jpg",), "Bình luận cha",
                  ("same_as_root.jpg", "parent.jpg", "extra.jpg"))
    item = context_input(ctx, tmp_path, _hasher_with_images(tmp_path), max_images=2)
    assert item.text == "Bài đăng: Bài gốc\nBình luận: Bình luận cha"
    assert item.image_paths == (tmp_path / "root.jpg", tmp_path / "parent.jpg")
    assert len(item.image_keys) == 2


def test_context_with_no_text(tmp_path: Path) -> None:
    ctx = Context("c", "t", "", ("root.jpg",), "", ("root.jpg",))
    assert context_input(ctx, tmp_path, _hasher_with_images(tmp_path)).text == ""


@pytest.fixture(scope="module")
def fake(tmp_path_factory: pytest.TempPathFactory):
    root = tmp_path_factory.mktemp("fake")
    generate(root, FakeSpec(n_memes=30, n_threads=60, n_test=5, n_duplicates=3, seed=4))
    dataset = load_dataset("fake", root)
    return dataset, build_meme_table(dataset)


def test_meme_inputs_follow_table_order_and_use_ocr(fake) -> None:
    dataset, table = fake
    ocr = ocr_by_sha(dataset, table)
    items = meme_inputs(table, dataset.media_root, ocr)

    assert len(items) == len(table.entries)
    for entry, item in zip(table.entries, items):
        assert item.image_keys == (entry.sha,)
        assert item.image_paths == (dataset.resolve(entry.filename),)
        assert item.text == ocr.get(entry.sha, "")
    assert any(item.text for item in items)
