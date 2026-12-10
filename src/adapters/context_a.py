"""Adapter cho snapshot context_A (contexts.jsonl + media/), CHỈ để kiểm tra định dạng thật.

Input: thư mục context_A đã giải nén. Output: Dataset (không có thread_id, không có test).
Vì sao gộp dòng: snapshot lặp cùng một (context, meme) nhiều lần với nhãn của nhiều người gán
(21.098 dòng → 9.330 occurrence). Mỗi nhóm thành một occurrence, nhãn lấy theo đa số (bỏ giá trị rỗng).
Snapshot này chưa qua verification: không train và không báo cáo số liệu trên nó.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from src.adapters._common import LABEL_FIELDS, check_images_exist, read_jsonl, require_keys, to_labels
from src.schema import Context, Dataset, Occurrence, library_from_occurrences

CONTEXT_KEYS: tuple[str, ...] = ("root", "parent", "reply", "root_images", "parent_images")


def _majority(values: Sequence[Any]) -> Any:
    """Giá trị xuất hiện nhiều nhất, bỏ rỗng; hoà thì lấy giá trị gặp trước."""
    kept = [v for v in values if v not in (None, "")]
    return Counter(kept).most_common(1)[0][0] if kept else None


def _merge_labels(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    fields = (*LABEL_FIELDS, "confidence")
    return {name: _majority([r.get("labels", {}).get(name) for r in rows]) for name in fields}


def _group_rows(rows: list[dict[str, Any]], path: Path) -> dict[str, list[dict[str, Any]]]:
    """Gom các dòng cùng (context, meme), giữ thứ tự xuất hiện đầu tiên."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for i, row in enumerate(rows, start=1):
        require_keys(row, ("a_id", "context", "meme"), f"{path}:{i}")
        require_keys(row["context"], CONTEXT_KEYS, f"{path}:{i} (context)")
        key = json.dumps([row["context"], row["meme"]], sort_keys=True, ensure_ascii=False)
        groups.setdefault(key, []).append(row)
    return groups


def _to_occurrence(group: list[dict[str, Any]]) -> Occurrence:
    first = group[0]
    ctx = first["context"]
    occurrence_id = str(first["a_id"])
    context = Context(
        context_id=occurrence_id,
        thread_id=None,
        root_text=ctx["root"] or "",
        root_images=tuple(ctx["root_images"]),
        parent_text=ctx["parent"] or "",
        parent_images=tuple(ctx["parent_images"]),
    )
    return Occurrence(
        occurrence_id=occurrence_id,
        context=context,
        meme_image=first["meme"],
        reply_text=ctx["reply"] or "",
        labels=to_labels(_merge_labels(group)),
    )


def load(root: Path) -> Dataset:
    path = root / "contexts.jsonl"
    groups = _group_rows(read_jsonl(path), path)
    occurrences = tuple(_to_occurrence(g) for g in groups.values())
    library = library_from_occurrences(occurrences)
    context_images = [p for o in occurrences for p in (*o.context.root_images, *o.context.parent_images)]
    check_images_exist(root, [*library, *context_images])
    return Dataset("context_a", root, occurrences, library)
