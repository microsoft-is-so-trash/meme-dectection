"""Thí nghiệm hướng 4: ưu tiên meme đã dùng dưới cùng bài gốc, so với mô hình gộp 3 seed.

Input: config context_ab, điểm 3 seed trong <out_dir>/exp_dual. Output: <out_dir>/exp_same_root/a.{md,json}, b.{md,json}.
Trên A: mô hình gốc không được train bằng bài gốc đang chấm (fold chia theo bài gốc), còn luật được thấy các lượt
KHÁC context dưới bài đó, giống tình huống đề hỏi một bình luận mới dưới bài đã có trong A.
Số chỗ chọn lồng nhau, mỗi bài gốc tính bằng nhau để vài bài lớn không quyết định thay.
B chỉ chấm một lần với số chỗ đã chọn trên A: chạy `--final-b` sau khi có a.json; có b.json rồi thì không chấm lại.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_dual_tuning import BASE, SEEDS, read_job  # noqa: E402
from src.ab_experiment import FROZEN_WEIGHTS, load_ab  # noqa: E402
from src.adapters._common import read_jsonl  # noqa: E402
from src.adapters.context_ab import B_DIR, leak_free_mask  # noqa: E402
from src.baselines import centroid_scores, popularity_scores, top_k_indices  # noqa: E402
from src.encode import prepare  # noqa: E402
from src.metrics import bootstrap_ci, paired_bootstrap  # noqa: E402
from src.rank import fuse, nested_select  # noqa: E402
from src.same_root import SameRootIndex, context_keys, merge_same_root  # noqa: E402

SLOTS = (0, 1, 2, 3, 5, 10)
BINS = {"0": (0, 0), "1–2": (1, 2), "3–11": (3, 11), "từ 12": (12, 10**9)}
A_HEAD = ("| Số chỗ tối đa | A | Chênh với 3 seed [CI 95%] | Mỗi bài gốc bằng nhau | Theo lượt gán | Đáp án gặp ≥1 lần | "
          "Có bài gốc chung | Không có | Thêm / mất |\n|---|---|---|---|---|---|---|---|---|")


def fused_scores(data, split, exp: Path, fold: int | str) -> np.ndarray:
    dual = np.mean([read_job(exp, BASE, seed, fold)[0] for seed in SEEDS], axis=0)
    return fuse({"dual_encoder": dual, "popularity": popularity_scores(split), "centroid": centroid_scores(split)},
                FROZEN_WEIGHTS)


def meme_indices(prep, data) -> np.ndarray:
    index_of = {sha: i for i, sha in enumerate(data.meme_shas)}
    return np.array([index_of[prep.table.sha_of(o.meme_image)] for o in prep.dataset.occurrences])


def a_hits(data, prep, exp: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(trúng/trượt [số chỗ, lượt], số lần đáp án có trong train, có ứng viên cùng bài gốc không)."""
    keep = leak_free_mask(prep.dataset, prep.hasher)
    contexts = [o.context for o, k in zip(prep.dataset.occurrences, keep) if k]
    index = SameRootIndex.build(contexts, data.meme_idx, prep.hasher)
    counts = [index.lookup(c, prep.hasher).counts for c in contexts]
    hits, seen = np.zeros((len(SLOTS), len(contexts)), dtype=np.int8), np.zeros(len(contexts), dtype=int)
    for i, fold in enumerate(data.folds):
        split, val = data.fold_data(fold), fold.val_idx
        scores, truth = fused_scores(data, split, exp, i), data.meme_idx[val]
        base, rows = top_k_indices(scores, data.k), [counts[j] for j in val]
        for s, slots in enumerate(SLOTS):
            hits[s, val] = (merge_same_root(base, scores, rows, slots) == truth[:, None]).any(axis=1)
        seen[val] = np.bincount(split.train_meme_idx, minlength=split.n_memes)[truth]
    return hits, seen, np.array([bool(c) for c in counts])


def a_line(name: str, h: np.ndarray, base: np.ndarray, data, root_w: np.ndarray, seen: np.ndarray, has: np.ndarray) -> str:
    r = paired_bootstrap(h, base, groups=data.groups)
    return (f"| {name} | {h.mean():.4f} | {r.diff:+.4f} [{r.ci_low:+.4f}; {r.ci_high:+.4f}] | {np.average(h, weights=root_w):.4f} | "
            f"{np.average(h, weights=data.weight):.4f} | {h[seen > 0].mean():.4f} | {h[has].mean():.4f} | {h[~has].mean():.4f} | "
            f"{int((h > base).sum())} / {int((h < base).sum())} |")


