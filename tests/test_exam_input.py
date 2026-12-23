"""Test cho src/exam_input.py: đọc context thi dạng lồng (gói B) và dạng phẳng (Đề §4.1), báo lỗi rõ ràng."""

import json
from pathlib import Path

import pytest

from src.adapters import AdapterError
from src.exam_input import load_exam_contexts, missing_images, without_images

NESTED = {"query_id": "q1", "context": {"root": "bài", "parent": None, "root_images": ["media/a.jpg"], "parent_images": []}}
FLAT = {"context_id": "c1", "root_text": "bài", "root_image": "media/a.jpg", "parent_text": "bl", "parent_image": None}


def _write(folder: Path, rows: list[dict], name: str = "contexts.jsonl", image: bool = True) -> Path:
    (folder / "media").mkdir(parents=True, exist_ok=True)
    if image:
        (folder / "media" / "a.jpg").write_bytes(b"x")
    (folder / name).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    return folder


def test_reads_nested_format_without_meme_or_labels(tmp_path: Path) -> None:
    exam = load_exam_contexts(_write(tmp_path, [NESTED]))
    assert exam.contexts[0].context_id == "q1"
    assert exam.contexts[0].root_images == ("media/a.jpg",)
    assert exam.contexts[0].parent_text == ""
    assert missing_images(exam) == ()


def test_reads_flat_format_and_single_unknown_filename(tmp_path: Path) -> None:
    exam = load_exam_contexts(_write(tmp_path, [FLAT], name="de_thi.jsonl"))
    assert (exam.contexts[0].context_id, exam.contexts[0].parent_text) == ("c1", "bl")
    assert exam.contexts[0].root_images == ("media/a.jpg",)


def test_unknown_format_names_the_fields_found(tmp_path: Path) -> None:
    with pytest.raises(AdapterError, match="tieu_de"):
        load_exam_contexts(_write(tmp_path, [{"context_id": "c1", "tieu_de": "x"}]))


def test_duplicate_context_id_raises(tmp_path: Path) -> None:
    with pytest.raises(AdapterError, match="trùng"):
        load_exam_contexts(_write(tmp_path, [NESTED, NESTED]))


def test_ambiguous_folder_raises(tmp_path: Path) -> None:
    _write(tmp_path, [NESTED], name="x.jsonl")
    with pytest.raises(AdapterError, match="nhiều file"):
        load_exam_contexts(_write(tmp_path, [NESTED], name="y.jsonl"))


def test_missing_images_are_listed_and_can_be_dropped(tmp_path: Path) -> None:
    exam = load_exam_contexts(_write(tmp_path, [NESTED], image=False))
    assert missing_images(exam) == ("media/a.jpg",)
    kept = without_images(exam, missing_images(exam))
    assert kept.contexts[0].root_images == () and kept.contexts[0].root_text == "bài"
