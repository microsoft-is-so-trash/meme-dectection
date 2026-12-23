"""Khung thí nghiệm dùng chung cho gói A/B: cùng dữ liệu, cùng fold, so từng cặp với mô hình đã chốt.

Input: config context_ab, embedding meme thay thế (tuỳ chọn, cho thí nghiệm OCR/mô tả).
Output: ABData (A đã lọc rò rỉ + query B) và điểm từng fold của mọi nguồn, lưu đệm trên đĩa.
Vì sao: mọi cải tiến phải đo trên đúng một cách chia để so sánh từng cặp có nghĩa; lưu điểm từng fold
để thử nhiều cách xếp hạng mà không phải train lại dual-encoder.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.adapters.context_ab import annotation_counts, leak_free_mask, load_with_queries
from src.baselines import FoldData, centroid_scores, popularity_scores
from src.data_io import Fold, group_kfold, thread_keys
from src.dual_encoder import DualEncoderConfig, train_dual_encoder
from src.encode import encode_prepared, prepare
from src.metrics import paired_bootstrap
from src.rank import FusionWeights

FROZEN_WEIGHTS = FusionWeights("dual_encoder", {"popularity": 2.0, "centroid": 2.0})
FROZEN_EPOCHS = 5


@dataclass(frozen=True)
class ABData:
    cfg: Mapping
    contexts: np.ndarray
    meme_idx: np.ndarray
    groups: np.ndarray
    weight: np.ndarray  # số lượt gán nhãn của mỗi occurrence
    folds: tuple[Fold, ...]
    memes: np.ndarray
    meme_shas: tuple[str, ...]
    query_contexts: np.ndarray
    query_truth: np.ndarray  # chỉ số meme đúng của từng query B
    k: int

    def fold_data(self, fold: Fold) -> FoldData:
        t = fold.train_idx
        return FoldData(self.contexts[t], self.meme_idx[t], self.contexts[fold.val_idx], self.memes, self.groups[t])

    def final_data(self) -> FoldData:
        return FoldData(self.contexts, self.meme_idx, self.query_contexts, self.memes, self.groups)

    def dual_config(self, seed: int | None = None) -> DualEncoderConfig:
        section = self.cfg["dual_encoder"]
        return DualEncoderConfig.from_config(section, seed=int(section["seeds"][0]) if seed is None else seed, k=self.k)


def load_ab(config_path: str | Path) -> ABData:
    prep = prepare(config_path)
    cfg, ds, table = prep.cfg, prep.dataset, prep.table
    emb = encode_prepared(prep)
    index_of = {sha: i for i, sha in enumerate(emb.meme_shas)}
    keep = leak_free_mask(ds, prep.hasher)
    counts = annotation_counts(Path(cfg["data"]["root"]))
    groups = np.array(thread_keys(ds, prep.hasher))[keep]
    _, queries = load_with_queries(Path(cfg["data"]["root"]))
    truth = []
    for ctx in ds.test_contexts:
        shas = {table.sha_of(m) for m in queries.target_memes[ctx.context_id]}
        if len(shas) != 1:
            raise ValueError(f"query {ctx.context_id} có {len(shas)} meme đúng, cần đúng 1")
        truth.append(index_of[shas.pop()])
    return ABData(
        cfg=cfg, contexts=emb.train_contexts[keep],
        meme_idx=np.array([index_of[table.sha_of(o.meme_image)] for o in ds.occurrences])[keep], groups=groups,
        weight=np.array([counts[o.occurrence_id] for o in ds.occurrences], dtype=float)[keep],
        folds=group_kfold(groups, int(cfg["split"]["n_folds"]), int(cfg["seed"])),
        memes=emb.memes, meme_shas=emb.meme_shas, query_contexts=emb.test_contexts,
        query_truth=np.array(truth), k=int(cfg["retrieval"]["top_k"]),
    )


def source_scores(data: ABData, split: FoldData, cfg: DualEncoderConfig, fixed_epochs: int | None) -> dict[str, np.ndarray]:
    trained = train_dual_encoder(split.train_contexts, split.train_meme_idx, split.train_groups, split.memes, cfg,
                                 fixed_epochs=fixed_epochs)
    return {"dual_encoder": trained.score(split.val_contexts, split.memes), "centroid": centroid_scores(split),
            "popularity": popularity_scores(split)}


def cached_scores(data: ABData, cache_dir: Path) -> Iterator[tuple[Fold | None, FoldData, dict[str, np.ndarray]]]:
    """Lần lượt từng fold của A, cuối cùng là (None, ...) = train toàn bộ A rồi chấm query B."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    for i, fold in enumerate((*data.folds, None)):
        split = data.final_data() if fold is None else data.fold_data(fold)
        path = cache_dir / f"scores_{'B' if fold is None else i}.npz"
        if path.is_file():
            with np.load(path) as saved:
                scores = {name: saved[name] for name in saved.files}
        else:
            scores = source_scores(data, split, data.dual_config(), FROZEN_EPOCHS if fold is None else None)
            np.savez(path, **scores)
        yield fold, split, scores


def compare_line(name: str, hits: np.ndarray, base: np.ndarray, data: ABData, b_hits: np.ndarray, b_base: np.ndarray) -> str:
    """Một dòng bảng: A trung bình đều, chênh từng cặp, A theo lượt gán, B, chênh từng cặp trên B."""
    a = paired_bootstrap(hits, base, groups=data.groups)
    b = paired_bootstrap(b_hits, b_base)
    return (f"| {name} | {hits.mean():.4f} | {a.diff:+.4f} [{a.ci_low:+.4f}–{a.ci_high:+.4f}] | "
            f"{np.average(hits, weights=data.weight):.3f} | {b_hits.mean():.3f} | "
            f"{b.diff:+.3f} [{b.ci_low:+.3f}–{b.ci_high:+.3f}] |")


TABLE_HEAD = ("| Cách làm | A | A: chênh với mô hình chốt [CI 95%] | A theo lượt gán | B | B: chênh [CI 95%] |\n"
              "|---|---|---|---|---|---|")
