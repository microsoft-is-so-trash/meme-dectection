"""Diễn tập bản riêng src/predict_same_root.py trên 200 query B: tắt luật 86, bật luật 88 câu trúng.

Input: gói thi riêng + dữ liệu diễn tập (scripts/make_kaggle_same_root.py tạo ra). Output: số câu trúng chấm lại từ
submission.zip, độ giống của embedding so với lần encode đã nghiệm thu; sai lệch quá mức thì mã thoát 1.
Trên máy dùng embedding có sẵn nên phải khớp tuyệt đối. Trên Kaggle encode lại bằng GPU: thêm --tolerance.
Chỉ để kiểm tra code và môi trường, không dùng để chọn cấu hình.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.predict_same_root import MAX_SLOTS, load_bundle, run  # noqa: E402

BASE = Path("outputs/context_ab")
EXPECTED = {0: 86, MAX_SLOTS: 88}
MIN_COSINE = 0.99


def min_cosine(cache_dir: Path, reference: np.ndarray) -> float:
    """Embedding vừa dùng so với embedding tham chiếu; lấy context lệch nhiều nhất."""
    same_shape = [x for x in map(np.load, sorted(cache_dir.glob("query_*.npy"))) if x.shape == reference.shape]
    return max((float((x * reference).sum(axis=1).min()) for x in same_shape), default=-1.0)


def main() -> int:
    parser = argparse.ArgumentParser(description="Diễn tập bản có luật cùng bài gốc trên gói B")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--bundle", type=Path, default=BASE / "same_root_bundle")
    parser.add_argument("--b-dir", type=Path, default=Path("data/context_B"))
    parser.add_argument("--check-dir", type=Path, default=BASE / "same_root_check_data", help="truth.json, reference.npy")
    parser.add_argument("--out", type=Path, default=BASE / "same_root_check_B")
    parser.add_argument("--cache-dir", type=Path, default=BASE / "emb_cache")
    parser.add_argument("--tolerance", type=int, default=0, help="số câu được phép lệch")
    args = parser.parse_args()
    sha = load_bundle(args.bundle).sha_by_name
    truth = {q: {sha[n] for n in names} for q, names in json.loads((args.check_dir / "truth.json").read_text()).items()}
    failed = False
    for slots, expected in EXPECTED.items():
        start = time.perf_counter()
        result = run(args.config, args.b_dir, bundle_dir=args.bundle, slots=slots, out_dir=args.out / f"slots_{slots}",
                     cache_dir=args.cache_dir)
        with zipfile.ZipFile(result.zip_path) as zf:
            rows = csv.DictReader(io.StringIO(zf.read("submission.csv").decode("utf-8")))
            hits = len({r["context_id"] for r in rows if sha[r["meme_filename"]] in truth[r["context_id"]]})
        print(f"{slots} chỗ: trúng {hits}/{len(truth)} (mốc {expected}); có bài gốc trong A {result.n_matched}, "
              f"đổi {result.n_changed}, trùng y hệt {result.n_same_context}; {time.perf_counter() - start:.0f} giây")
        failed |= abs(hits - expected) > args.tolerance
    cosine = min_cosine(args.cache_dir, np.load(args.check_dir / "reference.npy"))
    print(f"embedding giống lần nghiệm thu: cosine thấp nhất {cosine:.4f} (cần từ {MIN_COSINE})")
    failed |= cosine < MIN_COSINE
    print("DIỄN TẬP KHÔNG ĐẠT" if failed else "DIỄN TẬP ĐẠT")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
