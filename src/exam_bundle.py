"""Gói thi: mọi thứ cần cho ngày thi ngoài context mới, để không phải băm và encode lại gói A.

Input khi đóng gói: config context_ab, embedding đã cache, <out_dir>/final/dual_s*.pt.
Output: <out_dir>/exam_bundle/{memes.npy, history.npy, history_meme_idx.npy, dual_s*.pt, manifest.json}.
Lịch sử là phần A đã lọc rò rỉ với B, đúng dữ liệu đã train và nghiệm thu mô hình cuối.
Manifest ghi SHA-256 từng file: gói tải lên Kaggle bị hỏng hoặc lẫn phiên bản thì dừng ngay.
Chạy: python -m src.exam_bundle --config configs/context_ab.yaml
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

from src.baselines import FoldData, centroid_scores, popularity_scores
from src.data_io import sha256_file
from src.dual_encoder import DualEncoder, DualEncoderConfig
from src.rank import FusionWeights, fuse
from src.validate_submission import library_by_filename

BUNDLE_DIR_NAME = "exam_bundle"
MANIFEST = "manifest.json"
ARRAYS = {"memes": "memes.npy", "train_contexts": "history.npy", "train_meme_idx": "history_meme_idx.npy"}


class BundleError(RuntimeError):
    """Gói thi thiếu file, hỏng hoặc không nhất quán."""


@dataclass(frozen=True)
class Bundle:
    history: FoldData  # val_contexts rỗng; score_bundle thay bằng context thi
    models: tuple[DualEncoder, ...]
    fusion: FusionWeights
    filenames: tuple[str, ...]  # tên file nộp của từng meme, cùng thứ tự với history.memes
    sha_by_name: Mapping[str, str]
    encoder_fingerprint: str


def _load_model(path: Path) -> tuple[DualEncoder, dict]:
    saved = torch.load(path, map_location="cpu", weights_only=True)
    model = DualEncoder(saved["dim"], DualEncoderConfig(**saved["config"]))
    model.load_state_dict(saved["state"])
    return model.eval(), saved["fusion"]


def save_bundle(out: Path, *, history: FoldData, filenames: Sequence[str], shas: Sequence[str],
                sha_by_name: Mapping[str, str], encoder_fingerprint: str, weight_paths: Sequence[Path]) -> Path:
    fusions = [_load_model(path)[1] for path in weight_paths]
    if not fusions or any(f != fusions[0] for f in fusions):
        raise BundleError(f"các seed phải có cùng trọng số gộp, đang có {fusions}")
    if not len(filenames) == len(shas) == len(set(shas)) == history.n_memes:
        raise BundleError("số tên file, SHA và embedding meme không khớp, hoặc có SHA trùng")
    out.mkdir(parents=True, exist_ok=True)
    for field, name in ARRAYS.items():
        np.save(out / name, getattr(history, field))
    for path in weight_paths:
        shutil.copyfile(path, out / path.name)
    names = [*ARRAYS.values(), *(p.name for p in weight_paths)]
    manifest = {"encoder": encoder_fingerprint, "fusion": fusions[0], "weights": [p.name for p in weight_paths],
                "n_history": len(history.train_meme_idx), "filenames": list(filenames), "sha_by_name": dict(sha_by_name),
                "files_sha256": {name: sha256_file(out / name) for name in names}}
    (out / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return out


def load_bundle(path: str | Path) -> Bundle:
    path = Path(path)
    if not (path / MANIFEST).is_file():
        raise BundleError(f"không thấy {path / MANIFEST}: chạy `python -m src.exam_bundle --config ...` trước")
    manifest = json.loads((path / MANIFEST).read_text(encoding="utf-8"))
    for name, sha in manifest["files_sha256"].items():
        if not (path / name).is_file() or sha256_file(path / name) != sha:
            raise BundleError(f"{path / name} bị thiếu hoặc khác với lúc đóng gói")
    arrays = {field: np.load(path / name) for field, name in ARRAYS.items()}
    empty = np.zeros((0, arrays["memes"].shape[1]), dtype=np.float32)
    fusion = manifest["fusion"]
    return Bundle(FoldData(val_contexts=empty, **arrays), tuple(_load_model(path / n)[0] for n in manifest["weights"]),
                  FusionWeights(fusion["base"], fusion["extras"]), tuple(manifest["filenames"]),
                  manifest["sha_by_name"], manifest["encoder"])


def score_bundle(bundle: Bundle, contexts: np.ndarray) -> np.ndarray:
    """z(trung bình điểm các seed) + tổng trọng số × z(nguồn phụ), ma trận (số context, số meme)."""
    fold = dataclasses.replace(bundle.history, val_contexts=contexts)
    x, memes = torch.as_tensor(contexts), torch.as_tensor(fold.memes)
    with torch.no_grad():
        dual = np.mean([model.score(x, memes).numpy() for model in bundle.models], axis=0)
    return fuse({"dual_encoder": dual, "popularity": popularity_scores(fold), "centroid": centroid_scores(fold)},
                bundle.fusion)


def build_bundle(config_path: str | Path, out: Path | None = None) -> Path:
    from src.ab_experiment import load_ab
    from src.encode import prepare
    from src.encoders import build_encoder

    data, table = load_ab(config_path), prepare(config_path).table
    if tuple(e.sha for e in table.entries) != data.meme_shas:
        raise BundleError("thứ tự meme của bảng và của embedding không khớp")
    out_dir = Path(data.cfg["data"]["out_dir"])
    sha_by_name = library_by_filename(table.sha_by_path)
    return save_bundle(
        out or out_dir / BUNDLE_DIR_NAME, history=data.final_data(), shas=data.meme_shas, sha_by_name=sha_by_name,
        filenames=[Path(e.filename).name for e in table.entries],
        encoder_fingerprint=build_encoder(data.cfg["encoder"]).fingerprint,
        weight_paths=[out_dir / "final" / f"dual_s{seed}.pt" for seed in data.cfg["dual_encoder"]["seeds"]])


def main() -> None:
    parser = argparse.ArgumentParser(description="Đóng gói mô hình cuối cho ngày thi")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    out = build_bundle(args.config, args.out)
    size = sum(f.stat().st_size for f in out.iterdir()) / 2**20
    print(f"Đã đóng gói vào {out} ({size:.0f} MB)")


if __name__ == "__main__":
    main()
