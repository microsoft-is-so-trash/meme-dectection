"""Test end-to-end trên data giả nhỏ: evaluate → train_final → predict → submission.zip hợp lệ."""

import zipfile
from pathlib import Path

import pytest
import yaml

from src.evaluate import run_cv
from src.fake_data import FakeSpec, generate
from src.predict import ArtifactError, predict
from src.train_final import train_final

ROOT = Path(__file__).resolve().parents[1]
N_TEST = 12


def _config(tmp_path: Path, **encoder_overrides) -> Path:
    data_root = tmp_path / "fake"
    if not data_root.exists():
        generate(data_root, FakeSpec(n_memes=40, n_threads=80, n_test=N_TEST, n_duplicates=4, seed=8))
    cfg = yaml.safe_load((ROOT / "configs" / "fake.yaml").read_text(encoding="utf-8"))
    cfg["data"] = {"adapter": "fake", "root": str(data_root), "out_dir": str(tmp_path / "out")}
    cfg["dual_encoder"]["max_epochs"] = 5
    cfg["encoder"].update(encoder_overrides)
    path = tmp_path / f"cfg_{len(encoder_overrides)}.yaml"
    path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return path


def test_full_pipeline_produces_valid_submission(tmp_path: Path) -> None:
    cfg = _config(tmp_path)
    run_cv(cfg)
    artifact_dir = train_final(cfg)
    assert (artifact_dir / "model.pt").is_file()
    assert (artifact_dir / "manifest.json").is_file()

    result = predict(cfg, answers=tmp_path / "fake" / "test_answers.jsonl")

    assert result.report.ok, result.report.errors
    with zipfile.ZipFile(result.zip_path) as zf:
        lines = zf.read("submission.csv").decode("utf-8").strip().splitlines()
    assert lines[0] == "context_id,rank,meme_filename"
    assert len(lines) == 1 + 20 * N_TEST
    assert result.recall is not None and 0.0 <= result.recall <= 1.0


def test_train_final_requires_cv_results(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="src.evaluate"):
        train_final(_config(tmp_path))


def test_predict_refuses_artifacts_from_another_encoder(tmp_path: Path) -> None:
    cfg = _config(tmp_path)
    run_cv(cfg)
    train_final(cfg)
    with pytest.raises(ArtifactError, match="encoder"):
        predict(_config(tmp_path, dim=128))
