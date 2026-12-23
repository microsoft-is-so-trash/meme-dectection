"""Chấm Cổng 3: điểm LoRA train trên RTX 4090 so với dual-encoder 3 seed, trên đúng các fold đã chạy.

Input: <out_dir>/exp_lora/lora_f<fold>_e<epoch>.npz. Output: bảng markdown + results.md cùng thư mục.
Chốt trước khi chạy: so sánh chính là thay dual-encoder bằng LoRA ở epoch cuối, giữ trọng số gộp (1, 2, 2).
Chỉ chạy tiếp đủ 5 fold nếu LoRA dùng riêng hơn adapter 3 seed dùng riêng và bản gộp không thấp hơn.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_cluster_loss import FROZEN, hit_rows  # noqa: E402
from scripts.exp_dual_tuning import BASE, SEEDS, read_job  # noqa: E402
from src.ab_experiment import load_ab  # noqa: E402
from src.baselines import centroid_scores, popularity_scores  # noqa: E402
from src.metrics import paired_bootstrap  # noqa: E402
from src.rank import zscore_rows  # noqa: E402


def last_epochs(folder: Path) -> dict[int, Path]:
    found: dict[int, tuple[int, Path]] = {}
    for path in folder.glob("lora_f*_e*.npz"):
        fold, epoch = map(int, re.fullmatch(r"lora_f(\d+)_e(\d+)", path.stem).groups())
        if fold not in found or epoch > found[fold][0]:
            found[fold] = (epoch, path)
    return {fold: path for fold, (_, path) in sorted(found.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description="Chấm LoRA (Cổng 3)")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    args = parser.parse_args()
    data = load_ab(args.config)
    out = Path(data.cfg["data"]["out_dir"])
    files, hits, groups, notes = last_epochs(out / "exp_lora"), {}, [], []
    if not files:
        raise SystemExit(f"chưa có file lora_f*_e*.npz trong {out / 'exp_lora'}")
    for i, path in files.items():
        saved, fold = np.load(path), data.folds[i]
        if not np.array_equal(np.sort(fold.val_idx), saved["val"]):
            raise ValueError(f"{path}: context val không khớp fold {i}")
        order = np.argsort(fold.val_idx)
        split, truth = data.fold_data(fold), data.meme_idx[saved["val"]]
        dual = np.mean([read_job(out / "exp_dual", BASE, s, i)[0] for s in SEEDS], axis=0)[order]
        extra = (FROZEN[0] * zscore_rows(popularity_scores(split)) + FROZEN[1] * zscore_rows(centroid_scores(split)))[order]
        zd, zl = zscore_rows(dual), zscore_rows(saved["scores"])
        for name, x in {"3 seed, dùng riêng": zd, "LoRA, dùng riêng": zl, "3 seed, gộp": zd + extra, "LoRA thay 3 seed, gộp": zl + extra,
                        "trung bình 3 seed và LoRA, gộp": (zd + zl) / 2 + extra}.items():
            hits.setdefault(name, []).append(hit_rows(x, truth, data.k).astype(np.int8))
        groups.append(data.groups[saved["val"]])
        notes.append(f"- fold {i}: {json.loads(str(saved['info']))}")
    h, g = {n: np.concatenate(v) for n, v in hits.items()}, np.concatenate(groups)
    lines = [*notes, "", "| Cách làm | Recall@20 | Chênh với 3 seed cùng cách dùng [CI 95%] |", "|---|---|---|"]
    for name, v in h.items():
        r = paired_bootstrap(v, h["3 seed, dùng riêng" if "riêng" in name else "3 seed, gộp"], groups=g)
        lines.append(f"| {name} | {v.mean():.4f} | {r.diff:+.4f} [{r.ci_low:+.4f}; {r.ci_high:+.4f}] |")
    (out / "exp_lora" / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
