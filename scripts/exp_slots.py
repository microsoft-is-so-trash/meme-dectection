"""Thí nghiệm 1.2: dành chỗ trong top-20 cho meme do dual-encoder chọn, so với mô hình đã chốt.

Input: config context_ab. Output: bảng markdown + <out_dir>/exp_slots/results.{md,json}.
Vì sao chọn lồng nhau: số chỗ và loại meme được phép chọn trên 4 fold rồi chấm fold còn lại;
query B chỉ được chấm với cấu hình chọn trên toàn bộ A.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ab_experiment import FROZEN_WEIGHTS, TABLE_HEAD, cached_scores, compare_line, load_ab  # noqa: E402
from src.rank import fuse, nested_select  # noqa: E402
from src.slots import top_k_with_slots  # noqa: E402

SLOTS = (1, 2, 3, 4, 6, 8, 10)
POOLS = {"mọi meme": None, "meme gặp tối đa 2 lần": 2}
CONFIGS = [(0, "mọi meme"), *((s, p) for p in POOLS for s in SLOTS)]
BINS = ((0, 0), (1, 2), (3, 5), (6, 11), (12, 10**9))


def _hits(scores, split, truth, k) -> np.ndarray:
    counts = np.bincount(split.train_meme_idx, minlength=split.n_memes)
    fused = fuse(scores, FROZEN_WEIGHTS)
    rows = []
    for slots, pool in CONFIGS:
        limit = POOLS[pool]
        top = top_k_with_slots(fused, scores["dual_encoder"], k, slots, None if limit is None else counts <= limit)
        rows.append((top == truth[:, None]).any(axis=1))
    return np.array(rows, dtype=np.int8)


def run(config_path: str) -> str:
    data = load_ab(config_path)
    out = Path(data.cfg["data"]["out_dir"]) / "exp_slots"
    hits = np.zeros((len(CONFIGS), len(data.meme_idx)), dtype=np.int8)
    seen = np.zeros(len(data.meme_idx), dtype=int)
    b_hits = None
    for fold, split, scores in cached_scores(data, Path(data.cfg["data"]["out_dir"]) / "fold_scores"):
        if fold is None:
            b_hits = _hits(scores, split, data.query_truth, data.k)
            continue
        truth = data.meme_idx[fold.val_idx]
        hits[:, fold.val_idx] = _hits(scores, split, truth, data.k)
        seen[fold.val_idx] = np.bincount(split.train_meme_idx, minlength=split.n_memes)[truth]

    base, b_base, val = hits[0], b_hits[0], [f.val_idx for f in data.folds]
    lines, payload = [TABLE_HEAD], {"configs": CONFIGS, "a": hits.mean(axis=1).tolist(), "b": b_hits.mean(axis=1).tolist(),
                                    "a_by_annotation": np.average(hits, axis=1, weights=data.weight).tolist()}
    for i, (slots, pool) in enumerate(CONFIGS):
        name = "mô hình chốt" if slots == 0 else f"{slots} chỗ, {pool}"
        lines.append(compare_line(name, hits[i], base, data, b_hits[i], b_base))
    for scheme, w in (("trung bình đều", np.ones(len(base))), ("theo lượt gán", data.weight)):
        nested, _ = nested_select(hits, val, w)
        best = int(np.argmax(hits @ w))
        lines.append(compare_line(f"**chọn lồng nhau, {scheme}** (toàn A chọn {CONFIGS[best]})", nested, base, data,
                                  b_hits[best], b_base))
    payload["bins"] = {f"{lo}-{hi}": hits[:, (seen >= lo) & (seen <= hi)].mean(axis=1).tolist() for lo, hi in BINS}
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dành chỗ cho meme hiếm")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    print(run(parser.parse_args().config))
