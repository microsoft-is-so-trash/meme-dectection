"""Số liệu phụ cho báo cáo: CI của dual-encoder so với zero-shot, kết quả trên B theo nhóm nhãn và nhóm thiếu chữ.

Input: config context_ab, điểm 3 seed trong <out_dir>/exp_dual. Output: <out_dir>/report/analysis.md và cases.npz
(hạng của đáp án trên B theo từng nguồn điểm, dùng để chọn ca phân tích lỗi). Không train, không chọn cấu hình.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_dual_tuning import BASE, SEEDS, read_job  # noqa: E402
from src.ab_experiment import FROZEN_WEIGHTS, load_ab  # noqa: E402
from src.adapters._common import read_jsonl  # noqa: E402
from src.baselines import centroid_scores, popularity_scores, top_k_indices, zero_shot_scores  # noqa: E402
from src.metrics import bootstrap_ci, paired_bootstrap  # noqa: E402
from src.rank import fuse  # noqa: E402


def ranks(scores: np.ndarray, truth: np.ndarray) -> np.ndarray:
    own = scores[np.arange(len(truth)), truth][:, None]
    before = np.arange(scores.shape[1])[None, :] < truth[:, None]
    return ((scores > own) | ((scores == own) & before)).sum(axis=1) + 1


def sources(data, split, exp: Path, fold: int | str) -> dict[str, np.ndarray]:
    duals = [read_job(exp, BASE, s, fold)[0] for s in SEEDS]
    dual, pop, cen = np.mean(duals, axis=0), popularity_scores(split), centroid_scores(split)
    return {"zero-shot": zero_shot_scores(split), "dual 1 seed": duals[0], "dual 3 seed": dual, "popularity": pop, "centroid": cen,
            "mô hình cuối": fuse({"dual_encoder": dual, "popularity": pop, "centroid": cen}, FROZEN_WEIGHTS)}


def group_rows(rows: list[dict], seen: np.ndarray) -> dict[str, np.ndarray]:
    text = {part: np.array([bool((r["context"][part] or "").strip()) for r in rows]) for part in ("root", "parent")}
    label = np.array([r["labels"]["function"] for r in rows])
    images = np.array([bool(r["context"]["root_images"] or r["context"]["parent_images"]) for r in rows])
    main = ("humor", "reaction", "mockery")
    return {**{f"function = {f}": label == f for f in main}, "function khác": ~np.isin(label, main),
            "root có chữ": text["root"], "root không chữ": ~text["root"], "parent có chữ": text["parent"], "parent không chữ": ~text["parent"],
            "không có chữ ở cả hai": ~text["root"] & ~text["parent"], "có ảnh": images, "không có ảnh": ~images}


def main() -> None:
    data = load_ab("configs/context_ab.yaml")
    out = Path(data.cfg["data"]["out_dir"])
    a = {}
    for i, fold in enumerate(data.folds):
        for name, s in sources(data, data.fold_data(fold), out / "exp_dual", i).items():
            a.setdefault(name, np.zeros(len(data.meme_idx), int))[fold.val_idx] = ranks(s, data.meme_idx[fold.val_idx])
    split = data.final_data()
    b_scores = sources(data, split, out / "exp_dual", "B")
    b = {name: ranks(s, data.query_truth) for name, s in b_scores.items()}
    lines = ["| So sánh | A [CI 95%] | B [CI 95%] |", "|---|---|---|"]
    for x, y in (("dual 1 seed", "zero-shot"), ("dual 3 seed", "zero-shot"), ("mô hình cuối", "popularity")):
        ra = paired_bootstrap((a[x] <= 20).astype(int), (a[y] <= 20).astype(int), groups=data.groups)
        rb = paired_bootstrap((b[x] <= 20).astype(int), (b[y] <= 20).astype(int))
        lines.append(f"| {x} − {y} | {ra.diff:+.4f} [{ra.ci_low:+.4f}; {ra.ci_high:+.4f}] | {rb.diff:+.3f} [{rb.ci_low:+.3f}; {rb.ci_high:+.3f}] |")
    rows = list(read_jsonl(Path(data.cfg["data"]["root"]) / "context_B" / "contexts.jsonl"))
    seen = np.bincount(split.train_meme_idx, minlength=split.n_memes)[data.query_truth]
    hit, pop = b["mô hình cuối"] <= 20, b["popularity"] <= 20
    lines += ["", "| Nhóm query B | Số query | Đáp án dùng từ 12 lần | Popularity | Mô hình cuối [CI 95%] |", "|---|---|---|---|---|"]
    for name, m in group_rows(rows, seen).items():
        low, high = bootstrap_ci(hit[m].astype(int))
        lines.append(f"| {name} | {m.sum()} | {(seen[m] >= 12).mean():.0%} | {pop[m].sum()} ({pop[m].mean():.3f}) | {hit[m].sum()} ({hit[m].mean():.3f}) [{low:.3f}; {high:.3f}] |")
    folder = out / "report"
    folder.mkdir(exist_ok=True)
    (folder / "analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    np.savez(folder / "cases.npz", seen=seen, top=top_k_indices(b_scores["mô hình cuối"], 20), truth=data.query_truth,
             **{f"r_{k}": v for k, v in b.items()})
    print("\n".join(lines))


if __name__ == "__main__":
    main()
