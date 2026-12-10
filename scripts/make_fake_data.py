"""CLI sinh data giả vào data/fake (hoặc thư mục chỉ định) bằng src/fake_data.py.

Input: tham số dòng lệnh. Output: thư mục data giả (đã nằm trong .gitignore).
Vì sao tách CLI: logic sinh data nằm trong src/ để test được; file này chỉ đọc tham số.
Chạy: python scripts/make_fake_data.py --out data/fake
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.fake_data import FakeSpec, generate  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Sinh data giả cho ViMemeRec")
    parser.add_argument("--out", type=Path, default=Path("data/fake"))
    parser.add_argument("--n-memes", type=int, default=FakeSpec.n_memes)
    parser.add_argument("--n-threads", type=int, default=FakeSpec.n_threads)
    parser.add_argument("--n-test", type=int, default=FakeSpec.n_test)
    parser.add_argument("--seed", type=int, default=FakeSpec.seed)
    args = parser.parse_args()
    spec = FakeSpec(n_memes=args.n_memes, n_threads=args.n_threads, n_test=args.n_test, seed=args.seed)
    generate(args.out, spec)
    print(f"Đã sinh data giả vào {args.out}")


if __name__ == "__main__":
    main()
