"""Cache embedding ra file .npy để mỗi input chỉ encode một lần (quan trọng trên Kaggle: hạn mức GPU).

Input: encoder, danh sách EncoderInput, vai trò, thư mục cache. Output: ma trận embedding.
Vì sao khoá cache = băm(fingerprint encoder, vai trò, text, SHA ảnh): đổi model/cấu hình hoặc
dữ liệu thì tự encode lại; đổi tên file ảnh (cùng nội dung) thì vẫn dùng lại được.
Mỗi mục cache có file .json đi kèm ghi lại encoder và số dòng để kiểm tra khi vấn đáp.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.encoders import Encoder, Role
from src.inputs import EncoderInput


def cache_key(encoder: Encoder, inputs: Sequence[EncoderInput], role: Role) -> str:
    payload = json.dumps(
        {"encoder": encoder.fingerprint, "role": role,
         "inputs": [[item.text, list(item.image_keys)] for item in inputs]},
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def encode_with_cache(encoder: Encoder, inputs: Sequence[EncoderInput], role: Role, cache_dir: Path) -> np.ndarray:
    """Đọc từ cache nếu có và đúng kích thước; không thì encode rồi ghi .npy + .json."""
    cache_dir = Path(cache_dir)
    key = cache_key(encoder, inputs, role)
    npy_path, meta_path = cache_dir / f"{role}_{key}.npy", cache_dir / f"{role}_{key}.json"
    if npy_path.is_file():
        cached = np.load(npy_path)
        if cached.shape == (len(inputs), encoder.dim):
            return cached
    vectors = np.asarray(encoder.encode(inputs, role), dtype=np.float32)
    if vectors.shape != (len(inputs), encoder.dim):
        raise ValueError(f"encoder trả về shape {vectors.shape}, cần {(len(inputs), encoder.dim)}")
    cache_dir.mkdir(parents=True, exist_ok=True)
    np.save(npy_path, vectors)
    meta = {"encoder": encoder.fingerprint, "role": role, "n": len(inputs), "dim": encoder.dim,
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return vectors
