"""Hạn chế học vẹt cho dual-encoder: trung bình trọng số epoch 3-6, weight decay, dropout, learning rate giảm dần.

Input: config context_ab, embedding đã cache. Output: <out_dir>/exp_regularize/{fold_*.npz, results.md}.
Mỗi cấu hình đổi đúng một thứ so với bản gốc, train trên toàn bộ phần train của fold như bản đi thi, 3 seed.
Mốc so sánh là bản đi thi (gốc, 5 epoch). Cấu hình và số epoch chọn lồng nhau trên A; không dùng B.
Chạy trên GPU nếu có: python scripts/exp_regularize.py [--folds 0,1] rồi --report.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ab_experiment import FROZEN_EPOCHS, FROZEN_WEIGHTS, load_ab  # noqa: E402
from src.baselines import centroid_scores, popularity_scores  # noqa: E402
from src.metrics import paired_bootstrap  # noqa: E402
from src.rank import nested_select, zscore_rows  # noqa: E402
from src.regularized_dual import RegOptions, average_states, load_state, train_snapshots  # noqa: E402

SEEDS = (0, 1, 2)
MAX_EPOCHS = 10
AVERAGED = (3, 4, 5, 6)
EVAL_EPOCHS = (4, 5, 6, 8, 10)
TRAIN_SAMPLE = 1500  # số lượt train dùng để đo học vẹt
CONFIGS = {"gốc": RegOptions(), "weight decay 0,01": RegOptions(weight_decay=1e-2), "weight decay 0,1": RegOptions(weight_decay=1e-1),
           "weight decay 1": RegOptions(weight_decay=1.0), "dropout 0,1": RegOptions(dropout=0.1), "dropout 0,3": RegOptions(dropout=0.3),
           "lr giảm dần, 6 epoch": RegOptions(cosine_epochs=6), "lr giảm dần, 8 epoch": RegOptions(cosine_epochs=8),
           "lr giảm dần, 10 epoch": RegOptions(cosine_epochs=10)}


def variants(name: str) -> tuple[str, ...]:
    """Các mức được chấm của một cấu hình. Lịch giảm lr chỉ có nghĩa ở epoch cuối của lịch."""
    options = CONFIGS[name]
    if options.cosine_epochs:
        return (f"{options.cosine_epochs}",)
    return (*map(str, EVAL_EPOCHS), "tb 3–6")


ROWS = [(name, v) for name in CONFIGS for v in variants(name)]


def pick(states: list, variant: str) -> dict:
    return average_states([states[e - 1] for e in AVERAGED]) if variant.startswith("tb") else states[int(variant) - 1]


def hits(scores: torch.Tensor, truth: torch.Tensor, k: int) -> np.ndarray:
    """Hoà điểm thì chỉ số nhỏ đứng trước, đúng như top_k_indices."""
    own = scores.gather(1, truth[:, None])
    before = torch.arange(scores.shape[1], device=scores.device)[None, :] < truth[:, None]
    return (((scores > own) | ((scores == own) & before)).sum(dim=1) < k).cpu().numpy()


def zscore(scores: torch.Tensor) -> torch.Tensor:
    return (scores - scores.mean(dim=1, keepdim=True)) / scores.std(dim=1, keepdim=True, correction=0)


def run_fold(data, i: int, device: str, path: Path) -> None:
    split, truth = data.fold_data(data.folds[i]), torch.as_tensor(data.meme_idx[data.folds[i].val_idx], device=device)
    w = FROZEN_WEIGHTS.extras
    extra = torch.as_tensor(w["popularity"] * zscore_rows(popularity_scores(split)) + w["centroid"] * zscore_rows(centroid_scores(split)),
                            device=device)
    val, memes = torch.as_tensor(split.val_contexts, device=device), torch.as_tensor(split.memes, device=device)
    sample = np.random.default_rng(0).choice(len(split.train_meme_idx), TRAIN_SAMPLE, replace=False)
    seen_x = torch.as_tensor(split.train_contexts[sample], device=device)
    seen_y = torch.as_tensor(split.train_meme_idx[sample], device=device)
    alone, fused, train = (np.zeros((len(ROWS), n), np.int8) for n in (len(truth), len(truth), TRAIN_SAMPLE))
    for name, options in CONFIGS.items():
        rows = {v: ROWS.index((name, v)) for v in variants(name)}
        total = {v: torch.zeros(len(truth), split.n_memes, device=device) for v in rows}
        total_seen = {v: torch.zeros(TRAIN_SAMPLE, split.n_memes, device=device) for v in rows}
        for seed in SEEDS:
            cfg = data.dual_config(seed)
            states = train_snapshots(split, cfg, options, MAX_EPOCHS, device)
            for v in rows:
                model = load_state(pick(states, v), split.memes.shape[1], cfg, device)
                with torch.no_grad():
                    total[v] += model.score(val, memes)
                    total_seen[v] += model.score(seen_x, memes)
        for v, r in rows.items():
            alone[r], fused[r] = hits(total[v], truth, data.k), hits(zscore(total[v] / len(SEEDS)) + extra, truth, data.k)
            train[r] = hits(total_seen[v], seen_y, data.k)
    np.savez(path, alone=alone, fused=fused, train=train)


def report(data, out: Path) -> str:
    n = len(data.meme_idx)
    alone, fused, train = np.zeros((len(ROWS), n), np.int8), np.zeros((len(ROWS), n), np.int8), []
    for i, fold in enumerate(data.folds):
        with np.load(out / f"fold_{i}.npz") as saved:
            alone[:, fold.val_idx], fused[:, fold.val_idx] = saved["alone"], saved["fused"]
            train.append(saved["train"].mean(axis=1))
    seen, ref = np.mean(train, axis=0), fused[ROWS.index(("gốc", str(FROZEN_EPOCHS)))]

    def line(label: str, f: np.ndarray, a: str = "–", s: str = "–") -> str:
        r = paired_bootstrap(f, ref, groups=data.groups)
        return (f"| {label} | {s} | {a} | {f.mean():.4f} | {r.diff:+.4f} [{r.ci_low:+.4f}; {r.ci_high:+.4f}] | "
                f"{np.average(f, weights=data.weight):.4f} |")

    lines = ["| Cấu hình | Epoch | Trên dữ liệu đã train | Dùng riêng | Gộp | Chênh của bản gộp với bản đi thi [CI 95%] | Gộp, theo lượt gán |",
             "|---|---|---|---|---|---|---|"]
    lines += [line(f"{name} | {v}", fused[r], f"{alone[r].mean():.4f}", f"{seen[r]:.3f}") for r, (name, v) in enumerate(ROWS)]
    folds = [f.val_idx for f in data.folds]
    families = {"mọi cấu hình": range(len(ROWS)), "chỉ bản gốc": [r for r, (n_, v) in enumerate(ROWS) if n_ == "gốc" and v[0] != "t"]}
    picked = {}
    for title, rows in families.items():
        rows = list(rows)
        picked[title], chosen = nested_select(fused[rows], folds)
        lines.append(line(f"**chọn lồng nhau, {title}** | " + "; ".join(" ".join(ROWS[rows[c]]) for c in chosen), picked[title]))
    r = paired_bootstrap(*picked.values(), groups=data.groups)
    lines.append(f"\nChọn trong mọi cấu hình so với chỉ chọn số epoch: {r.diff:+.4f} [{r.ci_low:+.4f}; {r.ci_high:+.4f}]")
    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Hạn chế học vẹt cho dual-encoder")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--folds", default="0,1,2,3,4")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    data = load_ab(args.config)
    out = Path(data.cfg["data"]["out_dir"]) / "exp_regularize"
    out.mkdir(parents=True, exist_ok=True)
    if args.report:
        print(report(data, out))
        return
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("thiết bị:", torch.cuda.get_device_name(0) if device == "cuda" else "CPU", flush=True)
    for i in map(int, args.folds.split(",")):
        start = time.perf_counter()
        run_fold(data, i, device, out / f"fold_{i}.npz")
        peak = torch.cuda.max_memory_allocated() / 2**30 if device == "cuda" else 0.0
        print(f"fold {i}: {time.perf_counter() - start:.0f} giây, đỉnh bộ nhớ GPU {peak:.1f} GB", flush=True)


if __name__ == "__main__":
    main()
