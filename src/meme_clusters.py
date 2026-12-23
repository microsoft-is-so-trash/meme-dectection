"""Gom các bản gần trùng của cùng một ảnh meme (nén lại, đổi kích thước) thành cụm, chỉ dùng ảnh.

Input: đường dẫn ảnh meme. Output: số cụm của từng meme (0..C-1).
Vì sao dHash 256 bit, ngưỡng 10: xem bằng mắt 50 cặp ở 8-10 bit đều cùng ảnh gốc, từ 11 bit bắt đầu có cặp khác chữ.
Các cặp gần nhau được nối bắc cầu.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

HASH_SIDE = 16
MAX_DISTANCE = 10
CHUNK = 1000


def dhash(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        gray = np.asarray(image.convert("L").resize((HASH_SIDE + 1, HASH_SIDE), Image.LANCZOS)).astype(int)
    return (gray[:, 1:] > gray[:, :-1]).ravel()


def cluster_hashes(hashes: np.ndarray, max_distance: int = MAX_DISTANCE) -> np.ndarray:
    signs = 2 * hashes.astype(np.float32) - 1
    rows, cols = [], []
    for start in range(0, len(signs), CHUNK):
        distance = (signs.shape[1] - signs[start:start + CHUNK] @ signs.T) / 2
        r, c = np.nonzero(distance <= max_distance)
        rows.append(r + start)
        cols.append(c)
    r, c = np.concatenate(rows), np.concatenate(cols)
    return connected_components(csr_matrix((np.ones(len(r), bool), (r, c)), shape=(len(signs),) * 2), directed=False)[1]


def cluster_images(paths: Sequence[Path]) -> np.ndarray:
    return cluster_hashes(np.array([dhash(p) for p in paths]))
