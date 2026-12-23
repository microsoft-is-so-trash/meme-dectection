"""Thí nghiệm 1.1: meme encode kèm OCR/mô tả có hơn chỉ dùng ảnh không (chạy trên CPU, máy local).

Input: config context_ab + thư mục chứa <biến thể>.npz từ encode_meme_variants.py.
Output: bảng markdown + <out_dir>/exp_meme_text/results.md. Mỗi biến thể train lại dual-encoder trên cùng fold.
Mỗi phương pháp so với CHÍNH NÓ khi chỉ dùng ảnh, riêng bản gộp so với mô hình đã chốt.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ab_experiment import FROZEN_WEIGHTS, TABLE_HEAD, cached_scores, compare_line, load_ab  # noqa: E402
from src.baselines import top_k_indices  # noqa: E402
from src.meme_text import VARIANTS  # noqa: E402
from src.rank import fuse  # noqa: E402
from src.slots import top_k_with_slots  # noqa: E402

N_SLOTS = 2
BINS = {"chưa gặp": (0, 0), "1–2 lần": (1, 2), "3–11 lần": (3, 11), "từ 12 lần": (12, 10**9)}


def _tops(scores, split, k):
    fused = fuse(scores, FROZEN_WEIGHTS)
    return {"zero-shot": top_k_indices(split.val_contexts @ split.memes.T, k),
            "dual-encoder": top_k_indices(scores["dual_encoder"], k), "gộp": top_k_indices(fused, k),
            f"gộp + {N_SLOTS} chỗ": top_k_with_slots(fused, scores["dual_encoder"], k, N_SLOTS)}


def evaluate(data, cache_dir: Path):
    a, b, seen = {}, {}, np.zeros(len(data.meme_idx), dtype=int)
    for fold, split, scores in cached_scores(data, cache_dir):
        truth = data.query_truth if fold is None else data.meme_idx[fold.val_idx]
        for name, top in _tops(scores, split, data.k).items():
            hit = (top == truth[:, None]).any(axis=1).astype(np.int8)
            if fold is None:
                b[name] = hit
            else:
                a.setdefault(name, np.zeros(len(data.meme_idx), dtype=np.int8))[fold.val_idx] = hit
        if fold is not None:
            seen[fold.val_idx] = np.bincount(split.train_meme_idx, minlength=split.n_memes)[truth]
    return a, b, seen


def load_variant(path: Path, shas: tuple[str, ...]) -> np.ndarray:
    with np.load(path) as saved:
        if tuple(saved["shas"].tolist()) != shas:
            raise ValueError(f"{path}: danh sách meme khác thư viện hiện tại")
        return saved["memes"].astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description="So sánh meme có và không có OCR/mô tả")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--variants-dir", type=Path, required=True)
    args = parser.parse_args()
    data = load_ab(args.config)
    out_dir = Path(data.cfg["data"]["out_dir"])
    runs = {"chỉ ảnh": evaluate(data, out_dir / "fold_scores")}
    for variant in VARIANTS:
        path = args.variants_dir / f"{variant}.npz"
        if path.is_file():
            swapped = replace(data, memes=load_variant(path, data.meme_shas))
            runs[variant] = evaluate(swapped, out_dir / f"fold_scores_{variant}")
    base_a, base_b, seen = runs["chỉ ảnh"]
    lines = [TABLE_HEAD]
    for method in base_a:
        ref = "gộp" if method.startswith("gộp") else method
        lines += [compare_line(f"{method}, {run}", a[method], base_a[ref], data, b[method], base_b[ref])
                  for run, (a, b, _) in runs.items()]
    lines += ["", "| Hit@20 trên A theo độ quen của meme | " + " | ".join(BINS) + " |", "|---|" + "---|" * len(BINS)]
    for method in ("dual-encoder", "gộp", f"gộp + {N_SLOTS} chỗ"):
        for run, (a, _, _) in runs.items():
            cells = [f"{a[method][(seen >= lo) & (seen <= hi)].mean():.3f}" for lo, hi in BINS.values()]
            lines.append(f"| {method}, {run} | " + " | ".join(cells) + " |")
    report = "\n".join(lines)
    (out_dir / "exp_meme_text").mkdir(parents=True, exist_ok=True)
    (out_dir / "exp_meme_text" / "results.md").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
