"""Adapter đọc từng nguồn dữ liệu (data giả, context_A, data chính thức) về một schema chung.

Input: tên adapter (từ config data.adapter) + thư mục dữ liệu. Output: src.schema.Dataset.
Vì sao tách adapter: khi có data chính thức chỉ cần viết thêm một file ở đây,
phần còn lại của pipeline (split, encode, train, rank) không phải sửa.
"""

from __future__ import annotations

from importlib import import_module
from pathlib import Path

from src.adapters._common import AdapterError
from src.schema import Dataset

ADAPTERS: dict[str, str] = {
    "fake": "src.adapters.fake",
    "context_a": "src.adapters.context_a",
    "context_ab": "src.adapters.context_ab",
    "official": "src.adapters.official",
}

__all__ = ["ADAPTERS", "AdapterError", "load_dataset"]


def load_dataset(name: str, root: str | Path) -> Dataset:
    """Đọc dữ liệu bằng adapter có tên `name`; mỗi module adapter có hàm load(root) -> Dataset."""
    if name not in ADAPTERS:
        raise AdapterError(f"không có adapter '{name}'; các adapter hiện có: {sorted(ADAPTERS)}")
    module = import_module(ADAPTERS[name])
    return module.load(Path(root))
