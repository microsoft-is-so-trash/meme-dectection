"""Encode toàn bộ dữ liệu theo config: meme (theo SHA), context train, context test; có cache .npy.

Input: file config (configs/*.yaml). Output: Embeddings (ma trận + thứ tự id tương ứng),
cache nằm ở <data.out_dir>/emb_cache. Đây là phần lõi của notebook Kaggle 01_encode.
Vì sao trả kèm id: mọi bước sau (train, rank) ghép embedding với meme/occurrence qua id,
không dựa vào thứ tự ngầm. Chạy: python -m src.encode --config configs/fake.yaml
"""

from __future__ import annotations

import argparse
import logging
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from src.adapters import load_dataset
from src.config import load_config
from src.data_io import ImageHasher, MemeTable, build_meme_table
from src.schema import Dataset
from src.embedding_cache import encode_with_cache
from src.encoders import build_encoder
from src.inputs import context_input, meme_inputs, ocr_by_sha

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Embeddings:
    meme_shas: tuple[str, ...]
    memes: np.ndarray
    occurrence_ids: tuple[str, ...]
    train_contexts: np.ndarray
    test_context_ids: tuple[str, ...]
    test_contexts: np.ndarray
    encoder_fingerprint: str


@dataclass(frozen=True)
class Prepared:
    """Những thứ mọi bước đều cần: config, dataset, bộ băm ảnh, bảng meme theo SHA."""

    cfg: Mapping[str, Any]
    dataset: Dataset
    hasher: ImageHasher
    table: MemeTable


def prepare(config_path: str | Path) -> Prepared:
    cfg = load_config(config_path)
    dataset = load_dataset(cfg["data"]["adapter"], cfg["data"]["root"])
    hasher = ImageHasher(dataset.media_root)
    return Prepared(cfg, dataset, hasher, build_meme_table(dataset, hasher))


def encode_all(config_path: str | Path) -> Embeddings:
    return encode_prepared(prepare(config_path))


def encode_prepared(prep: Prepared) -> Embeddings:
    cfg, dataset, hasher, table = prep.cfg, prep.dataset, prep.hasher, prep.table
    encoder = build_encoder(cfg["encoder"])
    cache_dir = Path(cfg["data"]["out_dir"]) / "emb_cache"

    def contexts(items):
        return [context_input(c, dataset.media_root, hasher) for c in items]

    memes = encode_with_cache(
        encoder, meme_inputs(table, dataset.media_root, ocr_by_sha(dataset, table)), "document", cache_dir
    )
    train = encode_with_cache(encoder, contexts(o.context for o in dataset.occurrences), "query", cache_dir)
    test = encode_with_cache(encoder, contexts(dataset.test_contexts), "query", cache_dir)
    return Embeddings(
        meme_shas=tuple(e.sha for e in table.entries), memes=memes,
        occurrence_ids=tuple(o.occurrence_id for o in dataset.occurrences), train_contexts=train,
        test_context_ids=tuple(c.context_id for c in dataset.test_contexts), test_contexts=test,
        encoder_fingerprint=encoder.fingerprint,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Encode meme + context theo config")
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    emb = encode_all(args.config)
    logger.info(
        "encoder=%s | meme %s | context train %s | context test %s | %.1f giây",
        emb.encoder_fingerprint, emb.memes.shape, emb.train_contexts.shape, emb.test_contexts.shape,
        time.perf_counter() - start,
    )


if __name__ == "__main__":
    main()
