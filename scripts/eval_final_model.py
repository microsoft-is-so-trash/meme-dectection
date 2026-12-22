"""Bảng nghiệm thu của mô hình cuối (gộp điểm, dual-encoder trung bình 3 seed): so với popularity và bỏ từng nguồn.

Input: điểm 3 seed trong <out_dir>/exp_dual. Output: <out_dir>/exp_dual/final_eval.md.
Khi bỏ một nguồn, trọng số các nguồn còn lại giữ nguyên, không chọn lại, để thấy đúng phần đóng góp của nguồn đó.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_dual_tuning import BASE, SEEDS, read_job  # noqa: E402
from src.ab_experiment import load_ab  # noqa: E402
from src.baselines import centroid_scores, popularity_scores, top_k_indices  # noqa: E402
from src.metrics import bootstrap_ci, paired_bootstrap  # noqa: E402
from src.rank import zscore_rows  # noqa: E402

W = {"dual": 1.0, "popularity": 2.0, "centroid": 2.0}
VARIANTS = {"popularity": ("popularity",), "mô hình cuối": tuple(W), "bỏ dual-encoder": ("popularity", "centroid"),
            "bỏ popularity": ("dual", "centroid"), "bỏ centroid": ("dual", "popularity")}
BINS = {"0": (0, 0), "1–2": (1, 2), "3–5": (3, 5), "6–11": (6, 11), "≥12": (12, 10**9)}


def ranks_of(data, exp: Path, fold: int | str) -> tuple[np.ndarray, np.ndarray]:
    """(hạng của đáp án trong top-20 mỗi biến thể, 0 = trượt; số lần meme đúng có trong train)."""
    split = data.final_data() if fold == "B" else data.fold_data(data.folds[fold])
    truth = data.query_truth if fold == "B" else data.meme_idx[data.folds[fold].val_idx]
    dual = np.mean([read_job(exp, BASE, s, fold)[0] for s in SEEDS], axis=0)
    z = {"dual": zscore_rows(dual), "popularity": zscore_rows(popularity_scores(split)), "centroid": zscore_rows(centroid_scores(split))}
    rows = []
    for names in VARIANTS.values():
        found = top_k_indices(sum(W[n] * z[n] for n in names), data.k) == truth[:, None]
        rows.append(np.where(found.any(axis=1), found.argmax(axis=1) + 1, 0))
    return np.array(rows), np.bincount(split.train_meme_idx, minlength=split.n_memes)[truth]


def main() -> None:
    parser = argparse.ArgumentParser(description="Nghiệm thu mô hình cuối")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    args = parser.parse_args()
    data = load_ab(args.config)
    exp = Path(data.cfg["data"]["out_dir"]) / "exp_dual"
    a, seen = np.zeros((len(VARIANTS), len(data.meme_idx)), dtype=int), np.zeros(len(data.meme_idx), dtype=int)
    for i, fold in enumerate(data.folds):
        a[:, fold.val_idx], seen[fold.val_idx] = ranks_of(data, exp, i)
    b, b_seen = ranks_of(data, exp, "B")
    ha, hb = (a > 0).astype(np.int8), (b > 0).astype(np.int8)

    def ci(r) -> str:
        return f"{r.diff:+.4f} [{r.ci_low:+.4f}–{r.ci_high:+.4f}]"

    out = [f"B: {len(hb[0])} query; A: {len(ha[0])} occurrence", ""]
    for i, name in enumerate(VARIANTS):
        mrr = [np.divide(1, r[i], out=np.zeros(r.shape[1]), where=r[i] > 0).mean() for r in (a, b)]
        out.append(f"{name}: A {ha[i].mean():.4f} CI {bootstrap_ci(ha[i], groups=data.groups)} | A lượt gán "
                   f"{np.average(ha[i], weights=data.weight):.4f} | B {hb[i].mean():.3f} ({hb[i].sum()}) CI {bootstrap_ci(hb[i])} | "
                   f"MRR A {mrr[0]:.4f} B {mrr[1]:.4f}")
        for ref in (0, 1):
            out.append(f"   so với {list(VARIANTS)[ref]}: A {ci(paired_bootstrap(ha[i], ha[ref], groups=data.groups))} | "
                       f"B {ci(paired_bootstrap(hb[i], hb[ref]))}")
    for name, (lo, hi) in BINS.items():
        ma, mb = (seen >= lo) & (seen <= hi), (b_seen >= lo) & (b_seen <= hi)
        out.append(f"meme gặp {name} lần: A {ma.mean():.3f} số lượt, trúng {ha[1][ma].mean():.4f} | B {hb[1][mb].sum()}/{mb.sum()}")
    text = "\n".join(out)
    (exp / "final_eval.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
