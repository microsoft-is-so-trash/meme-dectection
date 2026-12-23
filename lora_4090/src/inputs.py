"""Ghép input cho hai tháp: tháp context (root + parent, text + ảnh) và tháp meme (ảnh + OCR).

Input: Context / MemeTable của data_io. Output: EncoderInput (text, đường dẫn ảnh, khoá ảnh = SHA).
Vì sao: (1) bỏ parent trùng root và ảnh trùng SHA để không lặp thông tin, giới hạn số ảnh để
không tràn bộ nhớ GPU; (2) KHÔNG dùng reply_text ở đây vì test ẩn không có reply;
(3) image_keys là SHA nên cache embedding không phụ thuộc tên file.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from src.data_io import ImageHasher, MemeTable
from src.schema import Context, Dataset

DEFAULT_MAX_CONTEXT_IMAGES = 2
ROOT_PREFIX = "Bài đăng: "
PARENT_PREFIX = "Bình luận: "


@dataclass(frozen=True)
class EncoderInput:
    text: str
    image_paths: tuple[Path, ...]
    image_keys: tuple[str, ...]


def _context_text(context: Context) -> str:
    root, parent = context.root_text.strip(), context.parent_text.strip()
    parts = [ROOT_PREFIX + root] if root else []
    if parent and parent != root:
        parts.append(PARENT_PREFIX + parent)
    return "\n".join(parts)


def context_input(
    context: Context, media_root: Path, hasher: ImageHasher, max_images: int = DEFAULT_MAX_CONTEXT_IMAGES
) -> EncoderInput:
    """Ảnh root trước, ảnh parent sau; bỏ ảnh trùng nội dung; tối đa max_images ảnh."""
    paths: list[Path] = []
    keys: list[str] = []
    for relative in (*context.root_images, *context.parent_images):
        sha = hasher.sha(relative)
        if sha in keys:
            continue
        keys.append(sha)
        paths.append(Path(media_root) / relative)
        if len(keys) == max_images:
            break
    return EncoderInput(_context_text(context), tuple(paths), tuple(keys))


def ocr_by_sha(dataset: Dataset, table: MemeTable) -> dict[str, str]:
    """OCR của mỗi meme: chuỗi không rỗng gặp nhiều nhất trong các occurrence cùng SHA."""
    texts: dict[str, Counter] = defaultdict(Counter)
    for occ in dataset.occurrences:
        if occ.ocr_text.strip():
            texts[table.sha_of(occ.meme_image)][occ.ocr_text.strip()] += 1
    return {sha: counter.most_common(1)[0][0] for sha, counter in texts.items()}


def meme_inputs(table: MemeTable, media_root: Path, ocr: Mapping[str, str]) -> tuple[EncoderInput, ...]:
    """Một input cho mỗi meme (theo SHA), cùng thứ tự với table.entries."""
    return tuple(
        EncoderInput(ocr.get(entry.sha, ""), (Path(media_root) / entry.filename,), (entry.sha,))
        for entry in table.entries
    )
