"""Train mô hình cuối trên TOÀN BỘ dữ liệu train và lưu artifact để predict (ngày thi) dùng lại.

Input: config + kết quả CV ở <out_dir>/eval/results.json (phải chạy src.evaluate trước).
Output: <out_dir>/model/{model.pt, fusion.json, manifest.json}.
Vì sao cần CV trước: số epoch (trung vị epoch tốt nhất các fold) và trọng số fusion đều được chọn
bằng CV; mô hình cuối train lại trên toàn bộ dữ liệu với đúng các lựa chọn đó, không tune thêm.
manifest ghi encoder, số meme, băm danh sách SHA và config để predict kiểm tra khớp (tái lập).
Chạy: python -m src.train_final --config configs/fake.yaml
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

from src.data_io import thread_keys
from src.dual_encoder import DualEncoderConfig, train_dual_encoder
from src.encode import encode_prepared, prepare

MODEL_DIR_NAME = "model"


def shas_digest(shas) -> str:
    return hashlib.sha256("\n".join(shas).encode("utf-8")).hexdigest()


def artifact_dir(cfg) -> Path:
    return Path(cfg["data"]["out_dir"]) / MODEL_DIR_NAME


def _load_cv_results(cfg) -> dict:
    path = Path(cfg["data"]["out_dir"]) / "eval" / "results.json"
    if not path.is_file():
        raise FileNotFoundError(f"không thấy {path}: chạy `python -m src.evaluate --config ...` trước")
    return json.loads(path.read_text(encoding="utf-8"))


def train_final(config_path: str | Path) -> Path:
    prep = prepare(config_path)
    cfg = prep.cfg
    results = _load_cv_results(cfg)
    fusion = results.get("fusion_weights")
    if not fusion:
        raise ValueError("results.json không có fusion_weights; chạy lại src.evaluate với đủ phương pháp")
    emb = encode_prepared(prep)
    index_of = {sha: i for i, sha in enumerate(emb.meme_shas)}
    meme_idx = np.array([index_of[prep.table.sha_of(o.meme_image)] for o in prep.dataset.occurrences])
    out = artifact_dir(cfg)
    out.mkdir(parents=True, exist_ok=True)

    n_epochs = None
    if fusion["base"] == "dual_encoder":
        epochs = results.get("dual_best_epochs") or [1]
        n_epochs = max(1, int(round(float(np.median(epochs)))))
        de_cfg = DualEncoderConfig.from_config(cfg["dual_encoder"], seed=int(cfg["dual_encoder"]["seeds"][0]),
                                               k=int(cfg["retrieval"]["top_k"]))
        groups = np.array(thread_keys(prep.dataset, prep.hasher))
        trained = train_dual_encoder(emb.train_contexts, meme_idx, groups, emb.memes, de_cfg, fixed_epochs=n_epochs)
        torch.save({"state_dict": trained.model.state_dict(), "dim": emb.memes.shape[1],
                    "config": de_cfg.__dict__}, out / "model.pt")

    (out / "fusion.json").write_text(json.dumps(fusion, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config_file": str(config_path), "config": json.loads(json.dumps(cfg, default=dict)),
        "dataset": prep.dataset.name, "n_occurrences": len(meme_idx), "n_memes": len(emb.meme_shas),
        "meme_shas_digest": shas_digest(emb.meme_shas), "encoder": emb.encoder_fingerprint,
        "dual_encoder_epochs": n_epochs, "fusion": fusion, "warning": results.get("warning", ""),
        "cv_recall": {name: m["recall"] for name, m in results["methods"].items()},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Train mô hình cuối trên toàn bộ dữ liệu train")
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    print(f"Đã lưu artifact vào {train_final(args.config)}")


if __name__ == "__main__":
    main()
