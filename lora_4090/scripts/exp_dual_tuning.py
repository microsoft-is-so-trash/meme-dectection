"""Thí nghiệm nhóm 2: trung bình nhiều seed (2.1) và dò tham số dual-encoder (2.2), chạy trên RTX 4090.

Input: config context_ab. Output: mỗi (cấu hình, seed, fold) một file điểm trong <out_dir>/exp_dual/, rồi bảng
results.md. Chạy song song: `--shard 0/2` và `--shard 1/2`; sau đó `--hits` (cũng chia shard được), rồi `--report`.
Vì sao chọn lồng nhau: tham số được chọn trên 4 fold rồi chấm fold còn lại. Query B chỉ chấm cấu hình gốc,
bản 3 seed và cấu hình được chọn trên toàn bộ A, không dùng để chọn.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ab_experiment import FROZEN_EPOCHS, FROZEN_WEIGHTS, TABLE_HEAD, compare_line, load_ab  # noqa: E402
from src.baselines import centroid_scores, popularity_scores, top_k_indices  # noqa: E402
from src.dual_encoder import train_dual_encoder  # noqa: E402
from src.gpu import require_gpu  # noqa: E402
from src.rank import fuse, nested_select  # noqa: E402
from src.slots import top_k_with_slots  # noqa: E402

BASE = "gốc"
CONFIGS: dict[str, dict] = {  # mỗi lần đổi đúng một tham số so với cấu hình gốc
    BASE: {}, "lr 3e-4": {"lr": 3e-4}, "lr 3e-3": {"lr": 3e-3}, "tau 0,02": {"temperature": 0.02},
    "tau 0,10": {"temperature": 0.10}, "hạng 64": {"rank": 64}, "hạng 512": {"rank": 512},
}
SEEDS = (0, 1, 2)
N_SLOTS = 2
JOBS = [(BASE, s) for s in SEEDS] + [(name, 0) for name in CONFIGS if name != BASE]


def job_path(out: Path, name: str, seed: int, fold: int | str) -> Path:
    slug = name.replace(" ", "_").replace(",", "")
    return out / f"{slug}_s{seed}_f{fold}.npz"


def train_job(data, out: Path, name: str, seed: int, fold: int | str, epochs: int | None = None) -> None:
    path = job_path(out, name, seed, fold)
    if path.is_file():
        return
    split = data.final_data() if fold == "B" else data.fold_data(data.folds[fold])
    cfg = replace(data.dual_config(seed), **CONFIGS[name])
    trained = train_dual_encoder(split.train_contexts, split.train_meme_idx, split.train_groups, split.memes, cfg,
                                 fixed_epochs=epochs)
    np.savez(path, scores=trained.score(split.val_contexts, split.memes).astype(np.float32), epoch=trained.best_epoch)
    print(f"{path.name}: epoch {trained.best_epoch}", flush=True)


def read_job(out: Path, name: str, seed: int, fold: int | str) -> tuple[np.ndarray, int]:
    with np.load(job_path(out, name, seed, fold)) as saved:
        return saved["scores"], int(saved["epoch"])


def hits_of(dual: np.ndarray, fixed: dict[str, np.ndarray], truth: np.ndarray, k: int) -> dict[str, np.ndarray]:
    fused = fuse({"dual_encoder": dual, **fixed}, FROZEN_WEIGHTS)
    tops = {"dual": top_k_indices(dual, k), "gộp": top_k_indices(fused, k),
            "gộp + 2 chỗ": top_k_with_slots(fused, dual, k, N_SLOTS)}
    return {m: (top == truth[:, None]).any(axis=1).astype(np.int8) for m, top in tops.items()}


RUNS: dict[str, list] = {f"{BASE}, seed {s}": [(BASE, s)] for s in SEEDS}
RUNS |= {"trung bình 3 seed": [(BASE, s) for s in SEEDS]} | {name: [(name, 0)] for name in CONFIGS if name != BASE}
METHODS = ("dual", "gộp", "gộp + 2 chỗ")


def fold_hits(data, out: Path, i: int) -> np.ndarray:
    """Trúng/trượt [cách làm, phương pháp, query] của fold i, lưu đệm vì xếp hạng lại rất chậm."""
    path = out / f"hits_f{i}.npy"
    if not path.is_file():
        fold = data.folds[i]
        split = data.fold_data(fold)
        fixed = {"popularity": popularity_scores(split), "centroid": centroid_scores(split)}
        rows = []
        for jobs in RUNS.values():
            dual = np.mean([read_job(out, n, s, i)[0] for n, s in jobs], axis=0)
            hits = hits_of(dual, fixed, data.meme_idx[fold.val_idx], data.k)
            rows.append([hits[m] for m in METHODS])
        np.save(path, np.array(rows, dtype=np.int8))
    return np.load(path)


def report(data, out: Path) -> str:
    runs, methods = RUNS, METHODS
    a = {(r, m): np.zeros(len(data.meme_idx), dtype=np.int8) for r in runs for m in methods}
    epochs = {name: [read_job(out, name, 0, i)[1] for i in range(len(data.folds))] for name in CONFIGS}
    for i, fold in enumerate(data.folds):
        cached = fold_hits(data, out, i)
        for r, run in enumerate(runs):
            for j, m in enumerate(methods):
                a[run, m][fold.val_idx] = cached[r, j]
    base_run, names, val = f"{BASE}, seed 0", [f"{BASE}, seed 0", *(n for n in CONFIGS if n != BASE)], [f.val_idx for f in data.folds]
    grid = np.array([a[n, "gộp"] for n in names])
    grid_dual = np.array([a[n, "dual"] for n in names])
    best = {names[int(np.argmax(g @ w))] for g in (grid, grid_dual) for w in (np.ones(len(data.weight)), data.weight)}
    split = data.final_data()
    fixed = {"popularity": popularity_scores(split), "centroid": centroid_scores(split)}
    b = {}
    for run in [r for r in runs if r.startswith(BASE) or r.startswith("trung bình") or r in best]:
        for n, s in runs[run]:
            train_job(data, out, n, s, "B", FROZEN_EPOCHS if n == BASE else int(np.median(epochs[n])))
        dual = np.mean([read_job(out, n, s, "B")[0] for n, s in runs[run]], axis=0)
        for m, hit in hits_of(dual, fixed, data.query_truth, data.k).items():
            b[run, m] = hit
    lines = [f"Epoch dừng từng fold: {epochs}", "", TABLE_HEAD]
    for m in methods:
        ref = "dual" if m == "dual" else "gộp"
        for run in runs:
            line = compare_line(f"{m}, {run}", a[run, m], a[base_run, ref], data, b.get((run, m), b[base_run, ref]),
                                b[base_run, ref])
            if (run, m) not in b:  # không chấm B cho cấu hình không được chọn, để B không thành tập dò tham số
                line = "|".join(line.split("|")[:-3]) + "| – | – |"
            lines.append(line)
    slots = "gộp + 2 chỗ"
    lines.append(compare_line("3 seed + 2 chỗ, so với 1 seed + 2 chỗ", a["trung bình 3 seed", slots], a[base_run, slots], data,
                              b["trung bình 3 seed", slots], b[base_run, slots]))
    for m, g in (("gộp", grid), ("dual", grid_dual)):
        for scheme, w in (("trung bình đều", np.ones(len(data.weight))), ("theo lượt gán", data.weight)):
            nested, _ = nested_select(g, val, w)
            pick = names[int(np.argmax(g @ w))]
            lines.append(compare_line(f"**{m}, chọn lồng nhau, {scheme}** (toàn A chọn: {pick})", nested, g[0], data,
                                      b[pick, m], b[base_run, m]))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Nhiều seed và dò tham số dual-encoder")
    parser.add_argument("--config", default="configs/rtx4090.yaml")
    parser.add_argument("--shard", default="0/1", help="i/n: chỉ train các việc thứ i trong n phần")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--hits", action="store_true", help="chỉ tính trúng/trượt từng fold, chạy sau khi train xong")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--base-only", action="store_true", help="chỉ train cấu hình gốc 3 seed, đủ làm mốc cho exp_lora.py")
    args = parser.parse_args()
    require_gpu()
    torch.set_num_threads(args.threads)
    data = load_ab(args.config)
    out = Path(data.cfg["data"]["out_dir"]) / "exp_dual"
    out.mkdir(parents=True, exist_ok=True)
    if args.report:
        text = report(data, out)
        (out / "results.md").write_text(text + "\n", encoding="utf-8")
        print(text)
        return
    index, total = (int(p) for p in args.shard.split("/"))
    jobs = [job for job in JOBS if job[0] == BASE] if args.base_only else JOBS
    todo = [(name, seed, fold) for name, seed in jobs for fold in range(len(data.folds))]
    if args.hits:
        for i in range(len(data.folds))[index::total]:
            fold_hits(data, out, i)
        return
    for name, seed, fold in todo[index::total]:
        train_job(data, out, name, seed, fold)


if __name__ == "__main__":
    main()
