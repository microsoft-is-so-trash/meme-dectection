"""Đọc file cấu hình YAML (configs/*.yaml) và kiểm tra đủ các mục bắt buộc.

Input: đường dẫn file YAML. Output: cấu hình dạng mapping chỉ đọc (lồng nhau).
Vì sao chỉ đọc: mọi bước của pipeline dùng chung một cấu hình; không cho sửa giữa chừng
để kết quả chạy luôn khớp với file config đã lưu kèm (tái lập được khi vấn đáp).
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

import yaml

REQUIRED_SECTIONS: tuple[str, ...] = ("seed", "data", "split", "encoder", "retrieval", "dual_encoder")
REQUIRED_DATA_KEYS: tuple[str, ...] = ("adapter", "root", "out_dir")


class ConfigError(ValueError):
    """Lỗi cấu hình: thiếu file, sai cú pháp YAML hoặc thiếu mục bắt buộc."""


def _freeze(value: Any) -> Any:
    """Chuyển dict/list lồng nhau thành MappingProxyType/tuple để không sửa được."""
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


def _validate(raw: Mapping[str, Any], path: Path) -> None:
    missing = [name for name in REQUIRED_SECTIONS if name not in raw]
    if missing:
        raise ConfigError(f"{path}: thiếu mục bắt buộc {missing}")
    data = raw["data"]
    if not isinstance(data, Mapping):
        raise ConfigError(f"{path}: mục 'data' phải là mapping")
    missing_data = [key for key in REQUIRED_DATA_KEYS if key not in data]
    if missing_data:
        raise ConfigError(f"{path}: mục 'data' thiếu {missing_data}")


def load_config(path: str | Path) -> Mapping[str, Any]:
    """Đọc và kiểm tra file cấu hình, trả về mapping chỉ đọc."""
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"không tìm thấy file cấu hình: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: YAML không hợp lệ ({exc})") from exc
    if not isinstance(raw, Mapping):
        raise ConfigError(f"{path}: nội dung phải là mapping ở cấp ngoài cùng")
    _validate(raw, path)
    return _freeze(raw)
