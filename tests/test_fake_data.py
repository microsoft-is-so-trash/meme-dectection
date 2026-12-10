"""Test cho src/fake_data.py: data giả phải có đủ các 'cái bẫy' của data thật."""

import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

from src.fake_data import FakeSpec, generate

SPEC = FakeSpec(n_memes=40, n_threads=60, n_test=20, n_duplicates=4, seed=1)


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def fake_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("fake")
    generate(root, SPEC)
    return root


def test_writes_expected_files(fake_root: Path) -> None:
    for name in ("occurrences.jsonl", "test_contexts.jsonl", "test_answers.jsonl", "library.txt", "README.txt"):
        assert (fake_root / name).is_file()
    assert len(_read_jsonl(fake_root / "test_contexts.jsonl")) == SPEC.n_test


def test_every_referenced_image_exists(fake_root: Path) -> None:
    rows = _read_jsonl(fake_root / "occurrences.jsonl") + _read_jsonl(fake_root / "test_contexts.jsonl")
    paths = {r["meme_image"] for r in rows if "meme_image" in r}
    paths |= {p for r in rows for key in ("root_image", "parent_image") for p in r[key]}
    assert paths
    assert all((fake_root / p).is_file() for p in paths)


def test_contains_duplicate_images_with_different_names(fake_root: Path) -> None:
    memes = {r["meme_image"] for r in _read_jsonl(fake_root / "occurrences.jsonl")}
    by_sha = Counter(_sha(fake_root / m) for m in memes)
    assert any(count > 1 for count in by_sha.values())


def test_has_long_tail_threads_and_missing_fields(fake_root: Path) -> None:
    rows = _read_jsonl(fake_root / "occurrences.jsonl")
    meme_counts = sorted(Counter(r["meme_image"] for r in rows).values(), reverse=True)
    assert meme_counts[0] >= 5 * meme_counts[-1]
    assert max(Counter(r["thread_id"] for r in rows).values()) >= 3
    assert any(r["parent_text"] == r["root_text"] and r["parent_image"] == r["root_image"] for r in rows)
    assert any(r["root_text"] == "" for r in rows)
    assert any(r["ocr_text"] == "" for r in rows)


def test_answers_are_in_library_and_test_threads_are_new(fake_root: Path) -> None:
    rows = _read_jsonl(fake_root / "occurrences.jsonl")
    library = (fake_root / "library.txt").read_text(encoding="utf-8").split()
    assert {r["meme_image"] for r in rows} <= set(library)
    library_shas = {_sha(fake_root / p) for p in library}
    answers = _read_jsonl(fake_root / "test_answers.jsonl")
    assert all(_sha(fake_root / a["meme_image"]) in library_shas for a in answers)
    test_threads = {c["thread_id"] for c in _read_jsonl(fake_root / "test_contexts.jsonl")}
    assert not test_threads & {r["thread_id"] for r in rows}


def test_test_contexts_have_no_reply_or_answer(fake_root: Path) -> None:
    for ctx in _read_jsonl(fake_root / "test_contexts.jsonl"):
        assert "reply_text" not in ctx
        assert "meme_image" not in ctx


def test_generation_is_deterministic(tmp_path: Path, fake_root: Path) -> None:
    generate(tmp_path, SPEC)
    for name in ("occurrences.jsonl", "test_contexts.jsonl", "test_answers.jsonl"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (fake_root / name).read_text(encoding="utf-8")
