"""Cổng 2 của hướng 4: train adapter với loss theo cụm ảnh (a), hiệu chỉnh logQ (b), và cả hai, so với bản 3 seed.

Input: config context_ab, embedding đã cache, điểm 3 seed gốc trong <out_dir>/exp_dual.
Output: <out_dir>/exp_cluster_loss/{<cấu hình>_s<seed>_f<fold>.npz, results.md, results.json}.
Chạy song song `--shard 0/2`, `--shard 1/2`, rồi `--report`. Chỉ dùng A; B để dành cho cấu hình được chọn, nếu có.
Báo cáo hai cách: giữ trọng số gộp (1, 2, 2), và chọn lồng nhau cả loss lẫn trọng số, vì (b) tự học độ phổ biến.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_dual_tuning import BASE, SEEDS, read_job  # noqa: E402
from src.ab_experiment import load_ab  # noqa: E402
from src.baselines import centroid_scores, popularity_scores  # noqa: E402
from src.cluster_dual import train_cluster_dual  # noqa: E402
from src.cluster_loss import LossOptions  # noqa: E402
from src.data_io import sha256_file  # noqa: E402
from src.gpu import require_gpu  # noqa: E402
from src.meme_clusters import cluster_images  # noqa: E402
from src.metrics import paired_bootstrap  # noqa: E402
from src.rank import nested_select, zscore_rows  # noqa: E402

OPTIONS = {"a": LossOptions(use_clusters=True), "b": LossOptions(use_logq=True), "ab": LossOptions(True, True)}
LABELS = {"goc": "loss gốc", "a": "(a) positive theo cụm", "b": "(b) logQ", "ab": "(a) + (b)"}
FROZEN = (2.0, 2.0)  # trọng số popularity, centroid của mô hình đi thi
GRID = [(p, c) for p in (0.0, 1.0, 2.0, 4.0) for c in (0.0, 1.0, 2.0)]
BINS = {"0": (0, 0), "1–2": (1, 2), "3–11": (3, 11), "từ 12": (12, 10**9)}


def job_path(out: Path, name: str, seed: int, fold: int) -> Path:
    return out / f"{name}_s{seed}_f{fold}.npz"


def load_clusters(data, out: Path) -> np.ndarray:
    path = out / "clusters.npy"
    if not path.is_file():
        media = Path(data.cfg["data"]["root"]) / "context_A" / "media"
        by_sha = {sha256_file(p): p for p in media.iterdir()}
        np.save(path, cluster_images([by_sha[s] for s in data.meme_shas]))
    return np.load(path)


def train(data, out: Path, shard: int, total: int) -> None:
    clusters = load_clusters(data, out)
    jobs = [(n, s, f) for n in OPTIONS for s in SEEDS for f in range(len(data.folds))]
    for name, seed, i in jobs[shard::total]:
        path = job_path(out, name, seed, i)
        if path.is_file():
            continue
        split = data.fold_data(data.folds[i])
        model, epoch = train_cluster_dual(split, clusters, data.dual_config(seed), OPTIONS[name])
        with torch.no_grad():
            scores = model.score(torch.as_tensor(split.val_contexts), torch.as_tensor(split.memes)).numpy()
        np.savez(path, scores=scores.astype(np.float32), epoch=epoch)
        print(f"{path.name}: epoch {epoch}", flush=True)


def hit_rows(scores: np.ndarray, truth: np.ndarray, k: int) -> np.ndarray:
    """Đáp án có trong top-k không; hoà điểm thì chỉ số nhỏ đứng trước, đúng như top_k_indices."""
    own = scores[np.arange(len(truth)), truth][:, None]
    before = np.arange(scores.shape[1])[None, :] < truth[:, None]
    return ((scores > own) | ((scores == own) & before)).sum(axis=1) < k


def read_scores(out: Path, name: str, seed: int, fold: int) -> tuple[np.ndarray, int]:
    if name == "goc":
        return read_job(out.parent / "exp_dual", BASE, seed, fold)
    with np.load(job_path(out, name, seed, fold)) as saved:
        return saved["scores"], int(saved["epoch"])


def collect(data, out: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """hits [loss, trọng số, lượt], hits khi dùng riêng dual-encoder, số lần đáp án có trong train, epoch."""
    n = len(data.meme_idx)
    hits, alone = np.zeros((len(LABELS), len(GRID), n), np.int8), np.zeros((len(LABELS), n), np.int8)
    seen, epochs = np.zeros(n, int), {name: [] for name in LABELS}
    for i, fold in enumerate(data.folds):
        split, val = data.fold_data(fold), fold.val_idx
        truth = data.meme_idx[val]
        seen[val] = np.bincount(split.train_meme_idx, minlength=split.n_memes)[truth]
        pop, cen = zscore_rows(popularity_scores(split)), zscore_rows(centroid_scores(split))
        for a, name in enumerate(LABELS):
            runs = [read_scores(out, name, s, i) for s in SEEDS]
            epochs[name] += [e for _, e in runs]
            dual = np.mean([r[0] for r in runs], axis=0)
            alone[a, val] = hit_rows(dual, truth, data.k)
            z = zscore_rows(dual)
            for g, (wp, wc) in enumerate(GRID):
                hits[a, g, val] = hit_rows(z + wp * pop + wc * cen, truth, data.k)
    return hits, alone, seen, epochs


def report(data, out: Path) -> str:
    hits, alone, seen, epochs = collect(data, out)
    base = hits[0, GRID.index(FROZEN)]

    def line(name: str, h: np.ndarray, extra: str) -> str:
        r = paired_bootstrap(h, base, groups=data.groups)
        bins = " | ".join(f"{h[(seen >= lo) & (seen <= hi)].mean():.4f}" for lo, hi in BINS.values())
        return (f"| {name} | {h.mean():.4f} | {r.diff:+.4f} [{r.ci_low:+.4f}; {r.ci_high:+.4f}] | "
                f"{np.average(h, weights=data.weight):.4f} | {bins} | {extra} |")

    lines = ["| Loss | A | Chênh với 3 seed gốc [CI 95%] | Theo lượt gán | " + " | ".join(f"Gặp {b} lần" for b in BINS)
             + " | Dual-encoder dùng riêng; epoch tốt nhất |", "|" + "---|" * (len(BINS) + 5)]
    for a, name in enumerate(LABELS):
        lines.append(line(LABELS[name], hits[a, GRID.index(FROZEN)],
                          f"{alone[a].mean():.4f}; {min(epochs[name])}–{max(epochs[name])}"))
    flat, names = hits.reshape(-1, hits.shape[-1]), [(n, g) for n in LABELS for g in GRID]
    val = [f.val_idx for f in data.folds]
    payload = {"frozen": {n: float(hits[a, GRID.index(FROZEN)].mean()) for a, n in enumerate(LABELS)}}
    only_base = [i for i, (n, _) in enumerate(names) if n == "goc"]
    for title, rows in (("chọn lồng nhau trọng số, chỉ loss gốc", only_base), ("chọn lồng nhau loss và trọng số", range(len(names)))):
        rows = list(rows)
        nested, chosen = nested_select(flat[rows], val)
        lines.append(line(f"**{title}**", nested, "; ".join(f"{names[rows[c]][0]} {names[rows[c]][1]}" for c in chosen)))
        r = paired_bootstrap(nested, base, groups=data.groups)
        payload[title] = {"a": float(nested.mean()), "ci": [r.ci_low, r.ci_high]}
    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Cổng 2: loss theo cụm và logQ")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    require_gpu()
    torch.set_num_threads(args.threads)
    data = load_ab(args.config)
    out = Path(data.cfg["data"]["out_dir"]) / "exp_cluster_loss"
    out.mkdir(parents=True, exist_ok=True)
    if args.report:
        print(report(data, out))
        return
    shard, total = map(int, args.shard.split("/"))
    train(data, out, shard, total)


if __name__ == "__main__":
    main()
