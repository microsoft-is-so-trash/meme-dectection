"""Encode lại thư viện meme kèm chữ do VLM sinh, mỗi biến thể một file, chạy trên Kaggle.

Input: config context_ab + các file JSONL của describe_memes.py. Output: <out>/<biến thể>.npz {shas, memes, encoder}.
Vì sao không encode lại context: context không đổi, dùng lại embedding đã lưu; chỉ tháp meme có input mới.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.encode import prepare  # noqa: E402
from src.encoders import build_encoder  # noqa: E402
from src.inputs import meme_inputs  # noqa: E402
from src.meme_text import VARIANTS, load_meme_texts, variant_input  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Encode meme kèm OCR/mô tả")
    parser.add_argument("--config", required=True)
    parser.add_argument("--texts", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--variants", nargs="+", default=list(VARIANTS), choices=VARIANTS)
    args = parser.parse_args()

    texts, failed = {}, 0
    for path in args.texts:
        part, bad = load_meme_texts(path)
        texts, failed = {**texts, **part}, failed + bad
    prep = prepare(args.config)
    shas = [e.sha for e in prep.table.entries]
    missing = [s for s in shas if s not in texts]
    if missing:
        raise SystemExit(f"thiếu chữ của {len(missing)}/{len(shas)} meme: chạy lại describe_memes.py để làm nốt")
    print(f"{len(shas)} meme | có chữ trong ảnh: {sum(bool(texts[s].chu) for s in shas)} | không đọc được JSON: {failed}", flush=True)

    base = meme_inputs(prep.table, prep.dataset.media_root, {})
    encoder = build_encoder(prep.cfg["encoder"])
    args.out.mkdir(parents=True, exist_ok=True)
    for variant in args.variants:
        path = args.out / f"{variant}.npz"
        if path.is_file():
            print(f"{variant}: đã có, bỏ qua", flush=True)
            continue
        start = time.perf_counter()
        vectors = encoder.encode([variant_input(i, texts[s], variant) for i, s in zip(base, shas)], "document")
        np.savez(path, shas=np.array(shas), memes=vectors, encoder=encoder.fingerprint)
        print(f"{variant}: {vectors.shape}, {time.perf_counter() - start:.0f} giây", flush=True)


if __name__ == "__main__":
    main()
