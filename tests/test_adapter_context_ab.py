"""Test cho src/adapters/context_ab.py: gộp A, đọc query B, map targets về occurrence, lọc rò rỉ."""

import json
from pathlib import Path

import pytest

from src.adapters import AdapterError, load_dataset
from src.adapters.context_ab import leak_free_occurrences, load_with_queries

ROOT = Path(__file__).resolve().parents[1]


def _ctx(root: str, parent: str = "", root_images: list[str] | None = None) -> dict:
    return {"root": root, "parent": parent, "reply": "", "root_images": root_images or [], "parent_images": []}


def _labels() -> dict:
    return {"target": "entity_in_context", "stance": "neutral", "function": "humor",
            "context_requirement": "root_needed", "confidence": "2"}


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")


def _touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(path.name.encode())


def _make(tmp: Path, targets: list[dict] | None = None) -> Path:
    for name in ("m1.jpg", "m2.jpg", "r.jpg"):
        _touch(tmp / "context_A" / "media" / name)
    for name in ("m1.jpg", "rb.jpg"):
        _touch(tmp / "context_B" / "media" / name)
    _write(tmp / "context_A" / "contexts.jsonl", [
        {"a_id": "a1", "context": _ctx("bài 1", root_images=["media/r.jpg"]), "labels": _labels(), "meme": "media/m1.jpg"},
        {"a_id": "a2", "context": _ctx("bài 1", root_images=["media/r.jpg"]), "labels": _labels(), "meme": "media/m1.jpg"},
        {"a_id": "a3", "context": _ctx("bài 2"), "labels": _labels(), "meme": "media/m2.jpg"},
    ])
    _write(tmp / "context_B" / "contexts.jsonl", [
        {"query_id": "q1", "context": _ctx("bài 1", root_images=["media/r.jpg"]), "labels": _labels(), "meme": "media/m1.jpg"},
        {"query_id": "q2", "context": _ctx("bài mới", root_images=["media/rb.jpg"]), "labels": _labels(), "meme": "media/m1.jpg"},
    ])
    _touch(tmp / "context_B" / "media" / "r.jpg")
    _write(tmp / "context_B" / "targets.jsonl", targets if targets is not None else [
        {"query_id": "q1", "a_ids": ["a2"]},
        {"query_id": "q2", "a_ids": ["a1", "a3"]},
    ])
    return tmp


def test_loads_pool_queries_and_maps_targets_to_occurrences(tmp_path: Path) -> None:
    ds, qs = load_with_queries(_make(tmp_path))

    assert [o.occurrence_id for o in ds.occurrences] == ["a1", "a3"]
    assert ds.library_images == ("context_A/media/m1.jpg", "context_A/media/m2.jpg")
    assert [c.context_id for c in ds.test_contexts] == ["q1", "q2"]
    assert ds.test_contexts[1].root_images == ("context_B/media/rb.jpg",)
    assert qs.target_occurrences["q1"] == frozenset({"a1"})  # a2 cùng occurrence với a1
    assert qs.target_memes["q2"] == frozenset({"context_A/media/m1.jpg", "context_A/media/m2.jpg"})
    assert qs.query_memes["q1"] == "context_B/media/m1.jpg"
    assert ds.resolve(ds.library_images[0]).is_file()


def test_registered_in_load_dataset(tmp_path: Path) -> None:
    assert load_dataset("context_ab", _make(tmp_path)).name == "context_ab"


def test_unknown_target_a_id_raises(tmp_path: Path) -> None:
    with pytest.raises(AdapterError, match="không có trong Context A"):
        load_with_queries(_make(tmp_path, targets=[{"query_id": "q1", "a_ids": ["a_khong_co"]}]))


def test_leak_free_drops_occurrences_with_query_context(tmp_path: Path) -> None:
    ds, _ = load_with_queries(_make(tmp_path))
    assert [o.occurrence_id for o in leak_free_occurrences(ds)] == ["a3"]


REAL = ROOT / "data"


@pytest.mark.skipif(not (REAL / "context_B" / "targets.jsonl").is_file(), reason="chưa giải nén gói A/B")
def test_real_package_counts() -> None:
    ds, qs = load_with_queries(REAL)
    assert len(ds.occurrences) == 11077
    assert len(ds.library_images) == 7034
    assert len(ds.test_contexts) == 200
    assert len(qs.target_occurrences) == 200
    assert all(qs.target_occurrences.values())
