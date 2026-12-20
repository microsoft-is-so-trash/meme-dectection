"""Adapter cho data giả do src/fake_data.py sinh ra (định dạng phẳng, tên trường giống Đề §4.1).

Input: thư mục chứa occurrences.jsonl, test_contexts.jsonl, library.txt, media/.
Output: Dataset. Vì sao: data giả có thread_id như data chính thức, nên adapter chính thức
sau này có thể dùng lại gần như nguyên hàm _to_context ở đây.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.adapters._common import AdapterError, check_images_exist, read_jsonl, require_keys, to_labels
from src.schema import Context, Dataset, Occurrence

CONTEXT_KEYS: tuple[str, ...] = ("thread_id", "root_text", "root_image", "parent_text", "parent_image")
OCCURRENCE_KEYS: tuple[str, ...] = ("occurrence_id", "meme_image", *CONTEXT_KEYS)


def _to_context(row: Mapping[str, Any], context_id: str) -> Context:
    return Context(
        context_id=context_id,
        thread_id=str(row["thread_id"]),
        root_text=row.get("root_text") or "",
        root_images=tuple(row.get("root_image") or ()),
        parent_text=row.get("parent_text") or "",
        parent_images=tuple(row.get("parent_image") or ()),
        thread_depth=row.get("thread_depth"),
    )


def _to_occurrence(row: Mapping[str, Any], where: str) -> Occurrence:
    require_keys(row, OCCURRENCE_KEYS, where)
    occurrence_id = str(row["occurrence_id"])
    return Occurrence(
        occurrence_id=occurrence_id,
        context=_to_context(row, occurrence_id),
        meme_image=row["meme_image"],
        reply_text=row.get("reply_text") or "",
        ocr_text=row.get("ocr_text") or "",
        meme_id=row.get("meme_id"),
        labels=to_labels(row.get("labels")),
    )


def load(root: Path) -> Dataset:
    occ_path = root / "occurrences.jsonl"
    occurrences = tuple(
        _to_occurrence(row, f"{occ_path}:{i}") for i, row in enumerate(read_jsonl(occ_path), start=1)
    )
    test_path = root / "test_contexts.jsonl"
    test_rows = read_jsonl(test_path) if test_path.is_file() else []
    for i, row in enumerate(test_rows, start=1):
        require_keys(row, ("context_id", *CONTEXT_KEYS), f"{test_path}:{i}")
    test_contexts = tuple(_to_context(row, str(row["context_id"])) for row in test_rows)

    library_path = root / "library.txt"
    if not library_path.is_file():
        raise AdapterError(f"không tìm thấy {library_path}")
    library = tuple(dict.fromkeys(library_path.read_text(encoding="utf-8").split()))
    unknown = {o.meme_image for o in occurrences} - set(library)
    if unknown:
        raise AdapterError(f"{len(unknown)} meme không có trong library.txt, ví dụ: {sorted(unknown)[:5]}")

    context_images = [p for c in (*(o.context for o in occurrences), *test_contexts)
                      for p in (*c.root_images, *c.parent_images)]
    check_images_exist(root, [*library, *context_images])
    return Dataset("fake", root, occurrences, library, test_contexts)
