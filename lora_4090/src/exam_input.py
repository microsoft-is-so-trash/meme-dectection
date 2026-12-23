"""Đọc thư mục context thi (Đề §5): nơi DUY NHẤT phải sửa khi định dạng đề thật được công bố.

Input: thư mục chứa một file .jsonl (hoặc đường dẫn thẳng tới file đó) + ảnh. Output: ExamInput (thư mục gốc, Context).
Vì sao tách riêng: định dạng thật chưa biết. Hiện nhận hai dạng đã gặp: dạng lồng của gói B (query_id + context)
và dạng phẳng theo Đề §4.1 (context_id + root_text...). Dạng khác thì báo lỗi kèm tên trường tìm thấy:
viết thêm một hàm _from_... rồi gọi trong _to_context, các bước sau không phải đổi.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from src.adapters._common import AdapterError, read_jsonl
from src.schema import Context

KNOWN_FILES = ("contexts.jsonl", "test_contexts.jsonl")
ID_KEYS = ("context_id", "query_id")


@dataclass(frozen=True)
class ExamInput:
    media_root: Path
    contexts: tuple[Context, ...]


def _images(value: Any) -> tuple[str, ...]:
    if not value:
        return ()
    return (value,) if isinstance(value, str) else tuple(value)


def _from_nested(context_id: str, ctx: Mapping[str, Any]) -> Context:
    return Context(context_id, None, ctx.get("root") or "", _images(ctx.get("root_images")),
                   ctx.get("parent") or "", _images(ctx.get("parent_images")))


def _from_flat(context_id: str, row: Mapping[str, Any]) -> Context:
    return Context(context_id, None, row.get("root_text") or "", _images(row.get("root_image")),
                   row.get("parent_text") or "", _images(row.get("parent_image")))


def _to_context(row: Mapping[str, Any], where: str) -> Context:
    context_id = next((str(row[key]) for key in ID_KEYS if row.get(key)), None)
    if context_id is not None:
        nested = row.get("context")
        if isinstance(nested, Mapping) and "root" in nested:
            return _from_nested(context_id, nested)
        if "root_text" in row:
            return _from_flat(context_id, row)
    raise AdapterError(f"{where}: định dạng đề chưa hỗ trợ, các trường có trong file: {sorted(row)}. "
                       "Sửa _to_context trong src/exam_input.py")


def _find_file(path: Path) -> Path:
    if path.is_file():
        return path
    for name in KNOWN_FILES:
        if (path / name).is_file():
            return path / name
    found = sorted(path.glob("*.jsonl")) if path.is_dir() else []
    if len(found) != 1:
        problem = f"có nhiều file .jsonl {[f.name for f in found]}" if found else "không có file .jsonl nào"
        raise AdapterError(f"{path}: {problem}; hãy truyền thẳng đường dẫn tới file context")
    return found[0]


def load_exam_contexts(path: str | Path) -> ExamInput:
    """Đọc context theo đúng thứ tự trong đề. Không kiểm tra ảnh, để file dự phòng vẫn tạo được khi thiếu ảnh."""
    file = _find_file(Path(path))
    contexts = tuple(_to_context(row, f"{file}:{i}") for i, row in enumerate(read_jsonl(file), start=1))
    if not contexts:
        raise AdapterError(f"{file}: không có context nào")
    repeated = [cid for cid, n in Counter(c.context_id for c in contexts).items() if n > 1]
    if repeated:
        raise AdapterError(f"{file}: context_id bị trùng, ví dụ {repeated[:5]}")
    return ExamInput(file.parent, contexts)


def missing_images(exam: ExamInput) -> tuple[str, ...]:
    paths = {p for c in exam.contexts for p in (*c.root_images, *c.parent_images)}
    return tuple(sorted(p for p in paths if not (exam.media_root / p).is_file()))


def without_images(exam: ExamInput, dropped: Collection[str]) -> ExamInput:
    """Bản sao của đề đã bỏ các ảnh trong `dropped`, giữ nguyên text và ảnh còn lại."""
    def keep(paths: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(p for p in paths if p not in dropped)

    return replace(exam, contexts=tuple(
        replace(c, root_images=keep(c.root_images), parent_images=keep(c.parent_images)) for c in exam.contexts))
