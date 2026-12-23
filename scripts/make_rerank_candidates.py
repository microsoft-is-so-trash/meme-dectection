"""Chọn ứng viên cho reranker (chạy trên máy local, sau exp_dual_tuning.py).

Input: điểm dual-encoder 3 seed trong <out_dir>/exp_dual. Output trong <out_dir>/exp_rerank/:
  candidates.npz  gửi lên Kaggle: khoá query, SHA meme, chỉ số và điểm của top-100 ứng viên. KHÔNG có đáp án.
  answers.npz     giữ ở local: đáp án, fold, hit của tầng 1 cho mọi query.
Chỉ xuất query có đáp án trong top-100: query khác chắc chắn trượt dù xếp lại thế nào nên hit = 0 mà không cần chấm.
Thứ tự: query B trước, rồi query A xáo ngẫu nhiên, để dừng giữa chừng vẫn có mẫu A không lệch.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_dual_tuning import BASE, SEEDS, read_job  # noqa: E402
from src.ab_experiment import FROZEN_WEIGHTS, load_ab  # noqa: E402
from src.adapters.context_ab import leak_free_mask  # noqa: E402
from src.baselines import centroid_scores, popularity_scores, top_k_indices  # noqa: E402
from src.encode import prepare  # noqa: E402
from src.rank import fuse  # noqa: E402

DEPTH = 100
SHUFFLE_SEED = 42


def stage1(split, dual: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    fused = fuse({"dual_encoder": dual, "popularity": popularity_scores(split), "centroid": centroid_scores(split)},
                 FROZEN_WEIGHTS)
    top = top_k_indices(fused, DEPTH)
    return top, np.take_along_axis(fused, top, axis=1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Chọn ứng viên cho reranker")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    args = parser.parse_args()
    data, prep = load_ab(args.config), prepare(args.config)
    out_dir = Path(data.cfg["data"]["out_dir"])
    keep = leak_free_mask(prep.dataset, prep.hasher)
    a_ids = np.array([o.occurrence_id for o in prep.dataset.occurrences])[keep]
    b_ids = np.array([c.context_id for c in prep.dataset.test_contexts])
    n = len(a_ids)
    top, scores, fold_of = np.zeros((n, DEPTH), dtype=np.int32), np.zeros((n, DEPTH), dtype=np.float32), np.zeros(n, dtype=int)
    for i, fold in enumerate(data.folds):
        dual = np.mean([read_job(out_dir / "exp_dual", BASE, s, i)[0] for s in SEEDS], axis=0)
        top[fold.val_idx], scores[fold.val_idx] = stage1(data.fold_data(fold), dual)
        fold_of[fold.val_idx] = i
    b_dual = np.mean([read_job(out_dir / "exp_dual", BASE, s, "B")[0] for s in SEEDS], axis=0)
    b_top, b_scores = stage1(data.final_data(), b_dual)

    keys = np.concatenate([[f"B:{i}" for i in b_ids], [f"A:{i}" for i in a_ids]])
    top, scores = np.concatenate([b_top, top]), np.concatenate([b_scores, scores])
    truth = np.concatenate([data.query_truth, data.meme_idx])
    reachable = (top == truth[:, None]).any(axis=1)
    n_b = len(b_ids)
    order = np.concatenate([np.arange(n_b), n_b + np.random.default_rng(SHUFFLE_SEED).permutation(n)])
    todo = order[reachable[order]]
    out = out_dir / "exp_rerank"
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "candidates.npz", keys=keys[todo], shas=np.array(data.meme_shas), memes=top[todo],
                        stage1=scores[todo])
    np.savez_compressed(out / "answers.npz", keys=keys, truth=truth, reachable=reachable,
                        fold=np.concatenate([np.full(n_b, -1), fold_of]), groups=np.concatenate([b_ids, data.groups]),
                        weight=np.concatenate([np.ones(n_b), data.weight]))
    hit20 = (top[:, :data.k] == truth[:, None]).any(axis=1)
    for name, part in (("B", slice(None, n_b)), ("A", slice(n_b, None))):
        print(f"{name}: tầng 1 hit@20 {hit20[part].mean():.4f} | trần top-{DEPTH} {reachable[part].mean():.4f} | "
              f"{reachable[part].sum()} query cần chấm")
    print(f"tổng {len(todo) * DEPTH:,} cặp")


if __name__ == "__main__":
    main()
