"""Luật cùng bài gốc: ưu tiên meme người khác đã dùng để trả lời cùng một bài gốc.

Input: các lượt dùng đã biết (context, chỉ số meme), context mới, điểm của mô hình gộp.
Output: ứng viên cùng bài gốc của từng context, và top-k đã đưa tối đa max_slots ứng viên lên đầu.
Vì sao: dưới một bài, nhiều người dùng lại cùng meme, kể cả meme rất hiếm trong toàn tập; popularity và
dual-encoder không thấy được điều này. Lượt có context TRÙNG Y HỆT context mới bị loại, vì dùng nó là tra lại
đáp án chứ không phải gợi ý. Không có ứng viên thì kết quả đúng bằng mô hình gốc.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from src.baselines import top_k_indices
from src.data_io import ImageHasher
from src.schema import Context


def _part_key(text: str, images: Sequence[str], hasher: ImageHasher) -> str:
    """Khoá của một phần context; rỗng nếu không có cả chữ lẫn ảnh. Bỏ qua hoa/thường, khoảng trắng, tên file."""
    words = " ".join(text.lower().split())
    shas = ",".join(sorted(hasher.sha(p) for p in images))
    return hashlib.sha1(f"{words}|{shas}".encode("utf-8")).hexdigest() if words or shas else ""


def context_keys(context: Context, hasher: ImageHasher) -> tuple[str, str]:
    """(khoá bài gốc, khoá parent). Parent giống hệt bài gốc thì coi như không có parent."""
    root = _part_key(context.root_text, context.root_images, hasher)
    parent = _part_key(context.parent_text, context.parent_images, hasher)
    return root, "" if parent == root else parent


@dataclass(frozen=True)
class SameRootMatch:
    counts: Mapping[int, int]  # chỉ số meme → số lượt dùng dưới cùng bài gốc, khác context
    n_same_context: int  # số lượt bị loại vì context trùng y hệt


@dataclass(frozen=True)
class SameRootIndex:
    usages: Mapping[str, tuple[tuple[str, int], ...]]  # khoá bài gốc → các (khoá parent, chỉ số meme)

    @classmethod
    def build(cls, contexts: Sequence[Context], meme_idx: Sequence[int], hasher: ImageHasher) -> SameRootIndex:
        if len(contexts) != len(meme_idx):
            raise ValueError(f"số context ({len(contexts)}) khác số meme ({len(meme_idx)})")
        grouped: dict[str, list[tuple[str, int]]] = defaultdict(list)
        for context, meme in zip(contexts, meme_idx):
            root, parent = context_keys(context, hasher)
            if root:
                grouped[root].append((parent, int(meme)))
        return cls({root: tuple(rows) for root, rows in grouped.items()})

    def lookup(self, context: Context, hasher: ImageHasher) -> SameRootMatch:
        root, parent = context_keys(context, hasher)
        rows = self.usages.get(root, ()) if root else ()
        counts = Counter(meme for p, meme in rows if p != parent)
        return SameRootMatch(dict(counts), len(rows) - sum(counts.values()))


def top_k_with_same_root(scores: np.ndarray, counts: Sequence[Mapping[int, int]], k: int, max_slots: int) -> np.ndarray:
    """Tối đa max_slots ứng viên cùng bài gốc (nhiều lượt trước, hoà thì theo điểm), rồi đến top-k của scores."""
    if not 0 <= max_slots <= k:
        raise ValueError(f"max_slots phải trong 0..{k}, nhận {max_slots}")
    if len(counts) != len(scores):
        raise ValueError(f"số dòng điểm ({len(scores)}) khác số context ({len(counts)})")
    return merge_same_root(top_k_indices(scores, k), scores, counts, max_slots)


def merge_same_root(base: np.ndarray, scores: np.ndarray, counts: Sequence[Mapping[int, int]],
                    max_slots: int) -> np.ndarray:
    """Như top_k_with_same_root nhưng nhận sẵn top-k của mô hình gốc, để thử nhiều mức mà không xếp hạng lại."""
    rows = []
    for ranked, score, count in zip(base.tolist(), scores, counts):
        first = sorted(count, key=lambda m: (-count[m], -score[m], m))[:max_slots]
        chosen = set(first)
        rows.append((first + [m for m in ranked if m not in chosen])[:len(ranked)])
    return np.array(rows, dtype=base.dtype).reshape(base.shape)
