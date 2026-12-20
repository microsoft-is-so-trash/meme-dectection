"""Hàm dùng chung cho các adapter: đọc JSONL có báo số dòng, kiểm tra ảnh tồn tại, chuẩn hoá nhãn.

Input: đường dẫn file/ảnh, dict nhãn thô. Output: list dict, Labels.
Vì sao: lỗi dữ liệu phải báo rõ file và dòng nào, dừng ngay từ lúc đọc thay vì lỗi khó hiểu ở bước sau.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from src.schema import Labels

LABEL_FIELDS: tuple[str, ...] = ("target", "stance", "function", "context_requirement")


class AdapterError(ValueError):
    """Dữ liệu nguồn sai định dạng, thiếu file hoặc thiếu ảnh."""


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Đọc file JSONL, bỏ dòng trống; dòng hỏng báo lỗi kèm số dòng."""
    if not path.is_file():
        raise AdapterError(f"không tìm thấy file: {path}")
    rows = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise AdapterError(f"{path}:{lineno}: JSON không hợp lệ ({exc.msg})") from exc
    return rows


def require_keys(row: Mapping[str, Any], keys: Iterable[str], where: str) -> None:
    missing = [k for k in keys if k not in row]
    if missing:
        raise AdapterError(f"{where}: thiếu trường {missing}")


def check_images_exist(media_root: Path, paths: Iterable[str]) -> None:
    """Báo lỗi (liệt kê tối đa 5 file) nếu có ảnh được tham chiếu mà không có trên đĩa."""
    missing = sorted({p for p in paths if not (media_root / p).is_file()})
    if missing:
        raise AdapterError(f"thiếu {len(missing)} ảnh trong {media_root}, ví dụ: {missing[:5]}")


def _clean(value: Any) -> str | None:
    """Chuỗi rỗng hoặc None nghĩa là 'không có nhãn'."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def to_labels(raw: Mapping[str, Any] | None) -> Labels | None:
    """Dict nhãn thô → Labels; confidence chuyển sang int."""
    if not raw:
        return None
    confidence = _clean(raw.get("confidence"))
    return Labels(
        **{name: _clean(raw.get(name)) for name in LABEL_FIELDS},
        confidence=int(confidence) if confidence is not None else None,
    )
