"""Đánh giá reranker (chạy local): so mọi luật xếp lại với tầng 1 (trung bình 3 seed) trên cùng query.

Input: <out_dir>/exp_rerank/{candidates,answers}.npz + các file JSONL điểm từ Kaggle.
Output: bảng markdown + results.md. Luật được chọn lồng nhau trên A; B chỉ để chấm.
Nếu Kaggle chưa chấm hết A: phần đã chấm là mẫu ngẫu nhiên, nên lấy cùng tỷ lệ query chắc chắn trượt để hit@20 không lệch.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_config  # noqa: E402
from src.metrics import paired_bootstrap  # noqa: E402
from src.rank import nested_select  # noqa: E402
from src.rerank import RULES, rerank  # noqa: E402

SAMPLE_SEED = 0
K = 20


def read_scores(paths: list[Path]) -> dict[str, list[float]]:
    return {row["key"]: row["scores"] for p in paths for line in p.read_text(encoding="utf-8").splitlines()
            if line.strip() for row in [json.loads(line)]}


def hit_matrix(candidates: dict, answers: dict, scores: dict[str, list[float]]) -> np.ndarray:
    """(luật, query) theo thứ tự answers; -1 = query cần chấm mà chưa có điểm."""
    position = {k: i for i, k in enumerate(answers["keys"].tolist())}
    hits = np.where(answers["reachable"], -1, 0).astype(np.int8)[None, :].repeat(len(RULES), axis=0)
    rows = [r for r, k in enumerate(candidates["keys"].tolist()) if k in scores]
    index = np.array([position[candidates["keys"][r]] for r in rows])
    given = np.array([scores[candidates["keys"][r]] for r in rows], dtype=np.float32)
    for i, rule in enumerate(RULES):
        top = rerank(candidates["memes"][rows], candidates["stage1"][rows], given, rule, K)
        hits[i, index] = (top == answers["truth"][index][:, None]).any(axis=1)
    return hits


def unbiased_subset(hits: np.ndarray, reachable: np.ndarray, part: np.ndarray) -> np.ndarray:
    """Chỉ số query của một tập (A hoặc B): mọi query đã chấm + cùng tỷ lệ query chắc chắn trượt."""
    scored = np.flatnonzero(part & reachable & (hits[0] >= 0))
    missed = np.flatnonzero(part & ~reachable)
    share = len(scored) / max(1, int((part & reachable).sum()))
    if share < 1:
        missed = np.random.default_rng(SAMPLE_SEED).choice(missed, size=round(share * len(missed)), replace=False)
    return np.sort(np.concatenate([scored, missed]))


def line(name: str, hit: np.ndarray, base: np.ndarray, groups: np.ndarray, weight: np.ndarray, b: np.ndarray, b0: np.ndarray) -> str:
    da, db = paired_bootstrap(hit, base, groups=groups), paired_bootstrap(b, b0)
    return (f"| {name} | {hit.mean():.4f} | {da.diff:+.4f} [{da.ci_low:+.4f}–{da.ci_high:+.4f}] | "
            f"{np.average(hit, weights=weight):.3f} | {b.mean():.3f} | {db.diff:+.3f} [{db.ci_low:+.3f}–{db.ci_high:+.3f}] |")


def build_report(candidates: dict, answers: dict, scores: dict[str, list[float]]) -> str:
    hits = hit_matrix(candidates, answers, scores)
    is_b = answers["fold"] < 0
    ia, ib = (unbiased_subset(hits, answers["reachable"], part) for part in (~is_b, is_b))
    a, b = hits[:, ia], hits[:, ib]
    groups, weight, fold = answers["groups"][ia], answers["weight"][ia], answers["fold"][ia]
    lines = [f"A: {len(ia)}/{(~is_b).sum()} query, B: {len(ib)}/{is_b.sum()} query", "",
             "| Cách xếp | A | Chênh trên A [CI 95%] | A theo lượt gán | B | Chênh trên B [CI 95%] |", "|---|---|---|---|---|---|"]
    lines += [line(r.name, a[i], a[0], groups, weight, b[i], b[0]) for i, r in enumerate(RULES)]
    folds = [np.flatnonzero(fold == f) for f in np.unique(fold)]
    for scheme, w in (("trung bình đều", np.ones(len(ia))), ("theo lượt gán", weight)):
        nested, _ = nested_select(a, folds, w)
        best = int(np.argmax(a @ w))
        lines.append(line(f"**chọn lồng nhau, {scheme}** (toàn A chọn: {RULES[best].name})", nested, a[0], groups, weight, b[best], b[0]))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Đánh giá reranker")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--scores", type=Path, nargs="+", required=True)
    args = parser.parse_args()
    folder = Path(load_config(args.config)["data"]["out_dir"]) / "exp_rerank"
    candidates, answers = (dict(np.load(folder / f"{n}.npz")) for n in ("candidates", "answers"))
    report = build_report(candidates, answers, read_scores(args.scores))
    (folder / "results.md").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
