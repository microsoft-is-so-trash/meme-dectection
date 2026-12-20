"""Schema chung của pipeline: mọi adapter phải trả dữ liệu về đúng các kiểu ở đây.

Input: không có (chỉ định nghĩa kiểu). Output: Context, Labels, Occurrence, Dataset.
Vì sao: tên trường bám theo Đề §4.1 (root/parent text + ảnh, reply_text, ocr_text, thread_depth, meme_id)
để khi có data chính thức chỉ viết adapter mới; dataclass frozen để không bước nào sửa dữ liệu gốc.
Đường dẫn ảnh luôn là đường dẫn TƯƠNG ĐỐI so với Dataset.media_root, giữ nguyên tên file gốc.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Context:
    """Ngữ cảnh hội thoại: thứ mô hình được thấy (train và test giống nhau). KHÔNG chứa reply."""

    context_id: str
    thread_id: str | None
    root_text: str = ""
    root_images: tuple[str, ...] = ()
    parent_text: str = ""
    parent_images: tuple[str, ...] = ()
    thread_depth: int | None = None


@dataclass(frozen=True)
class Labels:
    """Nhãn ngữ dụng của một occurrence (Đề §3.3). None = nguồn dữ liệu không có nhãn đó."""

    target: str | None = None
    stance: str | None = None
    function: str | None = None
    context_requirement: str | None = None
    confidence: int | None = None


@dataclass(frozen=True)
class Occurrence:
    """Một lần meme được dùng để trả lời một context (một tương tác dương context → meme)."""

    occurrence_id: str
    context: Context
    meme_image: str
    reply_text: str = ""
    ocr_text: str = ""
    meme_id: str | None = None
    labels: Labels | None = None


@dataclass(frozen=True)
class Dataset:
    """Toàn bộ dữ liệu một nguồn sau khi qua adapter.

    library_images: thư viện meme ứng viên. Nếu nguồn không cho riêng thì là tập meme_image
    xuất hiện trong occurrences. test_contexts: context cần đề xuất (rỗng nếu nguồn không có).
    """

    name: str
    media_root: Path
    occurrences: tuple[Occurrence, ...]
    library_images: tuple[str, ...]
    test_contexts: tuple[Context, ...] = field(default=())

    def resolve(self, relative_path: str) -> Path:
        """Đường dẫn tuyệt đối của một ảnh trong dataset."""
        return self.media_root / relative_path


def library_from_occurrences(occurrences: tuple[Occurrence, ...]) -> tuple[str, ...]:
    """Thư viện mặc định: các file meme khác nhau theo thứ tự xuất hiện đầu tiên."""
    return tuple(dict.fromkeys(occ.meme_image for occ in occurrences))
