"""Test đường ngày thi: gói thi 3 seed → predict_exam → file nộp hợp lệ, đúng công thức gộp của mô hình cuối."""

import csv
import dataclasses
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pytest
import torch
import yaml

from src.baselines import FoldData, centroid_scores, popularity_scores
from src.dual_encoder import DualEncoder, DualEncoderConfig
from src.encoders import HashingEncoder
from src.exam_bundle import BundleError, load_bundle, save_bundle, score_bundle
from src.predict import ArtifactError, predict_exam
from src.rank import zscore_rows
from src.submission import read_submission, target_hits

ROOT = Path(__file__).resolve().parents[1]
DIM, N_MEMES, N_HISTORY, K = 64, 40, 150, 20
FUSION = {"base": "dual_encoder", "extras": {"popularity": 2.0, "centroid": 2.0}}


def _unit(rng, n: int) -> np.ndarray:
    x = rng.standard_normal((n, DIM)).astype(np.float32)
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def _weights(folder: Path, fusion: dict = FUSION, seeds: int = 3) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for seed in range(seeds):
        torch.manual_seed(seed)
        cfg = DualEncoderConfig(rank=8, seed=seed)
        model = DualEncoder(DIM, cfg)
        torch.nn.init.normal_(model.context_tower.up.weight, std=0.1)
        path = folder / f"dual_s{seed}.pt"
        torch.save({"state": model.state_dict(), "config": dataclasses.asdict(cfg), "dim": DIM, "epochs": 5,
                    "fusion": fusion}, path)
        paths.append(path)
    return paths


@pytest.fixture
def setup(tmp_path: Path) -> dict:
    rng = np.random.default_rng(0)
    names = [f"meme_{i:02d}.jpg" for i in range(N_MEMES)]
    fold = FoldData(_unit(rng, N_HISTORY), rng.integers(0, N_MEMES - 5, N_HISTORY), np.zeros((0, DIM), np.float32),
                    _unit(rng, N_MEMES))
    bundle = save_bundle(tmp_path / "bundle", history=fold, filenames=names, shas=[f"sha{i}" for i in range(N_MEMES)],
                         sha_by_name={n: f"sha{i}" for i, n in enumerate(names)},
                         encoder_fingerprint=HashingEncoder(DIM).fingerprint, weight_paths=_weights(tmp_path / "w"))
    cfg = yaml.safe_load((ROOT / "configs" / "fake.yaml").read_text(encoding="utf-8"))
    cfg["encoder"]["dim"] = DIM
    cfg["data"]["out_dir"] = str(tmp_path / "out")
    config = tmp_path / "cfg.yaml"
    config.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    test_dir = tmp_path / "de"
    test_dir.mkdir()
    rows = [{"context_id": f"c{i}", "root_text": f"bài đăng số {i}", "root_image": []} for i in range(7)]
    (test_dir / "contexts.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return {"bundle": bundle, "config": config, "test_dir": test_dir, "fold": fold, "names": names, "tmp": tmp_path}


def _run(s: dict, **kwargs):
    return predict_exam(s["config"], s["test_dir"], bundle_dir=s["bundle"], out_dir=s["tmp"] / "nop", **kwargs)


def test_exam_run_writes_valid_model_and_fallback_files(setup: dict) -> None:
    result = _run(setup)
    assert result.report.ok, result.report.errors
    rankings = read_submission(result.zip_path)
    assert list(rankings) == [f"c{i}" for i in range(7)]
    assert all(len(set(files)) == K for files in rankings.values())
    fallback = read_submission(result.fallback_path)
    counts = np.bincount(setup["fold"].train_meme_idx, minlength=N_MEMES)
    expected = tuple(setup["names"][i] for i in np.argsort(-counts, kind="stable")[:K])
    assert set(fallback.values()) == {expected}


def test_scores_are_z_of_seed_mean_plus_weighted_sources(setup: dict) -> None:
    contexts = _unit(np.random.default_rng(1), 6)
    bundle = load_bundle(setup["bundle"])
    fold = dataclasses.replace(setup["fold"], val_contexts=contexts)
    duals = []
    for seed in range(3):
        saved = torch.load(setup["tmp"] / "w" / f"dual_s{seed}.pt", weights_only=True)
        model = DualEncoder(DIM, DualEncoderConfig(**saved["config"]))
        model.load_state_dict(saved["state"])
        with torch.no_grad():
            duals.append(model.score(torch.as_tensor(contexts), torch.as_tensor(fold.memes)).numpy())
    expected = (zscore_rows(np.mean(duals, axis=0)) + 2 * zscore_rows(popularity_scores(fold))
                + 2 * zscore_rows(centroid_scores(fold)))
    np.testing.assert_allclose(score_bundle(bundle, contexts), expected, atol=1e-4)


def test_popularity_only_works_with_missing_images(setup: dict) -> None:
    row = {"context_id": "c9", "root_text": "x", "root_image": ["media/khong_co.jpg"]}
    (setup["test_dir"] / "contexts.jsonl").write_text(json.dumps(row), encoding="utf-8")
    assert _run(setup, popularity_only=True).report.ok
    with pytest.raises(ArtifactError, match="khong_co.jpg"):
        _run(setup)
    assert _run(setup, allow_missing_images=True).report.ok


def test_refuses_bundle_from_another_encoder(setup: dict) -> None:
    cfg = yaml.safe_load(setup["config"].read_text(encoding="utf-8"))
    cfg["encoder"]["seed"] = 9
    setup["config"].write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ArtifactError, match="encoder"):
        _run(setup)


