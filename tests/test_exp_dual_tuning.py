"""Kiểm tra phần tính toán của scripts/exp_dual_tuning.py (không train)."""

import numpy as np

from scripts.exp_dual_tuning import BASE, CONFIGS, JOBS, SEEDS, hits_of, job_path


def test_each_config_changes_exactly_one_parameter():
    assert CONFIGS[BASE] == {}
    assert all(len(change) == 1 for name, change in CONFIGS.items() if name != BASE)


def test_job_files_are_unique(tmp_path):
    paths = {job_path(tmp_path, n, s, f) for n, s in JOBS for f in (*range(5), "B")}
    assert len(paths) == (len(SEEDS) + len(CONFIGS) - 1) * 6


def test_slots_rescue_a_meme_only_dual_encoder_finds():
    n = 30
    popularity = np.arange(n, 0, -1, dtype=np.float32)[None, :]
    dual = np.zeros((1, n), dtype=np.float32)
    dual[0, 29] = 0.01  # dual thích meme cuối, nhưng điểm phổ biến của nó thấp nhất
    dual[0, 0] = 0.02
    hits = hits_of(dual, {"popularity": popularity * 100, "centroid": popularity}, np.array([29]), 5)
    assert hits["dual"][0] == 1 and hits["gộp + 2 chỗ"][0] == 1
