"""Test cho src/adapters: data giả và context_A phải được đọc về đúng schema chung."""

import json
from pathlib import Path

import pytest

from src.adapters import AdapterError, load_dataset
from src.fake_data import FakeSpec, generate
from src.schema import Dataset

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def fake_dataset(tmp_path_factory: pytest.TempPathFactory) -> Dataset:
    root = tmp_path_factory.mktemp("fake")
    generate(root, FakeSpec(n_memes=30, n_threads=40, n_test=10, n_duplicates=3, seed=2))
    return load_dataset("fake", root)


def test_fake_adapter_reads_schema(fake_dataset: Dataset) -> None:
    assert fake_dataset.occurrences
    assert len(fake_dataset.test_contexts) == 10
    occ = fake_dataset.occurrences[0]
    assert occ.context.thread_id is not None
    assert occ.labels is not None and occ.labels.function
    assert set(o.meme_image for o in fake_dataset.occurrences) <= set(fake_dataset.library_images)
    assert all(fake_dataset.resolve(p).is_file() for p in fake_dataset.library_images)


def test_fake_test_contexts_are_contexts_only(fake_dataset: Dataset) -> None:
    ctx = fake_dataset.test_contexts[0]
    assert ctx.context_id.startswith("CTX_")
    assert not hasattr(ctx, "reply_text")


def test_unknown_adapter_raises() -> None:
    with pytest.raises(AdapterError, match="không có adapter"):
        load_dataset("khong_ton_tai", ROOT)


def _write_context_a(root: Path, rows: list[dict]) -> None:
    (root / "media").mkdir(parents=True)
    for name in ("m1.jpg", "m2.png", "r.jpg"):
        (root / "media" / name).write_bytes(name.encode())
    (root / "contexts.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
    )


def _row(a_id: str, meme: str, stance: str, ctx_req: str = "root_needed") -> dict:
    context = {"root": "bài gốc", "parent": "bài gốc", "reply": "haha",
               "root_images": ["media/r.jpg"], "parent_images": ["media/r.jpg"]}
    labels = {"target": "entity_in_context", "stance": stance, "function": "humor",
              "context_requirement": ctx_req, "confidence": "2"}
    return {"a_id": a_id, "context": context, "labels": labels, "meme": meme}


def test_context_a_merges_repeated_rows_with_majority_labels(tmp_path: Path) -> None:
    _write_context_a(tmp_path, [
        _row("a1", "media/m1.jpg", "neutral", ""),
        _row("a2", "media/m1.jpg", "mock"),
        _row("a3", "media/m1.jpg", "neutral"),
        _row("a4", "media/m2.png", "support"),
    ])

    ds = load_dataset("context_a", tmp_path)

    assert len(ds.occurrences) == 2
    first = ds.occurrences[0]
    assert first.occurrence_id == "a1"
    assert first.labels.stance == "neutral"
    assert first.labels.context_requirement == "root_needed"
    assert first.labels.confidence == 2
    assert first.reply_text == "haha"
    assert first.context.root_images == ("media/r.jpg",)
    assert first.context.thread_id is None
    assert ds.library_images == ("media/m1.jpg", "media/m2.png")


def test_context_a_missing_image_raises(tmp_path: Path) -> None:
    _write_context_a(tmp_path, [_row("a1", "media/khong_co.jpg", "neutral")])

    with pytest.raises(AdapterError, match="khong_co.jpg"):
        load_dataset("context_a", tmp_path)


REAL_CONTEXT_A = ROOT / "data" / "context_A"


@pytest.mark.skipif(not (REAL_CONTEXT_A / "contexts.jsonl").is_file(), reason="chưa giải nén context_A")
def test_context_a_real_package_has_11077_occurrences() -> None:
    ds = load_dataset("context_a", REAL_CONTEXT_A)

    assert len(ds.occurrences) == 11077
    assert len(ds.library_images) == 7034
