"""Chấm baseline (B1 popularity, B2 zero-shot, B3 centroid, B4 kNN) trên 200 query B của gói A/B chính thức.

Input: config (mặc định configs/context_ab_cpu.yaml, encoder hashing chạy CPU). Output: bảng markdown
Hit@20 / Recall@20 / MRR@20 kèm CI 95%, in ra màn hình và ghi vào <out_dir>/baselines_context_ab.md.
Vì sao hai chế độ lọc: 'context' bỏ occurrence A có context trùng query (rò rỉ trực tiếp);
'thread' bỏ thêm mọi occurrence cùng bài gốc (root) với query, gần với test ẩn là context mới hơn.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.adapters.context_ab import _context_key, load_with_queries  # noqa: E402
from src.baselines import BASELINES, FoldData, top_k_indices  # noqa: E402
from src.config import load_config  # noqa: E402
from src.data_io import ImageHasher, build_meme_table, thread_key  # noqa: E402
from src.embedding_cache import encode_with_cache  # noqa: E402
from src.encoders import build_encoder  # noqa: E402
from src.inputs import context_input, meme_inputs, ocr_by_sha  # noqa: E402
from src.metrics import summarize_multi  # noqa: E402

K = 20


def _train_mask(ds, hasher, mode: str) -> np.ndarray:
    query_ctx = {_context_key(q) for q in ds.test_contexts}
    query_threads = {thread_key(q, hasher) for q in ds.test_contexts}
    keep = []
    for occ in ds.occurrences:
        leak = _context_key(occ.context) in query_ctx
        if mode == "thread":
            leak = leak or thread_key(occ.context, hasher) in query_threads
        keep.append(not leak)
    return np.array(keep)


def run(config_path: str) -> str:
    cfg = load_config(config_path)
    root = Path(cfg["data"]["root"])
    ds, qs = load_with_queries(root)
    hasher = ImageHasher(ds.media_root)
    table = build_meme_table(ds, hasher)
    sha_index = {e.sha: i for i, e in enumerate(table.entries)}
    cache = Path(cfg["data"]["out_dir"]) / "emb_cache"
    encoder = build_encoder(cfg["encoder"])

    t0 = time.perf_counter()
    memes = encode_with_cache(encoder, meme_inputs(table, ds.media_root, ocr_by_sha(ds, table)), "document", cache)
    ctx = lambda items: [context_input(c, ds.media_root, hasher) for c in items]  # noqa: E731
    train_all = encode_with_cache(encoder, ctx(o.context for o in ds.occurrences), "query", cache)
    queries = encode_with_cache(encoder, ctx(ds.test_contexts), "query", cache)
    encode_s = time.perf_counter() - t0

    meme_idx_all = np.array([sha_index[table.sha_of(o.meme_image)] for o in ds.occurrences])
    qids = [c.context_id for c in ds.test_contexts]
    truth = {q: {table.sha_of(m) for m in qs.target_memes[q]} for q in qids}
    shas = [e.sha for e in table.entries]

    lines = [f"Encoder: `{encoder.fingerprint}` · thư viện {len(shas)} meme · {len(qids)} query · "
             f"encode {encode_s:.0f} giây", "",
             "| Lọc train | Số occurrence train | Baseline | Hit@20 [CI 95%] | Recall@20 [CI 95%] | MRR@20 [CI 95%] |",
             "|---|---|---|---|---|---|"]
    for mode in ("context", "thread"):
        mask = _train_mask(ds, hasher, mode)
        fold = FoldData(train_all[mask], meme_idx_all[mask], queries, memes)
        for name, scorer in BASELINES.items():
            top = top_k_indices(scorer(fold), K)
            preds = {q: [shas[j] for j in row] for q, row in zip(qids, top)}
            s = summarize_multi(preds, truth, k=K)
            cells = [f"{m.mean:.3f} [{m.ci_low:.3f}–{m.ci_high:.3f}]" for m in s.values()]
            lines.append(f"| {mode} | {int(mask.sum())} | {name} | " + " | ".join(cells) + " |")
    report = "\n".join(lines)
    out = Path(cfg["data"]["out_dir"]) / "baselines_context_ab.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Chấm baseline trên 200 query B")
    parser.add_argument("--config", default="configs/context_ab_cpu.yaml")
    print(run(parser.parse_args().config))


if __name__ == "__main__":
    main()
