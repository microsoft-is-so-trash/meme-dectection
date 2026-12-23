"""Chọn số epoch cho dual-encoder: số epoch cố định (như bản cuối) so với dừng sớm cũ và dừng sớm có mức tối thiểu.

Input: config context_ab, điểm 3 seed dừng sớm trong <out_dir>/exp_dual. Output: <out_dir>/exp_epochs/{fold_*.npz, results.md}.
Số epoch cố định train trên TOÀN BỘ phần train của fold; dừng sớm phải để riêng 15% bài gốc nên train trên ít dữ liệu hơn.
Số epoch chọn lồng nhau trên A; không dùng B. Chạy `--folds 0,1`, `--folds 2,3`, `--folds 4` song song rồi `--report`.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_cluster_loss import FROZEN, hit_rows  # noqa: E402
from scripts.exp_dual_tuning import BASE, SEEDS, read_job  # noqa: E402
from src.ab_experiment import FROZEN_EPOCHS, load_ab  # noqa: E402
from src.baselines import centroid_scores, popularity_scores  # noqa: E402
from src.cluster_dual import train_cluster_dual  # noqa: E402
from src.cluster_loss import LossOptions  # noqa: E402
from src.dual_encoder import DualEncoder, _run_epoch  # noqa: E402
from src.metrics import paired_bootstrap  # noqa: E402
from src.rank import nested_select, zscore_rows  # noqa: E402

EPOCHS = (3, 4, 5, 6, 7)
MIN_EPOCHS = 3
NAMES = ("dừng sớm cũ", f"dừng sớm, tối thiểu {MIN_EPOCHS} epoch", *(f"cố định {e} epoch" for e in EPOCHS))


def fixed_scores(split, cfg) -> np.ndarray:
    """Điểm val sau từng mức trong EPOCHS của một lượt train, cùng thứ tự ngẫu nhiên với train_dual_encoder."""
    torch.manual_seed(cfg.seed)
    gen = torch.Generator().manual_seed(cfg.seed)
    x, y, memes = map(torch.as_tensor, (split.train_contexts, split.train_meme_idx, split.memes))
    model = DualEncoder(x.shape[1], cfg)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    out = []
    for epoch in range(1, max(EPOCHS) + 1):
        _run_epoch(model, optimizer, x, y, memes, cfg, gen)
        if epoch in EPOCHS:
            with torch.no_grad():
                out.append(model.eval().score(torch.as_tensor(split.val_contexts), memes).numpy())
    return np.array(out)


def stopped_scores(split, cfg, saved: tuple[np.ndarray, int]) -> tuple[np.ndarray, int]:
    """Dừng sớm có mức tối thiểu. Lượt cũ đã dừng từ MIN_EPOCHS trở lên thì mức tối thiểu không làm nó đổi."""
    if saved[1] >= MIN_EPOCHS:
        return saved
    model, epoch = train_cluster_dual(split, np.arange(split.n_memes), cfg, LossOptions(), MIN_EPOCHS)
    with torch.no_grad():
        return model.score(torch.as_tensor(split.val_contexts), torch.as_tensor(split.memes)).numpy(), epoch


def run_fold(data, out: Path, i: int) -> None:
    split, truth = data.fold_data(data.folds[i]), data.meme_idx[data.folds[i].val_idx]
    total, epochs = np.zeros((len(NAMES), len(truth), split.n_memes), np.float32), []
    for seed in SEEDS:
        cfg, saved = data.dual_config(seed), read_job(out.parent / "exp_dual", BASE, seed, i)
        fixed_min = stopped_scores(split, cfg, saved)
        total[0] += saved[0]
        total[1] += fixed_min[0]
        total[2:] += fixed_scores(split, cfg)
        epochs.append((saved[1], fixed_min[1]))
    extra = FROZEN[0] * zscore_rows(popularity_scores(split)) + FROZEN[1] * zscore_rows(centroid_scores(split))
    alone = np.array([hit_rows(t, truth, data.k) for t in total])
    fused = np.array([hit_rows(zscore_rows(t / len(SEEDS)) + extra, truth, data.k) for t in total])
    np.savez(out / f"fold_{i}.npz", alone=alone, fused=fused, epochs=np.array(epochs))
    print(f"fold {i}: epoch dừng sớm (cũ, có mức tối thiểu) {epochs}", flush=True)


def report(data, out: Path) -> str:
    n = len(data.meme_idx)
    alone, fused, changed = np.zeros((len(NAMES), n), np.int8), np.zeros((len(NAMES), n), np.int8), 0
    for i, fold in enumerate(data.folds):
        with np.load(out / f"fold_{i}.npz") as saved:
            alone[:, fold.val_idx], fused[:, fold.val_idx] = saved["alone"], saved["fused"]
            changed += int((saved["epochs"][:, 0] != saved["epochs"][:, 1]).sum())
    nested, chosen = nested_select(fused[2:], [f.val_idx for f in data.folds])
    ref = NAMES.index(f"cố định {FROZEN_EPOCHS} epoch")
    lines = [f"Mốc so sánh: cố định {FROZEN_EPOCHS} epoch. Mức tối thiểu làm đổi {changed}/{len(SEEDS) * len(data.folds)} lượt dừng sớm.", "",
             "| Cách chọn epoch | Dùng riêng | Gộp | Chênh của bản gộp [CI 95%] | Gộp, theo lượt gán |", "|---|---|---|---|---|"]
    rows = [*zip(NAMES, alone, fused), (f"**chọn lồng nhau** ({', '.join(str(EPOCHS[c]) for c in chosen)})", None, nested)]
    for name, a, f in rows:
        r = paired_bootstrap(f, fused[ref], groups=data.groups)
        lines.append(f"| {name} | {'–' if a is None else f'{a.mean():.4f}'} | {f.mean():.4f} | {r.diff:+.4f} [{r.ci_low:+.4f}; {r.ci_high:+.4f}] | "
                     f"{np.average(f, weights=data.weight):.4f} |")
    for title, i, j in (("cố định 5 so với dừng sớm cũ, dùng riêng", ref, 0), ("tối thiểu 3 so với dừng sớm cũ, dùng riêng", 1, 0)):
        r = paired_bootstrap(alone[i], alone[j], groups=data.groups)
        lines.append(f"\n{title}: {r.diff:+.4f} [{r.ci_low:+.4f}; {r.ci_high:+.4f}]")
    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Chọn số epoch")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--folds", default="0,1,2,3,4")
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    data = load_ab(args.config)
    out = Path(data.cfg["data"]["out_dir"]) / "exp_epochs"
    out.mkdir(parents=True, exist_ok=True)
    if args.report:
        print(report(data, out))
        return
    for i in map(int, args.folds.split(",")):
        run_fold(data, out, i)


if __name__ == "__main__":
    main()
