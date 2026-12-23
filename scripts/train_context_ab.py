"""Train dual-encoder + chọn trọng số gộp điểm bằng CV trên A, rồi chấm một lần trên 200 query B.

Input: config context_ab (embedding đọc từ cache của eval_context_ab.py, thiếu thì tự encode).
Output: <out_dir>/train_context_ab/{results.md,results.json,model.pt}.
Vì sao hai cách tính trung bình trên A: 'đều' = mỗi occurrence nặng như nhau (phân bố dùng meme tự nhiên);
'theo lượt gán' = nặng theo số lượt gán nhãn, giống cách query B được chọn (dồn vào meme phổ biến).
Chưa biết test ẩn theo phân bố nào nên báo cáo cả hai, mỗi cách chọn một bộ trọng số. KHÔNG chọn gì trên B.
Occurrence cùng bài gốc với query B bị loại khỏi train.
"""

from __future__ import annotations

import argparse
import functools
import json
import logging
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.eval_context_ab import _train_mask  # noqa: E402
from src.adapters.context_ab import annotation_counts, load_with_queries  # noqa: E402
from src.baselines import BASELINES, FoldData, knn_scores, top_k_indices  # noqa: E402
from src.data_io import group_kfold, thread_keys  # noqa: E402
from src.dual_encoder import DualEncoderConfig, train_dual_encoder  # noqa: E402
from src.encode import encode_prepared, prepare  # noqa: E402
from src.evaluate import _fold_data, default_methods  # noqa: E402
from src.metrics import bootstrap_ci, paired_bootstrap  # noqa: E402
from src.rank import fuse, fusion_grid, grid_hits, nested_select  # noqa: E402

logger = logging.getLogger(__name__)
GRID = {"knn": (0.0, 0.5, 1.0, 2.0), "popularity": (0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0), "centroid": (0.0, 0.5, 1.0, 2.0)}
SCHEMES = {"fusion_deu": "đều", "fusion_luot_gan": "theo lượt gán"}


def _cross_validate(cfg, emb, meme_idx, groups, folds, k):
    methods = default_methods(cfg)
    grid = fusion_grid("dual_encoder", list(GRID), GRID)
    hits = {name: np.zeros(len(meme_idx), dtype=np.int8) for name in methods}
    fusion_hits = np.zeros((len(grid), len(meme_idx)), dtype=np.int8)
    for i, fold in enumerate(folds, start=1):
        start = time.perf_counter()
        scores = {name: fn(_fold_data(emb, meme_idx, groups, fold)) for name, fn in methods.items()}
        truth = meme_idx[fold.val_idx]
        for name, s in scores.items():
            hits[name][fold.val_idx] = (top_k_indices(s, k) == truth[:, None]).any(axis=1)
        fusion_hits[:, fold.val_idx] = grid_hits(scores, grid, truth, k)
        logger.info("fold %d/%d xong sau %.0f giây", i, len(folds), time.perf_counter() - start)
    return hits, grid, fusion_hits, methods["dual_encoder"].best_epochs


def _score_queries(cfg, emb, meme_idx, groups, n_epochs, k, out: Path):
    """Train lại trên toàn bộ A (đã lọc) với số epoch chọn từ CV, trả về điểm mọi nguồn cho query B."""
    de_cfg = DualEncoderConfig.from_config(cfg["dual_encoder"], seed=int(cfg["dual_encoder"]["seeds"][0]), k=k)
    trained = train_dual_encoder(emb.train_contexts, meme_idx, groups, emb.memes, de_cfg, fixed_epochs=n_epochs)
    torch.save({"state_dict": trained.model.state_dict(), "dim": emb.memes.shape[1], "config": de_cfg.__dict__},
               out / "model.pt")
    fold = FoldData(emb.train_contexts, meme_idx, emb.test_contexts, emb.memes, train_groups=groups)
    knn = functools.partial(knn_scores, n_neighbors=int(cfg["retrieval"]["knn_neighbors"]))
    scores = {name: fn(fold) for name, fn in {**BASELINES, "knn": knn}.items()}
    return {**scores, "dual_encoder": trained.score(emb.test_contexts, emb.memes)}


def _ci(values, groups=None) -> str:
    low, high = bootstrap_ci(values, groups=groups)
    return f"{np.mean(values):.3f} [{low:.3f}–{high:.3f}]"


