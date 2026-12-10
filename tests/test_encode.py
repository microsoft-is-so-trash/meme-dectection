"""Test tích hợp cho src/encode.py: từ config → embedding meme, context train, context test."""

from pathlib import Path

import numpy as np
import yaml

from src.encode import encode_all
from src.fake_data import FakeSpec, generate

ROOT = Path(__file__).resolve().parents[1]


def _config(tmp_path: Path) -> Path:
    data_root = tmp_path / "fake"
    generate(data_root, FakeSpec(n_memes=30, n_threads=50, n_test=8, n_duplicates=3, seed=5))
    cfg = yaml.safe_load((ROOT / "configs" / "fake.yaml").read_text(encoding="utf-8"))
    cfg["data"] = {"adapter": "fake", "root": str(data_root), "out_dir": str(tmp_path / "out")}
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return path


def test_encode_all_shapes_and_cache_reuse(tmp_path: Path) -> None:
    cfg_path = _config(tmp_path)

    first = encode_all(cfg_path)
    assert first.memes.shape[0] == len(first.meme_shas)
    assert first.train_contexts.shape[0] == len(first.occurrence_ids)
    assert first.test_contexts.shape[0] == 8
    assert first.memes.shape[1] == first.train_contexts.shape[1]

    files = sorted((tmp_path / "out" / "emb_cache").glob("*.npy"))
    assert len(files) == 3
    mtimes = [f.stat().st_mtime_ns for f in files]
    second = encode_all(cfg_path)
    assert [f.stat().st_mtime_ns for f in files] == mtimes
    assert np.array_equal(first.memes, second.memes)
