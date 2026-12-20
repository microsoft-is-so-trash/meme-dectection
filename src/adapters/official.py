"""Adapter cho DATA CHÍNH THỨC giai đoạn 2. Chưa viết vì chưa có data (KE_HOACH_PIPELINE.md P8).

Input: thư mục data chính thức. Output: Dataset với thread_id lấy trực tiếp từ data.
Vì sao để khung trống: không đoán định dạng; khi có data chỉ cần viết hàm load() ở đây,
nhiều khả năng dùng lại src/adapters/fake.py (cùng tên trường theo Đề §4.1).
"""

from __future__ import annotations

from pathlib import Path

from src.adapters._common import AdapterError
from src.schema import Dataset


def load(root: Path) -> Dataset:
    raise AdapterError(
        f"adapter 'official' chưa được viết: cần xem định dạng data chính thức trong {root} trước"
    )
