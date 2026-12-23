"""Test bản dự đoán riêng có luật cùng bài gốc: tách biệt với predict.py, tắt luật thì ra đúng mô hình gốc."""

import ast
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

from src.baselines import FoldData
from src.data_io import ImageHasher
from src.dual_encoder import DualEncoder, DualEncoderConfig
from src.encoders import HashingEncoder
from src.predict_same_root import SameRootPredictError, load_bundle, read_contexts, run, save_bundle
from src.same_root import SameRootIndex
from src.schema import Context

ROOT = Path(__file__).resolve().parents[1]
DIM, N_MEMES, K = 64, 40, 20
RARE = 39  # meme không có trong lịch sử train, chỉ xuất hiện dưới "bài chung"


def _unit(rng, n: int) -> np.ndarray:
    x = rng.standard_normal((n, DIM)).astype(np.float32)
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def _weights(folder: Path) -> list[Path]:
    folder.mkdir()
    fusion, paths = {"base": "dual_encoder", "extras": {"popularity": 2.0, "centroid": 2.0}}, []
    for seed in range(3):
        cfg = DualEncoderConfig(rank=8, seed=seed)
        paths.append(folder / f"dual_s{seed}.pt")
        torch.save({"state": DualEncoder(DIM, cfg).state_dict(), "config": dataclasses.asdict(cfg), "dim": DIM,
                    "fusion": fusion}, paths[-1])
    return paths


@pytest.fixture
def setup(tmp_path: Path) -> dict:
    rng, names = np.random.default_rng(0), [f"meme_{i:02d}.jpg" for i in range(N_MEMES)]
    history = FoldData(_unit(rng, 150), rng.integers(0, 30, 150), np.zeros((0, DIM), np.float32), _unit(rng, N_MEMES))
    used = [Context("a", None, "bài chung", (), "parent cũ"), Context("b", None, "bài khác", (), "x")]
    index = SameRootIndex.build(used, [RARE, 38], ImageHasher(tmp_path))
    bundle = save_bundle(tmp_path / "bundle", history=history, index=index, filenames=names,
                         sha_by_name={n: f"sha{i}" for i, n in enumerate(names)},
                         encoder_fingerprint=HashingEncoder(DIM).fingerprint, weight_paths=_weights(tmp_path / "w"))
    cfg = yaml.safe_load((ROOT / "configs" / "fake.yaml").read_text(encoding="utf-8"))
    cfg["encoder"]["dim"], cfg["data"]["out_dir"] = DIM, str(tmp_path / "out")
    config = tmp_path / "cfg.yaml"
    config.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return {"bundle": bundle, "config": config, "tmp": tmp_path, "names": names}


def _exam(s: dict, rows: list[dict]) -> Path:
    folder = s["tmp"] / "de"
    folder.mkdir(exist_ok=True)
    (folder / "contexts.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return folder


def _run(s: dict, rows: list[dict], **kwargs):
    return run(s["config"], _exam(s, rows), bundle_dir=s["bundle"], out_dir=s["tmp"] / "nop", **kwargs)


def _read(path: Path) -> dict[str, list[str]]:
    with zipfile.ZipFile(path) as zf:
        rows = csv.DictReader(io.StringIO(zf.read("submission.csv").decode("utf-8")))
        out: dict[str, list[str]] = {}
        for row in rows:
            out.setdefault(row["context_id"], []).append(row["meme_filename"])
    return out


ROWS = [{"context_id": "chung", "root_text": "Bài  chung", "parent_text": "parent mới"},
        {"context_id": "trung", "root_text": "bài chung", "parent_text": "parent cũ"},
        {"context_id": "la", "root_text": "bài chưa thấy", "parent_text": "y"}]


def test_rule_puts_meme_of_same_root_first_and_leaves_others_unchanged(setup: dict) -> None:
    on, off = _run(setup, ROWS), _read(_run(setup, ROWS, slots=0).zip_path)
    on_rows = _read(_run(setup, ROWS).zip_path)
    rare = setup["names"][RARE]
    assert on_rows["chung"][0] == rare and rare not in off["chung"]
    assert on_rows["la"] == off["la"]
    assert (on.n_matched, on.n_changed, on.n_same_context) == (1, 1, 1)


def test_identical_context_does_not_look_up_the_old_answer(setup: dict) -> None:
    on, off = _read(_run(setup, ROWS).zip_path), _read(_run(setup, ROWS, slots=0).zip_path)
    assert on["trung"] == off["trung"]


def test_every_context_has_k_distinct_memes(setup: dict) -> None:
    assert all(len(files) == len(set(files)) == K for files in _read(_run(setup, ROWS).zip_path).values())


def test_bundle_keeps_usage_index_and_detects_corruption(setup: dict) -> None:
    index = load_bundle(setup["bundle"]).index
    assert sorted(m for rows in index.usages.values() for _, m in rows) == [38, RARE]
    with (setup["bundle"] / "usages.json").open("a") as handle:
        handle.write(" ")
    with pytest.raises(SameRootPredictError, match="usages.json"):
        load_bundle(setup["bundle"])


def test_missing_image_stops_but_fallback_exists(setup: dict) -> None:
    rows = [{"context_id": "c", "root_text": "x", "root_image": "media/khong_co.jpg"}]
    old = _run(setup, ROWS).zip_path
    with pytest.raises(SameRootPredictError, match="khong_co.jpg"):
        _run(setup, rows)
    assert not old.exists() and (setup["tmp"] / "nop" / "du_phong_popularity" / "submission.zip").is_file()
    assert _run(setup, rows, allow_missing_images=True).zip_path.is_file()


def test_reads_nested_format_and_reports_unknown_format(setup: dict) -> None:
    nested = {"query_id": "q", "context": {"root": "r", "root_images": ["a.jpg"], "parent": None, "parent_images": []}}
    _, contexts = read_contexts(_exam(setup, [nested]))
    assert contexts == (Context("q", None, "r", ("a.jpg",), "", ()),)
    with pytest.raises(SameRootPredictError, match="noi_dung"):
        read_contexts(_exam(setup, [{"context_id": "c", "noi_dung": "?"}]))


def test_rejects_repeated_context_id(setup: dict) -> None:
    with pytest.raises(SameRootPredictError, match="trùng"):
        read_contexts(_exam(setup, [ROWS[0], ROWS[0]]))


def test_module_does_not_import_the_original_exam_pipeline() -> None:
    tree = ast.parse((ROOT / "src" / "predict_same_root.py").read_text(encoding="utf-8"))
    imported = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    imported |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    assert not imported & {"src.predict", "src.exam_bundle", "src.exam_input", "src.train_final"}
