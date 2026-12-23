"""Adapter cho gói chính thức Context A (pool tra cứu) + Context B (query kèm targets.jsonl).

Input: thư mục chứa context_A/ và context_B/ (đã giải nén). Output: Dataset (occurrence = A đã gộp,
test_contexts = 200 query B) và QuerySet (đáp án theo occurrence và theo meme của từng query).
Vì sao: A lặp cùng (context, meme) cho nhiều người gán → gộp như adapter context_a; README của A
nói a_id cùng occurrence là đáp án tương đương, nên đáp án được quy về occurrence_id. Mọi đường dẫn
ảnh tính từ thư mục gốc (tiền tố context_A/ hoặc context_B/), tên file meme giữ nguyên.
Nhiều context B trùng y hệt context A → dùng leak_free_occurrences() trước khi train/kNN.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from src.adapters._common import AdapterError, check_images_exist, read_jsonl, require_keys
from src.adapters.context_a import CONTEXT_KEYS, _group_rows, _to_occurrence
from src.data_io import ImageHasher, thread_key
from src.schema import Context, Dataset, Occurrence, library_from_occurrences

A_DIR = "context_A"
B_DIR = "context_B"


@dataclass(frozen=True)
class QuerySet:
    """Đáp án của các query B. Mọi dict đều khoá theo query_id.

    target_occurrences: occurrence_id (của Dataset) đúng; target_memes: đường dẫn meme của các
    occurrence đó (so theo SHA ở bước chấm); query_memes: meme mà người gán B đã chọn.
    """

    target_occurrences: dict[str, frozenset[str]]
    target_memes: dict[str, frozenset[str]]
    query_memes: dict[str, str]


def _prefix(occ: Occurrence, folder: str) -> Occurrence:
    ctx = occ.context
    new_ctx = replace(
        ctx,
        root_images=tuple(f"{folder}/{p}" for p in ctx.root_images),
        parent_images=tuple(f"{folder}/{p}" for p in ctx.parent_images),
    )
    return replace(occ, context=new_ctx, meme_image=f"{folder}/{occ.meme_image}")


def _load_a(root: Path) -> tuple[tuple[Occurrence, ...], dict[str, str]]:
    """Occurrence đã gộp + bảng a_id → occurrence_id (mọi a_id trong nhóm trỏ về a_id đầu tiên)."""
    path = root / A_DIR / "contexts.jsonl"
    groups = _group_rows(read_jsonl(path), path)
    occurrences, a_to_occ = [], {}
    for group in groups.values():
        occ = _prefix(_to_occurrence(group), A_DIR)
        occurrences.append(occ)
        a_to_occ.update({str(r["a_id"]): occ.occurrence_id for r in group})
    return tuple(occurrences), a_to_occ


def _query_context(row: dict[str, Any], where: str) -> Context:
    require_keys(row, ("query_id", "context", "meme"), where)
    require_keys(row["context"], CONTEXT_KEYS, f"{where} (context)")
    ctx = row["context"]
    return Context(
        context_id=str(row["query_id"]),
        thread_id=None,
        root_text=ctx["root"] or "",
        root_images=tuple(f"{B_DIR}/{p}" for p in ctx["root_images"]),
        parent_text=ctx["parent"] or "",
        parent_images=tuple(f"{B_DIR}/{p}" for p in ctx["parent_images"]),
    )


def annotation_counts(root: Path) -> dict[str, int]:
    """occurrence_id → số dòng nhãn trong A (số lượt người gán nhãn cùng một occurrence)."""
    path = root / A_DIR / "contexts.jsonl"
    return {str(g[0]["a_id"]): len(g) for g in _group_rows(read_jsonl(path), path).values()}


def _load_targets(path: Path, a_to_occ: dict[str, str], query_ids: set[str]) -> dict[str, frozenset[str]]:
    targets: dict[str, frozenset[str]] = {}
    for i, row in enumerate(read_jsonl(path), start=1):
        require_keys(row, ("query_id", "a_ids"), f"{path}:{i}")
        qid = str(row["query_id"])
        if qid not in query_ids:
            raise AdapterError(f"{path}:{i}: query_id {qid} không có trong contexts.jsonl của B")
        unknown = [a for a in row["a_ids"] if str(a) not in a_to_occ]
        if unknown:
            raise AdapterError(f"{path}:{i}: {len(unknown)} a_id không có trong Context A, ví dụ {unknown[:3]}")
        targets[qid] = frozenset(a_to_occ[str(a)] for a in row["a_ids"])
    return targets


def load_with_queries(root: Path) -> tuple[Dataset, QuerySet]:
    occurrences, a_to_occ = _load_a(root)
    b_path = root / B_DIR / "contexts.jsonl"
    b_rows = read_jsonl(b_path)
    queries = tuple(_query_context(r, f"{b_path}:{i}") for i, r in enumerate(b_rows, start=1))
    query_memes = {str(r["query_id"]): f"{B_DIR}/{r['meme']}" for r in b_rows}

    targets_path = root / B_DIR / "targets.jsonl"
    target_occ = _load_targets(targets_path, a_to_occ, set(query_memes)) if targets_path.is_file() else {}
    meme_of = {o.occurrence_id: o.meme_image for o in occurrences}
    target_memes = {q: frozenset(meme_of[o] for o in occs) for q, occs in target_occ.items()}

    library = library_from_occurrences(occurrences)
    images = [p for o in occurrences for p in (*o.context.root_images, *o.context.parent_images)]
    images += [p for q in queries for p in (*q.root_images, *q.parent_images)]
    check_images_exist(root, [*library, *images, *query_memes.values()])

    dataset = Dataset("context_ab", root, occurrences, library, test_contexts=queries)
    return dataset, QuerySet(target_occ, target_memes, query_memes)


def load(root: Path) -> Dataset:
    return load_with_queries(root)[0]


def _context_key(ctx: Context) -> tuple:
    """So sánh nội dung context, bỏ tiền tố thư mục của ảnh (A và B lưu cùng ảnh ở hai nơi)."""
    strip = lambda paths: tuple(Path(p).name for p in paths)  # noqa: E731
    return (ctx.root_text, strip(ctx.root_images), ctx.parent_text, strip(ctx.parent_images))


def leak_free_occurrences(dataset: Dataset) -> tuple[Occurrence, ...]:
    """Occurrence A dùng được để train/kNN: bỏ các occurrence có context trùng một query B.

    Không bỏ thì mô hình chỉ cần 'tra lại' context B trong A, Recall@20 tăng giả tạo.
    """
    query_keys = {_context_key(q) for q in dataset.test_contexts}
    return tuple(o for o in dataset.occurrences if _context_key(o.context) not in query_keys)


def leak_free_mask(dataset: Dataset, hasher: ImageHasher) -> np.ndarray:
    """Mặt nạ occurrence A dùng được để train: bỏ mọi occurrence cùng bài gốc hoặc trùng context với query B."""
    query_keys = {_context_key(q) for q in dataset.test_contexts}
    query_threads = {thread_key(q, hasher) for q in dataset.test_contexts}
    return np.array([_context_key(o.context) not in query_keys and thread_key(o.context, hasher) not in query_threads
                     for o in dataset.occurrences])
