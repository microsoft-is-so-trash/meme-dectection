"""Vẽ năm hình bổ sung của báo cáo: đầu vào/đầu ra, kiến trúc Qwen, dual-encoder, loss theo nhãn, đường Pareto.

Input: outputs/context_ab/exp_multitask/log_s012.txt và outputs/context_ab/exp_slots/results.md (kết quả đã đo, không tính lại).
Output: report/figures/{hinh_dau_vao_dau_ra,hinh_kien_truc_qwen,hinh_dual_encoder,hinh_loss_nhan,hinh_pareto}.png.
Chỉ cần matplotlib. Chạy: python scripts/report_figures_model.py
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

OUT, RESULTS = Path("report/figures"), Path("outputs/context_ab")
BLUE, INK, MUTED, GRID, SOFT, GRAY = "#257de0", "#191919", "#666666", "#e4e4e4", "#eaf2fc", "#9a9a9a"
for font_file in sorted((Path.home() / ".local/share/fonts/latin-modern-vn").glob("*.ttf")):
    font_manager.fontManager.addfont(font_file)
plt.rcParams.update({"font.family": ["Latin Modern Roman VN", "DejaVu Sans"], "font.size": 13, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "savefig.dpi": 200})

LOSS_ROWS = (("ctx lam0.03", "Chỉ context, w = 0,03"), ("ctx lam0.1", "Chỉ context, w = 0,1"), ("ctx lam0.3", "Chỉ context, w = 0,3"),
             ("ctx lam1", "Chỉ context, w = 1"), ("share lam0.03", "Hai tháp, w = 0,03"), ("share lam0.1", "Hai tháp, w = 0,1"),
             ("share lam0.3", "Hai tháp, w = 0,3"), ("share lam1", "Hai tháp, w = 1"), ("cosgate lam0.3", "Hai tháp, cổng cosine, w = 0,3"),
             ("MGDA raw", "MGDA, không chuẩn hoá"), ("MGDA loss-norm", "MGDA, có chuẩn hoá loss"),
             ("ctx xao0.1", "Nhãn xáo trộn, chỉ context, w = 0,1"), ("ctx xao0.3", "Nhãn xáo trộn, chỉ context, w = 0,3"),
             ("share xao0.1", "Nhãn xáo trộn, hai tháp, w = 0,1"), ("share xao0.3", "Nhãn xáo trộn, hai tháp, w = 0,3"))


def vn(value: float, digits: int, sign: bool = False) -> str:
    text = f"{value:+.{digits}f}" if sign and value else f"{value:.{digits}f}"
    return text.replace("-", "−").replace(".", ",")


def canvas(width: float, height: float, xlim: float, ylim: float):
    fig, ax = plt.subplots(figsize=(width, height), layout="constrained")
    ax.set(xlim=(0, xlim), ylim=(0, ylim))
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, detail="", fill="white", dashed=False) -> None:
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08", facecolor=fill, edgecolor=GRAY if dashed else BLUE,
                                linewidth=1.2, linestyle="--" if dashed else "-"))
    lines = detail.count("\n") + 1 if detail else 0
    ax.text(x + w / 2, y + h / 2 + 0.19 * lines, title, ha="center", va="center", fontsize=14, fontweight="bold")
    if detail:
        ax.text(x + w / 2, y + h / 2 - 0.25 * (title.count("\n") + 1), detail, ha="center", va="center", fontsize=12.5, color=MUTED)


def arrow(ax, a, b, dashed=False) -> None:
    ax.annotate("", b, a, arrowprops={"arrowstyle": "-|>", "color": GRAY if dashed else MUTED, "linewidth": 1.2,
                                      "linestyle": "--" if dashed else "-", "shrinkA": 0, "shrinkB": 0})


def save(fig, name: str) -> None:
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def input_output() -> None:
    fig, ax = canvas(11, 5.0, 14.2, 6.5)
    for x, text in ((1.75, "ĐẦU VÀO"), (7.1, "HỆ THỐNG"), (12.2, "ĐẦU RA")):
        ax.text(x, 6.2, text, ha="center", va="center", fontsize=13, color=MUTED)
    box(ax, 0.1, 4.5, 3.3, 1.3, "Bài gốc", "chữ và ảnh")
    box(ax, 0.1, 2.8, 3.3, 1.3, "Bình luận cha", "chữ và ảnh")
    box(ax, 0.1, 0.2, 3.3, 1.5, "Thư viện meme", "7.034 ảnh khác nhau,\ndùng chung cho mọi context")
    box(ax, 5.0, 3.3, 4.2, 2.0, "Ghép context", "“Bài đăng: …”\n“Bình luận: …”\nkèm tối đa 2 ảnh")
    box(ax, 5.0, 0.2, 4.2, 1.9, "Chấm điểm và xếp hạng", "7.034 điểm cho mỗi context,\nlấy 20 điểm cao nhất")
    box(ax, 10.6, 0.2, 3.3, 4.1, "20 meme khác nhau", "context_id, rank,\nmeme_filename\n\nrank 1 là meme\ncao điểm nhất")
    for a, b in (((3.4, 5.15), (5.0, 4.7)), ((3.4, 3.45), (5.0, 3.9)), ((7.1, 3.3), (7.1, 2.1)), ((3.4, 0.95), (5.0, 0.95)), ((9.2, 1.15), (10.6, 1.15))):
        arrow(ax, a, b)
    save(fig, "hinh_dau_vao_dau_ra")


def qwen() -> None:
    fig, ax = canvas(11, 5.6, 14.2, 7.2)
    box(ax, 0.1, 4.5, 2.5, 1.5, "Ảnh", "chia thành các ô\n16 × 16 pixel")
    box(ax, 3.4, 4.5, 3.3, 1.5, "Vision encoder", "SigLIP-2, 24 lớp,\n1.024 chiều")
    box(ax, 7.5, 4.5, 2.9, 1.5, "Merger (MLP)", "2 × 2 ô → 1 token,\n2.048 chiều")
    box(ax, 0.1, 1.9, 2.5, 1.5, "Chữ", "câu hướng dẫn và\nnội dung")
    box(ax, 3.4, 1.9, 3.3, 1.5, "Tokenizer", "token chữ,\n2.048 chiều")
    box(ax, 7.5, 1.3, 2.9, 2.1, "Qwen3", "28 lớp transformer,\n2.048 chiều,\nđọc chung chữ và ảnh")
    box(ax, 11.2, 1.3, 2.8, 2.1, "Vector đại diện", "token cuối, chuẩn hoá\nđộ dài về 1,\n2.048 chiều")
    for a, b in (((2.6, 5.25), (3.4, 5.25)), ((6.7, 5.25), (7.5, 5.25)), ((8.95, 4.5), (8.95, 3.4)), ((2.6, 2.65), (3.4, 2.65)),
                 ((6.7, 2.65), (7.5, 2.65)), ((10.4, 2.35), (11.2, 2.35))):
        arrow(ax, a, b)
    arrow(ax, (5.9, 4.5), (7.5, 3.15), dashed=True)
    ax.text(6.5, 3.75, "DeepStack", ha="right", va="center", fontsize=12.5, color=MUTED)
    ax.text(0.1, 6.75, "Toàn bộ các khối trong hình được giữ nguyên trọng số, dự án không train lại", fontsize=12.5, color=MUTED)
    ax.text(0.1, 0.55, "Nét đứt: đặc trưng từ ba lớp giữa của vision encoder được cộng vào ba lớp đầu của Qwen3", fontsize=12.5, color=MUTED)
    save(fig, "hinh_kien_truc_qwen")


def dual_encoder() -> None:
    fig, ax = canvas(11, 5.2, 14.2, 6.8)
    for y, name in ((4.0, "context"), (1.2, "meme")):
        box(ax, 0.1, y, 2.5, 1.4, f"Vector {name}", "từ Qwen,\n2.048 chiều")
        box(ax, 3.5, y, 3.6, 1.4, f"Adapter {name}", "2.048 → 256 → 2.048", SOFT)
        box(ax, 8.2, y, 2.3, 1.4, "Cộng", "rồi chuẩn hoá\nđộ dài về 1")
        for a, b in (((2.6, y + 0.7), (3.5, y + 0.7)), ((7.1, y + 0.7), (8.2, y + 0.7))):
            arrow(ax, a, b)
        ax.plot([1.35, 1.35, 9.35], [y + 1.4, y + 1.75, y + 1.75], color=MUTED, linewidth=1.2, solid_joinstyle="miter")
        arrow(ax, (9.35, y + 1.75), (9.35, y + 1.4))
        ax.text(5.3, y + 1.9, "nối tắt: giữ lại vector gốc", ha="center", va="bottom", fontsize=12, color=MUTED)
    box(ax, 11.4, 2.45, 2.6, 1.7, "InfoNCE", "cosine giữa\nhai vector")
    arrow(ax, (10.5, 4.7), (11.4, 3.8))
    arrow(ax, (10.5, 1.9), (11.4, 2.8))
    ax.text(0.1, 0.45, "Nền xanh: phần được train, tổng cộng khoảng 2,1 triệu tham số", fontsize=12.5, color=MUTED)
    save(fig, "hinh_dual_encoder")


def read_losses() -> dict[str, tuple[float, float, float]]:
    text = (RESULTS / "exp_multitask/log_s012.txt").read_text(encoding="utf-8")
    pattern = re.compile(r"^(.+?)\s+alone .*?\| fused [\d.]+ ([+-][\d.]+) \[([+-][\d.]+);([+-][\d.]+)\]", re.M)
    return {m[1].strip(): (float(m[2]), float(m[3]), float(m[4])) for m in pattern.finditer(text)}


def label_losses() -> None:
    values = read_losses()
    fig, ax = plt.subplots(figsize=(9.6, 6.2), layout="constrained")
    ax.axvline(0, color=INK, linewidth=1)
    for i, (key, _) in enumerate(LOSS_ROWS):
        diff, low, high = values[key]
        color = GRAY if "xao" in key else BLUE
        ax.plot([low, high], [i, i], color=color, linewidth=2, solid_capstyle="round")
        ax.plot(diff, i, "o", color=color, markersize=9, markeredgecolor="white", markeredgewidth=1.5)
        ax.text(0.0026, i, vn(diff, 4, sign=True), va="center", ha="left", fontsize=12)
    ax.axhline(10.5, color=GRID, linewidth=1)
    ax.set_yticks(range(len(LOSS_ROWS)), [name for _, name in LOSS_ROWS], color=INK)
    ax.invert_yaxis()
    ax.set_xlim(-0.0048, 0.0034)
    ticks = (-0.004, -0.002, 0, 0.002)
    ax.set_xticks(ticks, [vn(t, 3, sign=True) if t else "0" for t in ticks])
    ax.set_xlabel("Chênh lệch Hit@20 trên tập A, kèm khoảng tin cậy 95%")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    save(fig, "hinh_loss_nhan")


def read_slots() -> list[tuple[str, float, float]]:
    rows = []
    for line in (RESULTS / "exp_slots/results.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if re.match(r"(mô hình chốt|\d+ chỗ)", cells[0]):
            rows.append((cells[0], float(cells[1]), float(cells[3])))
    return rows


def pareto() -> None:
    rows = read_slots()
    dominated = lambda p: any(q[1] >= p[1] and q[2] >= p[2] and q[1:] != p[1:] for q in rows)  # noqa: E731
    front = sorted((r for r in rows if not dominated(r)), key=lambda r: r[2])
    rest = [r for r in rows if dominated(r)]
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    ax.plot([r[2] for r in rest], [r[1] for r in rest], "o", color=GRAY, markersize=8, markeredgecolor="white", label="Bị cấu hình khác trội hơn")
    ax.plot([r[2] for r in front], [r[1] for r in front], "-o", color=BLUE, linewidth=2, markersize=10, markeredgecolor="white",
            markeredgewidth=1.5, label="Trên đường Pareto")
    offsets = {"mô hình chốt": ("Không dành chỗ (cách đang dùng)", (-10, -4), "right"), "1 chỗ, mọi meme": ("1 chỗ", (11, 2), "left"),
               "2 chỗ, mọi meme": ("2 chỗ", (2, 11), "center"), "4 chỗ, mọi meme": ("4 chỗ", (0, 11), "center")}
    for name, y, x in front:
        text, offset, align = offsets[name]
        ax.annotate(text, (x, y), offset, textcoords="offset points", ha=align, va="center" if align != "center" else "bottom", fontsize=12.5)
    ax.set_xlim(0.320, 0.3775)
    ax.set_ylim(0.0483, 0.0551)
    ax.set_xticks([0.32, 0.33, 0.34, 0.35, 0.36, 0.37], [vn(v, 2) for v in (0.32, 0.33, 0.34, 0.35, 0.36, 0.37)])
    ax.set_yticks([0.049, 0.050, 0.051, 0.052, 0.053, 0.054, 0.055], [vn(v, 3) for v in (0.049, 0.050, 0.051, 0.052, 0.053, 0.054, 0.055)])
    ax.set_xlabel("Hit@20 theo lượt gán (nghiêng về meme phổ biến)")
    ax.set_ylabel("Hit@20 tính đều (nhạy với meme hiếm)")
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper left", fontsize=12)
    save(fig, "hinh_pareto")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for draw in (input_output, qwen, dual_encoder, label_losses, pareto):
        draw()


if __name__ == "__main__":
    main()
