"""Vẽ hai hình riêng của tài liệu vấn đáp: bảng điểm InfoNCE và đầu vào/đầu ra khi học đa mục tiêu.

Input: không đọc dữ liệu, chỉ là sơ đồ. Output: van_dap/figures/{hinh_bang_logits,hinh_da_muc_tieu}.png.
Dùng lại kiểu vẽ của scripts/report_figures_model.py. Chạy từ thư mục gốc: python van_dap/ve_hinh.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from matplotlib.patches import Rectangle  # noqa: E402

from scripts.report_figures_model import BLUE, GRAY, GRID, INK, MUTED, SOFT, arrow, box, canvas, plt  # noqa: E402

OUT = ROOT / "van_dap" / "figures"
N_PAIRS, N_RANDOM = 5, 2
MASKED = {(1, 3), (3, 1)}  # hai context cùng dùng một meme


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def cell_style(row: int, col: int) -> tuple[str, str, str]:
    if row == col:
        return BLUE, "kéo", "white"
    if (row, col) in MASKED:
        return GRID, "−∞", MUTED
    return "white", "đẩy", INK


def logits_table() -> None:
    fig, ax = canvas(11, 5.6, 14.2, 7.2)
    left, top, width, height = 2.6, 5.6, 1.0, 0.85
    for col in range(N_PAIRS + N_RANDOM):
        x = left + col * width + (0.3 if col >= N_PAIRS else 0)
        name = f"m{col + 1}" if col < N_PAIRS else f"r{col - N_PAIRS + 1}"
        ax.text(x + width / 2, top + 0.22, name, ha="center", va="center", fontsize=13, fontweight="bold")
        for row in range(N_PAIRS):
            fill, text, color = cell_style(row, col)
            y = top - (row + 1) * height
            ax.add_patch(Rectangle((x, y), width, height, facecolor=fill, edgecolor=GRAY, linewidth=0.8))
            ax.text(x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=12.5, color=color)
    for row in range(N_PAIRS):
        ax.text(left - 0.2, top - (row + 0.5) * height, f"context {row + 1}", ha="right", va="center", fontsize=13)
    ax.text(left + N_PAIRS * width / 2, 6.45, "meme của các cặp trong batch\n(thật: 512 cột)", ha="center", va="center", fontsize=12.5, color=MUTED)
    ax.text(left + N_PAIRS * width + 0.3 + N_RANDOM * width / 2, 6.45, "ngẫu nhiên\n(thật: 64 cột)", ha="center", va="center", fontsize=12.5, color=MUTED)
    notes = (("Đường chéo", "cặp đúng, điểm được tăng"), ("Ô trắng", "mẫu sai, điểm bị giảm"),
             ("Ô xám, −∞", "cùng một meme với đáp án\nnên bị che, không tính"))
    for i, (title, detail) in enumerate(notes):
        y = 5.0 - i * 1.45
        ax.text(10.4, y, title, ha="left", va="center", fontsize=14, fontweight="bold")
        ax.text(10.4, y - 0.28, detail, ha="left", va="top", fontsize=12.5, color=MUTED)
    ax.text(0.1, 0.55, "Trong hình, context 2 và context 4 cùng dùng một meme, nên m2 và m4 là một", fontsize=12.5, color=MUTED)
    save(fig, "hinh_bang_logits")


def multi_objective() -> None:
    fig, ax = canvas(11.5, 5.8, 15.6, 7.8)
    for x, text in ((1.2, "ĐẦU VÀO"), (13.4, "ĐẦU RA KHI TRAIN")):
        ax.text(x, 7.4, text, ha="center", va="center", fontsize=13, color=MUTED)
    box(ax, 0.1, 4.6, 2.2, 1.6, "Context", "chữ, ảnh")
    box(ax, 0.1, 1.6, 2.2, 1.6, "Meme", "ảnh")
    box(ax, 3.1, 1.6, 2.3, 4.6, "Qwen", "đóng băng,\n2.048 chiều")
    box(ax, 6.2, 4.6, 2.5, 1.6, "Adapter\ncontext", "", SOFT)
    box(ax, 6.2, 1.6, 2.5, 1.6, "Adapter\nmeme", "", SOFT)
    for y in (5.4, 2.4):
        arrow(ax, (2.3, y), (3.1, y))
        arrow(ax, (5.4, y), (6.2, y))
    heads = ((5.8, "InfoNCE", "bảng điểm 512 × 576", False), (4.0, "Function", "8 lớp", True),
             (2.2, "Stance", "4 lớp", True), (0.4, "Target", "4 lớp", True))
    ax.plot([8.7, 9.5], [5.4, 5.4], color=MUTED, linewidth=1.2)
    ax.plot([8.7, 9.5], [2.4, 2.4], color=MUTED, linewidth=1.2)
    ax.plot([9.5, 9.5], [1.05, 6.45], color=MUTED, linewidth=1.2)
    for y, title, detail, dashed in heads:
        box(ax, 11.4, y, 4.0, 1.3, title, detail, "white" if dashed else SOFT, dashed=dashed)
        arrow(ax, (9.5, y + 0.65), (11.4, y + 0.65), dashed=dashed)
    ax.text(0.1, 0.55, "Nét đứt: chỉ dùng khi train, bỏ đi khi dự đoán", fontsize=12.5, color=MUTED)
    save(fig, "hinh_da_muc_tieu")


if __name__ == "__main__":
    logits_table()
    multi_objective()
