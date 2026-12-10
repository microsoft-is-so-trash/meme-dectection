"""Đánh giá offline: cross-validation GroupKFold theo thread cho các phương pháp, in bảng Recall@20 + CI.

Input: file config. Output: bảng kết quả trên màn hình và <data.out_dir>/eval/results.{json,md}.
Mỗi occurrence nằm ở fold val đúng một lần; đáp án của nó là SHA meme đã dùng.
Vì sao CI theo cụm thread: các occurrence cùng thread không độc lập, lấy mẫu theo dòng cho CI hẹp giả tạo.
Vì sao so cặp với popularity: Đề/Log yêu cầu mô hình phải thắng popularity vượt ngoài sai số.
Chạy: python -m src.evaluate --config configs/fake.yaml
"""

from __future__ import annotations

import argparse
import functools
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.baselines import BASELINES, FoldData, Scorer, knn_scores, top_k_indices
from src.data_io import Fold, group_kfold, thread_keys
from src.dual_encoder import DualEncoderConfig, dual_encoder_scores
from src.encode import Embeddings, Prepared, encode_prepared, prepare
from src.metrics import PairedResult, bootstrap_ci, paired_bootstrap

DATA_WARNINGS: dict[str, str] = {
    "fake": "DATA GIẢ: chỉ để kiểm tra code, KHÔNG đưa vào report.",
    "context_a": "SNAPSHOT context_A CHƯA VERIFY: chỉ để kiểm tra code, KHÔNG đưa vào report.",
}


@dataclass(frozen=True)
class MethodResult:
    hits: np.ndarray
    recall: float
    ci_low: float
    ci_high: float
    vs_popularity: PairedResult


@dataclass(frozen=True)
class CVReport:
    methods: Mapping[str, MethodResult]
    folds: tuple[Fold, ...]
    n_occurrences: int
    n_threads: int
    k: int
    warning: str


def _fold_data(emb: Embeddings, meme_idx: np.ndarray, groups: np.ndarray, fold: Fold) -> FoldData:
    return FoldData(emb.train_contexts[fold.train_idx], meme_idx[fold.train_idx],
                    emb.train_contexts[fold.val_idx], emb.memes, train_groups=groups[fold.train_idx])


def _cv_hits(scorer: Scorer, emb: Embeddings, meme_idx: np.ndarray, groups: np.ndarray, folds,
             k: int) -> np.ndarray:
    hits = np.zeros(len(meme_idx), dtype=np.int8)
    for fold in folds:
        top = top_k_indices(scorer(_fold_data(emb, meme_idx, groups, fold)), k)
        hits[fold.val_idx] = (top == meme_idx[fold.val_idx, None]).any(axis=1)
    return hits


def default_methods(cfg: Mapping, include_trained: bool = True) -> dict[str, Scorer]:
    """4 baseline; thêm dual-encoder (seed đầu tiên trong config) nếu include_trained."""
    neighbors = int(cfg["retrieval"]["knn_neighbors"])
    methods: dict[str, Scorer] = {**BASELINES, "knn": functools.partial(knn_scores, n_neighbors=neighbors)}
    if include_trained:
        de_cfg = DualEncoderConfig.from_config(cfg["dual_encoder"], seed=int(cfg["dual_encoder"]["seeds"][0]),
                                               k=int(cfg["retrieval"]["top_k"]))
        methods["dual_encoder"] = functools.partial(dual_encoder_scores, cfg=de_cfg)
    return methods


def run_cv(config_path: str | Path, methods: Mapping[str, Scorer] | None = None,
           prep: Prepared | None = None) -> CVReport:
    prep = prep or prepare(config_path)
    cfg, k = prep.cfg, int(prep.cfg["retrieval"]["top_k"])
    emb = encode_prepared(prep)
    index_of = {sha: i for i, sha in enumerate(emb.meme_shas)}
    meme_idx = np.array([index_of[prep.table.sha_of(o.meme_image)] for o in prep.dataset.occurrences])
    groups = np.array(thread_keys(prep.dataset, prep.hasher))
    folds = group_kfold(groups, int(cfg["split"]["n_folds"]), int(cfg["seed"]))

    methods = methods if methods is not None else default_methods(cfg)
    hits = {name: _cv_hits(fn, emb, meme_idx, groups, folds, k) for name, fn in methods.items()}
    base = hits.get("popularity", next(iter(hits.values())))
    results = {
        name: MethodResult(h, float(h.mean()), *bootstrap_ci(h, seed=0, groups=groups),
                           paired_bootstrap(h, base, seed=0, groups=groups))
        for name, h in hits.items()
    }
    report = CVReport(results, folds, len(meme_idx), len(set(groups)), k,
                      DATA_WARNINGS.get(cfg["data"]["adapter"], ""))
    write_report(report, Path(cfg["data"]["out_dir"]) / "eval")
    return report


def to_markdown(report: CVReport) -> str:
    lines = [f"# Kết quả CV ({len(report.folds)} fold theo thread)", ""]
    if report.warning:
        lines += [f"> **{report.warning}**", ""]
    lines += [f"{report.n_occurrences} occurrence, {report.n_threads} thread. CI 95% bootstrap theo cụm thread.", "",
              f"| Phương pháp | Recall@{report.k} | CI 95% | Hơn popularity | CI chênh lệch | p(không hơn) |",
              "|---|---|---|---|---|---|"]
    for name, r in report.methods.items():
        p = r.vs_popularity
        lines.append(f"| {name} | {r.recall:.3f} | {r.ci_low:.3f}–{r.ci_high:.3f} | {p.diff:+.3f} | "
                     f"{p.ci_low:+.3f}–{p.ci_high:+.3f} | {p.p_not_better:.3f} |")
    return "\n".join(lines) + "\n"


def write_report(report: CVReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "warning": report.warning, "k": report.k, "n_folds": len(report.folds),
        "n_occurrences": report.n_occurrences, "n_threads": report.n_threads,
        "methods": {name: {"recall": r.recall, "ci": [r.ci_low, r.ci_high],
                           "vs_popularity": vars(r.vs_popularity)} for name, r in report.methods.items()},
    }
    (out_dir / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "results.md").write_text(to_markdown(report), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="CV theo thread cho các baseline và dual-encoder")
    parser.add_argument("--config", required=True)
    parser.add_argument("--baselines-only", action="store_true", help="bỏ qua dual-encoder (không train)")
    args = parser.parse_args()
    prep = prepare(args.config)
    methods = default_methods(prep.cfg, include_trained=not args.baselines_only)
    print(to_markdown(run_cv(args.config, methods=methods, prep=prep)))


if __name__ == "__main__":
    main()
