"""Lớp xử lý dữ liệu sau adapter: SHA-256 ảnh, bảng meme theo SHA, khoá thread, chia fold theo thread.

Input: Dataset (src.schema). Output: MemeTable, danh sách khoá thread, các Fold (chỉ số train/val).
Vì sao: (1) Đề cấm trùng ảnh trong Top-20 kể cả khác tên → mỗi ứng viên là một SHA;
(2) các occurrence cùng thread dùng chung root post → chia ngẫu nhiên sẽ rò rỉ, nên chia theo thread.
Khoá thread: dùng thread_id nếu data có (data chính thức), không có thì băm root text + SHA ảnh root.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

import numpy as np
from sklearn.model_selection import GroupKFold

from src.schema import Context, Dataset

HASH_CHUNK_BYTES = 1 << 20


class LeakageError(RuntimeError):
    """Một thread xuất hiện ở cả train và val."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(HASH_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ImageHasher:
    """Tính SHA-256 theo đường dẫn tương đối, có cache để mỗi file chỉ đọc một lần."""

    def __init__(self, media_root: Path) -> None:
        self._root = Path(media_root)
        self._cache: dict[str, str] = {}

    def sha(self, relative_path: str) -> str:
        if relative_path not in self._cache:
            self._cache[relative_path] = sha256_file(self._root / relative_path)
        return self._cache[relative_path]


@dataclass(frozen=True)
class MemeEntry:
    """Một meme duy nhất theo nội dung. filename = tên dùng khi nộp bài (giữ nguyên tên gốc)."""

    sha: str
    filename: str
    paths: tuple[str, ...]
    count: int


@dataclass(frozen=True)
class MemeTable:
    """Thư viện ứng viên đã khử trùng, sắp theo số lần dùng giảm dần."""

    entries: tuple[MemeEntry, ...]
    sha_by_path: Mapping[str, str]

    def sha_of(self, path: str) -> str:
        return self.sha_by_path[path]


def _representative(paths: Sequence[str], usage: Counter) -> str:
    """Tên dùng nhiều nhất trong occurrence; hoà (hoặc chưa dùng) thì lấy tên nhỏ nhất theo thứ tự chữ."""
    return min(paths, key=lambda p: (-usage[p], p))


def build_meme_table(dataset: Dataset, hasher: ImageHasher | None = None) -> MemeTable:
    hasher = hasher or ImageHasher(dataset.media_root)
    sha_by_path = {path: hasher.sha(path) for path in dataset.library_images}
    paths_by_sha: dict[str, list[str]] = defaultdict(list)
    for path, sha in sha_by_path.items():
        paths_by_sha[sha].append(path)
    usage = Counter(occ.meme_image for occ in dataset.occurrences)
    count_by_sha = Counter(sha_by_path[occ.meme_image] for occ in dataset.occurrences)
    entries = [
        MemeEntry(sha, _representative(paths, usage), tuple(sorted(paths)), count_by_sha[sha])
        for sha, paths in paths_by_sha.items()
    ]
    entries.sort(key=lambda e: (-e.count, e.filename))
    return MemeTable(tuple(entries), MappingProxyType(sha_by_path))


def thread_key(context: Context, hasher: ImageHasher) -> str:
    if context.thread_id is not None:
        return context.thread_id
    image_shas = ",".join(hasher.sha(p) for p in context.root_images)
    raw = f"{context.root_text}|{image_shas}".encode("utf-8")
    return "h:" + hashlib.sha1(raw).hexdigest()[:16]


def thread_keys(dataset: Dataset, hasher: ImageHasher | None = None) -> tuple[str, ...]:
    """Khoá thread cho từng occurrence, cùng thứ tự với dataset.occurrences."""
    hasher = hasher or ImageHasher(dataset.media_root)
    return tuple(thread_key(occ.context, hasher) for occ in dataset.occurrences)


@dataclass(frozen=True)
class Fold:
    train_idx: np.ndarray
    val_idx: np.ndarray


def check_no_leakage(groups: Sequence[str], train_idx: np.ndarray, val_idx: np.ndarray) -> None:
    shared = {groups[i] for i in train_idx} & {groups[i] for i in val_idx}
    if shared:
        raise LeakageError(f"{len(shared)} thread nằm ở cả train và val, ví dụ: {sorted(shared)[:5]}")


def group_kfold(groups: Sequence[str], n_folds: int, seed: int) -> tuple[Fold, ...]:
    """GroupKFold có xáo trộn theo seed; dừng ngay nếu phát hiện rò thread."""
    n_groups = len(set(groups))
    if n_folds > n_groups:
        raise ValueError(f"cần ít nhất {n_folds} thread để chia {n_folds} fold, hiện chỉ có {n_groups}")
    splitter = GroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    index = np.arange(len(groups))
    folds = []
    for train_idx, val_idx in splitter.split(index, groups=list(groups)):
        check_no_leakage(groups, train_idx, val_idx)
        folds.append(Fold(train_idx, val_idx))
    return tuple(folds)