def test_refuses_corrupted_bundle(setup: dict) -> None:
    with (setup["bundle"] / "dual_s1.pt").open("ab") as handle:
        handle.write(b"hong")
    with pytest.raises(BundleError, match="dual_s1.pt"):
        load_bundle(setup["bundle"])


def test_refuses_seeds_with_different_fusion(setup: dict, tmp_path: Path) -> None:
    good = _weights(tmp_path / "w2")
    other = _weights(tmp_path / "w3", fusion={"base": "dual_encoder", "extras": {"popularity": 1.0}}, seeds=1)
    with pytest.raises(BundleError, match="trọng số gộp"):
        save_bundle(tmp_path / "b2", history=setup["fold"], filenames=setup["names"],
                    shas=[f"sha{i}" for i in range(N_MEMES)], sha_by_name={}, encoder_fingerprint="x",
                    weight_paths=[good[0], other[0]])


def test_qwen_without_gpu_and_cache_fails_before_loading_model(setup: dict, monkeypatch) -> None:
    monkeypatch.setattr("src.predict.needs_gpu", lambda encoder: True)
    monkeypatch.setattr("torch.cuda.is_available", lambda: False)
    with pytest.raises(ArtifactError, match="GPU"):
        _run(setup)
    assert (setup["tmp"] / "nop" / "du_phong_popularity" / "submission.zip").is_file()


def test_failed_run_leaves_no_stale_model_file(setup: dict) -> None:
    old = _run(setup).zip_path
    row = {"context_id": "c9", "root_text": "x", "root_image": ["media/khong_co.jpg"]}
    (setup["test_dir"] / "contexts.jsonl").write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(ArtifactError):
        _run(setup)
    assert not old.exists()


def test_target_hits_compares_by_sha(tmp_path: Path) -> None:
    text = io.StringIO()
    csv.writer(text).writerows([("context_id", "rank", "meme_filename"), ("q1", 1, "ban_sao.jpg"), ("q2", 1, "m2.jpg")])
    with zipfile.ZipFile(tmp_path / "s.zip", "w") as zf:
        zf.writestr("submission.csv", text.getvalue())
    sha_by_name = {"m1.jpg": "A", "ban_sao.jpg": "A", "m2.jpg": "B"}
    hits = target_hits(read_submission(tmp_path / "s.zip"), {"q1": {"m1.jpg"}, "q2": {"m1.jpg"}}, sha_by_name)
    assert hits == {"q1": True, "q2": False}
