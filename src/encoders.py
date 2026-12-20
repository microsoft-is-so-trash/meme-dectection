"""Interface encoder chung + HashingEncoder (không cần model) + hàm build_encoder theo config.

Input: danh sách EncoderInput (text + ảnh) và vai trò "query" (context) hoặc "document" (meme).
Output: ma trận float32 (N, dim), mỗi dòng chuẩn hoá L2 (input rỗng → vector 0).
Vì sao có HashingEncoder: test và chạy thử pipeline trong vài giây trên CPU, không tải model.
Nó vẫn có tín hiệu thô (từ chung → gần nhau, màu ảnh giống → gần nhau) để kiểm tra logic,
nhưng KHÔNG phải mô hình thật. Encoder thật (Qwen3-VL-Embedding-2B) nằm ở src/qwen_embedder.py.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from typing import Any, Literal, Protocol

import numpy as np
from PIL import Image

from src.inputs import EncoderInput

Role = Literal["query", "document"]
THUMB_SIZE = 8
TOKEN_PATTERN = re.compile(r"\w+", re.UNICODE)


class Encoder(Protocol):
    dim: int

    @property
    def fingerprint(self) -> str:
        """Chuỗi định danh model + cấu hình; đổi cấu hình thì cache cũ không dùng lại."""
        ...

    def encode(self, inputs: Sequence[EncoderInput], role: Role) -> np.ndarray: ...


def l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return np.divide(matrix, norms, out=np.zeros_like(matrix), where=norms > 0)


class HashingEncoder:
    """Nửa đầu vector: băm từ (feature hashing có dấu). Nửa sau: ảnh thu nhỏ 8×8 chiếu ngẫu nhiên cố định."""

    def __init__(self, dim: int = 256, seed: int = 0) -> None:
        if dim < 2 or dim % 2:
            raise ValueError(f"dim phải là số chẵn ≥ 2, nhận {dim}")
        self.dim = dim
        self.seed = seed
        self._half = dim // 2
        rng = np.random.default_rng(seed)
        self._image_proj = rng.standard_normal((THUMB_SIZE * THUMB_SIZE * 3, self._half)).astype(np.float32)

    @property
    def fingerprint(self) -> str:
        return f"hashing-v1-dim{self.dim}-seed{self.seed}"

    def _text_vector(self, text: str) -> np.ndarray:
        vec = np.zeros(self._half, dtype=np.float32)
        for token in TOKEN_PATTERN.findall(text.lower()):
            digest = hashlib.md5(f"{self.seed}:{token}".encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % self._half
            vec[index] += 1.0 if digest[4] % 2 == 0 else -1.0
        return vec

    def _image_vector(self, paths: Sequence) -> np.ndarray:
        if not paths:
            return np.zeros(self._half, dtype=np.float32)
        feats = []
        for path in paths:
            with Image.open(path) as image:
                thumb = image.convert("RGB").resize((THUMB_SIZE, THUMB_SIZE))
            feats.append(np.asarray(thumb, dtype=np.float32).reshape(-1) / 255.0)
        return np.mean(feats, axis=0) @ self._image_proj

    def encode(self, inputs: Sequence[EncoderInput], role: Role) -> np.ndarray:
        rows = []
        for item in inputs:
            text = l2_normalize(self._text_vector(item.text)[None])[0]
            image = l2_normalize(self._image_vector(item.image_paths)[None])[0]
            rows.append(np.concatenate([text, image]))
        return l2_normalize(np.asarray(rows, dtype=np.float32).reshape(len(inputs), self.dim))


def build_encoder(encoder_cfg: Mapping[str, Any]) -> Encoder:
    """Tạo encoder từ mục `encoder` của config. Model lớn chỉ import khi thật sự dùng."""
    name = encoder_cfg.get("name")
    if name == "hashing":
        return HashingEncoder(dim=int(encoder_cfg.get("dim", 256)), seed=int(encoder_cfg.get("seed", 0)))
    if name == "qwen3_vl_embedding":
        from src.qwen_embedder import QwenVLEmbedder

        return QwenVLEmbedder.from_config(encoder_cfg)
    raise ValueError(f"không có encoder '{name}'; hỗ trợ: hashing, qwen3_vl_embedding")
