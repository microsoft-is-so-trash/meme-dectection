"""Vẽ ba hình của báo cáo từ dữ liệu và điểm đã lưu.

Input: gói A, <out_dir>/exp_dual, <out_dir>/report/cases.npz (scripts/report_analysis.py). Output: report/figures/hinh_{1,2,3}.png.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.report_analysis import ranks, sources  # noqa: E402
from src.ab_experiment import load_ab  # noqa: E402
from src.encode import prepare  # noqa: E402

OUT = Path("report/figures")
BLUE, INK, MUTED, GRID, SOFT = "#257de0", "#191919", "#666666", "#e4e4e4", "#eaf2fc"
BINS = {"0": (0, 0), "1–2": (1, 2), "3–5": (3, 5), "6–11": (6, 11), "từ 12": (12, 10**9)}
USE_BINS = {"1": (1, 1), "2": (2, 2), "3–5": (3, 5), "6–11": (6, 11), "từ 12": (12, 10**9)}
for font_file in sorted((Path.home() / ".local/share/fonts/latin-modern-vn").glob("*.ttf")):  # thiếu thì dùng DejaVu Sans
    font_manager.fontManager.addfont(font_file)
plt.rcParams.update({"font.family": ["Latin Modern Roman VN", "DejaVu Sans"], "font.size": 13, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "savefig.dpi": 200})


def bars(ax, names, values, labels, title: str, xlabel: str) -> None:
    ax.bar(range(len(names)), values, width=0.62, color=BLUE, zorder=2)
    for i, (v, text) in enumerate(zip(values, labels)):
        ax.text(i, v + max(values) * 0.02, text, ha="center", va="bottom", fontsize=11.5)
    ax.set_xticks(range(len(names)), names)
    ax.set_title(title, loc="left", fontsize=13.5, color=INK)
    ax.set_xlabel(xlabel)
    ax.set_ylim(0, max(values) * 1.18)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)


def vn(value: float, digits: int = 0) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def thousands(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def long_tail(uses: np.ndarray) -> None:
    masks = [(uses >= lo) & (uses <= hi) for lo, hi in USE_BINS.values()]
    memes, usage = [m.sum() for m in masks], [uses[m].sum() for m in masks]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    for ax, counts, title in zip(axes, (memes, usage), (f"Tỷ lệ meme ({thousands(len(uses))} meme)", f"Tỷ lệ lượt dùng ({thousands(uses.sum())} lượt)")):
        share = np.array(counts) / sum(counts)
        bars(ax, USE_BINS, share, [f"{vn(100 * s, 1)}%\n({thousands(c)})" for s, c in zip(share, counts)],
             title, "Số lượt dùng của meme trong tập A")
        ax.set_ylim(0, share.max() * 1.25)
    fig.savefig(OUT / "hinh_1_duoi_dai.png")
    plt.close(fig)


def by_popularity(data, out: Path) -> None:
    hit, seen = np.zeros(len(data.meme_idx), bool), np.zeros(len(data.meme_idx), int)
    for i, fold in enumerate(data.folds):
        split, truth = data.fold_data(fold), data.meme_idx[fold.val_idx]
        hit[fold.val_idx] = ranks(sources(data, split, out / "exp_dual", i)["mô hình cuối"], truth) <= 20
        seen[fold.val_idx] = np.bincount(split.train_meme_idx, minlength=split.n_memes)[truth]
    cases = np.load(out / "report" / "cases.npz")
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    for ax, h, s, name in ((axes[0], hit, seen, f"Tập A ({thousands(len(hit))} lượt)"), (axes[1], cases["r_mô hình cuối"] <= 20, cases["seen"], "Tập B (200 query)")):
        masks = [(s >= lo) & (s <= hi) for lo, hi in BINS.values()]
        values = [h[m].mean() for m in masks]
        ticks = [f"{b}\nn={thousands(m.sum())}" for b, m in zip(BINS, masks)]
        bars(ax, ticks, values, [f"{vn(100 * v, 1)}%" for v in values], f"Hit@20, {name}", "Số lần meme đúng có trong phần train")
        ax.set_ylim(0, 1.12)
        ax.tick_params(axis="x", labelsize=11)
        ax.set_yticks(np.arange(0, 1.01, 0.25))
    fig.savefig(OUT / "hinh_3_do_pho_bien.png")
    plt.close(fig)


def box(ax, x: float, y: float, w: float, h: float, title: str, detail: str, fill: str = "white") -> None:
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08", facecolor=fill, edgecolor=BLUE, linewidth=1.2))
    ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center", fontsize=14, fontweight="bold")
    ax.text(x + w / 2, y + h * 0.31, detail, ha="center", va="center", fontsize=12.5, color=MUTED)


def pipeline() -> None:
    fig, ax = plt.subplots(figsize=(11, 4.6), layout="constrained")
    ax.set(xlim=(0, 14.2), ylim=(0, 6))
    ax.axis("off")
    arrow = lambda a, b: ax.annotate("", b, a, arrowprops={"arrowstyle": "-|>", "color": MUTED, "linewidth": 1.2, "shrinkA": 0, "shrinkB": 0})  # noqa: E731
    box(ax, 0.1, 4.2, 2.6, 1.3, "Context", "chữ root + parent,\ntối đa 2 ảnh")
    box(ax, 0.1, 2.3, 2.6, 1.3, "Thư viện meme", "7.034 ảnh")
    box(ax, 0.1, 0.4, 2.6, 1.3, "Lịch sử tập A", "10.078 lượt\ncontext → meme")
    box(ax, 3.6, 3.1, 2.7, 1.6, "Qwen3-VL-\nEmbedding-2B", "đóng băng,\n2.048 chiều")
    box(ax, 7.2, 4.2, 3.0, 1.3, "Dual-encoder", "adapter được train,\ntrung bình 3 seed", SOFT)
    box(ax, 7.2, 2.3, 3.0, 1.3, "Centroid", "giống context đã\ntừng dùng meme")
    box(ax, 7.2, 0.4, 3.0, 1.3, "Popularity", "log(1 + số lượt dùng)")
    box(ax, 11.3, 2.05, 2.7, 1.8, "Gộp điểm", "z(dual) + 2 × z(pop)\n+ 2 × z(centroid)\n→ top 20", SOFT)
    for a, b in (((2.7, 4.85), (3.6, 4.2)), ((2.7, 2.95), (3.6, 3.6)), ((6.3, 4.2), (7.2, 4.85)), ((6.3, 3.6), (7.2, 2.95)),
                 ((2.7, 1.25), (7.2, 2.55)), ((2.7, 0.85), (7.2, 0.85)), ((10.2, 4.85), (11.3, 3.5)), ((10.2, 2.95), (11.3, 2.95)),
                 ((10.2, 1.05), (11.3, 2.4))):
        arrow(a, b)
    ax.text(0.1, 5.75, "Nền xanh: phần của dự án có tham số được train hoặc chọn trên tập A", fontsize=12, color=MUTED)
    fig.savefig(OUT / "hinh_2_pipeline.png")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_ab("configs/context_ab.yaml")
    long_tail(np.array([e.count for e in prepare("configs/context_ab.yaml").table.entries]))
    pipeline()
    by_popularity(data, Path(data.cfg["data"]["out_dir"]))
    print(*sorted(OUT.iterdir()), sep="\n")


if __name__ == "__main__":
    main()