def run_a(data, prep, out: Path) -> str:
    hits, seen, has = a_hits(data, prep, out.parent / "exp_dual")
    _, inverse = np.unique(data.groups, return_inverse=True)
    root_w = 1 / np.bincount(inverse)[inverse]
    nested, chosen = nested_select(hits, [f.val_idx for f in data.folds], root_w)
    best = int(np.argmax(hits @ root_w))
    lines = [f"{len(has)} lượt, {has.mean():.1%} có ứng viên cùng bài gốc", "", A_HEAD]
    lines += [a_line(str(s), h, hits[0], data, root_w, seen, has) for s, h in zip(SLOTS, hits)]
    lines.append(a_line(f"**chọn lồng nhau** (từng fold {[SLOTS[c] for c in chosen]}, toàn A {SLOTS[best]})", nested,
                        hits[0], data, root_w, seen, has))
    lines += ["", "| Số lần đáp án có trong train | Số lượt | 3 seed | Chọn lồng nhau |", "|---|---|---|---|"]
    for name, (lo, hi) in BINS.items():
        m = (seen >= lo) & (seen <= hi)
        lines.append(f"| {name} | {m.sum()} | {hits[0][m].mean():.4f} | {nested[m].mean():.4f} |")
    r = paired_bootstrap(nested, hits[0], groups=data.groups)
    payload = {"slots": SLOTS[best], "a": float(nested.mean()), "diff": r.diff, "ci": [r.ci_low, r.ci_high],
               "a_by_slots": dict(zip(map(str, SLOTS), hits.mean(axis=1).tolist()))}
    return save(out, "a", lines, payload)


def reply_echo(root: Path, data, prep, known: np.ndarray) -> np.ndarray:
    """Query mà A có lượt cùng bài gốc, cùng meme VÀ cùng câu reply: có thể là chính lượt đó bị ghi khác parent."""
    norm = lambda t: " ".join((t or "").lower().split())  # noqa: E731
    index_b = [r["context"] for r in read_jsonl(root / B_DIR / "contexts.jsonl")]
    by_root = {}
    for occ, meme in zip(prep.dataset.occurrences, known):
        r, p = context_keys(occ.context, prep.hasher)
        by_root.setdefault((r, int(meme), norm(occ.reply_text)), set()).add(p)
    flags = []
    for ctx, raw, truth in zip(prep.dataset.test_contexts, index_b, data.query_truth):
        r, p = context_keys(ctx, prep.hasher)
        flags.append(bool(r) and bool(by_root.get((r, int(truth), norm(raw["reply"])), set()) - {p}))
    return np.array(flags)


def run_b(data, prep, out: Path, slots: int) -> str:
    known = meme_indices(prep, data)
    index = SameRootIndex.build([o.context for o in prep.dataset.occurrences], known, prep.hasher)
    found = [index.lookup(c, prep.hasher) for c in prep.dataset.test_contexts]
    counts, truth = [f.counts for f in found], data.query_truth
    scores = fused_scores(data, data.final_data(), out.parent / "exp_dual", "B")
    base = top_k_indices(scores, data.k)
    top = merge_same_root(base, scores, counts, slots)
    h0, h1 = ((t == truth[:, None]).any(axis=1).astype(np.int8) for t in (base, top))
    has, echo = np.array([bool(c) for c in counts]), reply_echo(Path(data.cfg["data"]["root"]), data, prep, known)
    r, gained = paired_bootstrap(h1, h0), (h1 > h0)
    lines = [f"B: {len(truth)} query, số chỗ {slots} (chọn trên A)",
             f"- 3 seed: {h0.sum()}; thêm luật cùng bài gốc: {h1.sum()} (CI {bootstrap_ci(h1)})",
             f"- Chênh {r.diff:+.3f} [{r.ci_low:+.3f}; {r.ci_high:+.3f}]; thêm {gained.sum()}, mất {(h1 < h0).sum()}",
             f"- Có ứng viên cùng bài gốc: {has.sum()} query, trúng {h0[has].sum()} → {h1[has].sum()}",
             f"- Có lượt A trùng y hệt context (đã bị loại): {sum(f.n_same_context > 0 for f in found)} query",
             f"- Trúng thêm nhưng nghi là chính lượt đó (cùng bài, meme, reply): {(gained & echo).sum()}"]
    return save(out, "b", lines, {"slots": slots, "base": int(h0.sum()), "hits": int(h1.sum()), "diff": r.diff,
                                  "ci": [r.ci_low, r.ci_high], "gained_echo": int((gained & echo).sum())})


def save(out: Path, name: str, lines: list[str], payload: dict) -> str:
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / f"{name}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Luật cùng bài gốc")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--final-b", action="store_true", help="chấm B một lần với số chỗ đã chọn trên A")
    args = parser.parse_args()
    data, prep = load_ab(args.config), prepare(args.config)
    out = Path(data.cfg["data"]["out_dir"]) / "exp_same_root"
    if not args.final_b:
        print(run_a(data, prep, out))
        return
    if (out / "b.json").is_file():
        print("B đã chấm rồi, không chấm lại:\n" + (out / "b.md").read_text(encoding="utf-8"))
        return
    print(run_b(data, prep, out, json.loads((out / "a.json").read_text(encoding="utf-8"))["slots"]))


if __name__ == "__main__":
    main()
