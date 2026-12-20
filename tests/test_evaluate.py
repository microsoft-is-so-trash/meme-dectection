"""Test tích hợp cho src/evaluate.py: CV theo thread cho 4 baseline trên data giả nhỏ."""

import json
from pathlib import Path

import numpy as np
import yaml

from src.evaluate import run_cv
from src.fake_data import FakeSpec, generate

ROOT = Path(__file__).resolve().parents[1]


def _config(tmp_path: Path) -> Path:
    data_root = tmp_path / "fake"
    generate(data_root, FakeSpec(n_memes=40, n_threads=80, n_test=5, n_duplicates=3, seed=6))
    cfg = yaml.safe_load((ROOT / "configs" / "fake.yaml").read_text(encoding="utf-8"))
    cfg["data"] = {"adapter": "fake", "root": str(data_root), "out_dir": str(tmp_path / "out")}
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return path


def test_run_cv_reports_all_methods_and_writes_files(tmp_path: Path) -> None:
    report = run_cv(_config(tmp_path))

    assert set(report.methods) == {"popularity", "zero_shot", "centroid", "knn", "dual_encoder", "fusion"}
    assert report.fusion_weights is not None and report.fusion_weights.base == "dual_encoder"
    assert len(report.dual_best_epochs) == 5 and len(report.fusion_chosen) == 5
    for result in report.methods.values():
        assert result.hits.shape == (report.n_occurrences,)
        assert 0.0 <= result.ci_low <= result.recall <= result.ci_high <= 1.0
    assert report.methods["popularity"].vs_popularity.diff == 0.0

    out = tmp_path / "out" / "eval"
    data = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert data["n_folds"] == 5 and "knn" in data["methods"]
    assert "DATA GIẢ" in (out / "results.md").read_text(encoding="utf-8")


def test_every_occurrence_is_validated_exactly_once(tmp_path: Path) -> None:
    from src.evaluate import default_methods
    from src.encode import prepare

    cfg_path = _config(tmp_path)
    report = run_cv(cfg_path, methods=default_methods(prepare(cfg_path).cfg, include_trained=False))
    assert "dual_encoder" not in report.methods
    assert report.fusion_weights.base == "zero_shot"
    counts = np.zeros(report.n_occurrences, dtype=int)
    for fold in report.folds:
        counts[fold.val_idx] += 1
    assert (counts == 1).all()