def run(config_path: str) -> str:
    prep = prepare(config_path)
    cfg, ds, table = prep.cfg, prep.dataset, prep.table
    k, root = int(cfg["retrieval"]["top_k"]), Path(cfg["data"]["root"])
    out = Path(cfg["data"]["out_dir"]) / "train_context_ab"
    out.mkdir(parents=True, exist_ok=True)

    emb = encode_prepared(prep)
    index_of = {sha: i for i, sha in enumerate(emb.meme_shas)}
    keep = _train_mask(ds, prep.hasher, "thread")
    meme_idx = np.array([index_of[table.sha_of(o.meme_image)] for o in ds.occurrences])[keep]
    groups = np.array(thread_keys(ds, prep.hasher))[keep]
    counts = annotation_counts(root)
    weight = np.array([counts[o.occurrence_id] for o in ds.occurrences], dtype=float)[keep]
    emb = replace(emb, train_contexts=emb.train_contexts[keep],
                  occurrence_ids=tuple(np.array(emb.occurrence_ids)[keep]))
    folds = group_kfold(groups, int(cfg["split"]["n_folds"]), int(cfg["seed"]))

    hits, grid, fusion_hits, epochs = _cross_validate(cfg, emb, meme_idx, groups, folds, k)
    val_idx = [f.val_idx for f in folds]
    chosen = {}
    for name, w in (("fusion_deu", np.ones(len(meme_idx))), ("fusion_luot_gan", weight)):
        hits[name], _ = nested_select(fusion_hits, val_idx, w)
        chosen[name] = grid[int(np.argmax(fusion_hits @ w))]

    n_epochs = max(1, int(round(float(np.median(epochs)))))
    q_scores = _score_queries(cfg, emb, meme_idx, groups, n_epochs, k, out)
    _, qs = load_with_queries(root)
    truth = [{index_of[table.sha_of(m)] for m in qs.target_memes[c.context_id]} for c in ds.test_contexts]
    q_scores = {**q_scores, **{name: fuse(q_scores, w) for name, w in chosen.items()}}
    q_hits = {name: np.array([bool(set(row) & t) for row, t in zip(top_k_indices(s, k).tolist(), truth)], dtype=float)
              for name, s in q_scores.items()}

    lines = [f"Encoder `{emb.encoder_fingerprint}` · {len(meme_idx)} occurrence A ({len(set(groups))} bài gốc), "
             f"{len(folds)} fold theo bài gốc · {len(truth)} query B · Hit@{k}", "",
             "| Phương pháp | A, trung bình đều [CI 95%] | A: hơn popularity [CI 95%] | A, theo lượt gán | B [CI 95%] | B: hơn popularity [CI 95%] |",
             "|---|---|---|---|---|---|"]
    for name in q_hits:
        d = paired_bootstrap(q_hits[name], q_hits["popularity"])
        a = paired_bootstrap(hits[name], hits["popularity"], groups=groups)
        lines.append(f"| {name} | {_ci(hits[name], groups)} | {a.diff:+.4f} [{a.ci_low:+.4f}–{a.ci_high:+.4f}] | {np.average(hits[name], weights=weight):.3f} | "
                     f"{_ci(q_hits[name])} | {d.diff:+.3f} [{d.ci_low:+.3f}–{d.ci_high:+.3f}] |")
    lines += ["", f"Epoch tốt nhất theo fold: {list(epochs)} → train cuối {n_epochs} epoch."]
    lines += [f"Trọng số {name} (chọn trên A, trung bình {SCHEMES[name]}): `{w.to_dict()}`" for name, w in chosen.items()]
    report = "\n".join(lines)
    (out / "results.md").write_text(report + "\n", encoding="utf-8")
    payload = {"encoder": emb.encoder_fingerprint, "best_epochs": list(epochs), "n_epochs": n_epochs,
               "weights": {n: w.to_dict() for n, w in chosen.items()},
               "a_uniform": {n: float(h.mean()) for n, h in hits.items()},
               "a_by_annotation": {n: float(np.average(h, weights=weight)) for n, h in hits.items()},
               "b_hits": {n: h.astype(int).tolist() for n, h in q_hits.items()},
               "query_ids": [c.context_id for c in ds.test_contexts]}
    (out / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description="Train và chấm mô hình chính trên gói A/B")
    parser.add_argument("--config", default="configs/context_ab_cpu.yaml")
    print(run(parser.parse_args().config))


if __name__ == "__main__":
    main()
