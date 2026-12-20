"""Test cho src/data_io.py: SHA-256, bảng meme theo SHA, khoá thread, chia fold không rò thread."""

import hashlib
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from src.adapters import load_dataset
from src.data_io import (
    ImageHasher,
    LeakageError,
    build_meme_table,
    check_no_leakage,
    group_kfold,
    sha256_file,
    thread_key,
    thread_keys,
)
from src.fake_data import FakeSpec, generate
from src.schema import Context, Dataset


@pytest.fixture(scope="module")
def fake(tmp_path_factory: pytest.TempPathFactory) -> Dataset:
    root = tmp_path_factory.mktemp("fake")
    generate(root, FakeSpec(n_memes=30, n_threads=80, n_test=10, n_duplicates=5, seed=3))
    return load_dataset("fake", root)


def test_sha256_file_matches_hashlib(tmp_path: Path) -> None:
    path = tmp_path / "a.bin"
    path.write_bytes(b"x" * 3_000_000)
    assert sha256_file(path) == hashlib.sha256(path.read_bytes()).hexdigest()


def test_meme_table_merges_same_content_files(fake: Dataset) -> None:
    table = build_meme_table(fake)
    hasher = ImageHasher(fake.media_root)

    unique_shas = {hasher.sha(p) for p in fake.library_images}
    assert len(table.entries) == len(unique_shas) < len(fake.library_images)
    copies = [p for p in fake.library_images if "_copy" in p]
    for copy in copies:
        original = copy.replace("_copy", "")
        assert table.sha_of(copy) == table.sha_of(original)


def test_meme_table_counts_and_representative_name(fake: Dataset) -> None:
    table = build_meme_table(fake)
    usage = Counter(o.meme_image for o in fake.occurrences)

    assert sum(e.count for e in table.entries) == len(fake.occurrences)
    for entry in table.entries:
        assert entry.filename in entry.paths
        assert usage[entry.filename] == max(usage[p] for p in entry.paths)
    counts = [e.count for e in table.entries]
    assert counts == sorted(counts, reverse=True)


def test_thread_key_prefers_thread_id(tmp_path: Path) -> None:
    hasher = ImageHasher(tmp_path)
    assert thread_key(Context("c1", "T9", root_text="x"), hasher) == "T9"


def test_thread_key_fallback_uses_image_content_not_name(tmp_path: Path) -> None:
    (tmp_path / "a.jpg").write_bytes(b"same")
    (tmp_path / "b.jpg").write_bytes(b"same")
    (tmp_path / "c.jpg").write_bytes(b"other")
    hasher = ImageHasher(tmp_path)

    key_a = thread_key(Context("1", None, "bài", ("a.jpg",)), hasher)
    key_b = thread_key(Context("2", None, "bài", ("b.jpg",)), hasher)
    key_c = thread_key(Context("3", None, "bài", ("c.jpg",)), hasher)
    key_d = thread_key(Context("4", None, "bài khác", ("a.jpg",)), hasher)

    assert key_a == key_b
    assert len({key_a, key_c, key_d}) == 3


def test_group_kfold_has_no_thread_leakage_and_covers_all(fake: Dataset) -> None:
    groups = thread_keys(fake, ImageHasher(fake.media_root))
    folds = group_kfold(groups, n_folds=5, seed=0)

    assert len(folds) == 5
    all_val = np.concatenate([f.val_idx for f in folds])
    assert sorted(all_val.tolist()) == list(range(len(groups)))
    for fold in folds:
        assert not {groups[i] for i in fold.train_idx} & {groups[i] for i in fold.val_idx}


def test_group_kfold_is_deterministic(fake: Dataset) -> None:
    groups = thread_keys(fake, ImageHasher(fake.media_root))
    first = group_kfold(groups, n_folds=5, seed=7)
    second = group_kfold(groups, n_folds=5, seed=7)
    assert all(np.array_equal(a.val_idx, b.val_idx) for a, b in zip(first, second))


def test_group_kfold_rejects_too_many_folds() -> None:
    with pytest.raises(ValueError, match="thread"):
        group_kfold(["a", "a", "b"], n_folds=3, seed=0)


def test_check_no_leakage_detects_shared_thread() -> None:
    with pytest.raises(LeakageError, match="t2"):
        check_no_leakage(["t1", "t2", "t2"], np.array([0, 1]), np.array([2]))
