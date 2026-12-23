"""Diễn tập đường ngày thi trên 200 query B rồi tự chấm lại từ file zip đã ghi.

Input: gói thi, thư mục B (contexts.jsonl, media/, targets.jsonl), contexts.jsonl của A (đổi a_id ra tên meme).
Output: submission.zip qua validator + Recall@20 của mô hình cuối và của file dự phòng, thời gian từng bước.
Mốc đã báo cáo: mô hình cuối 86/200, popularity 85/200. --expect 86 thì lệch là thoát mã 1.
Trên máy: python scripts/check_exam_pipeline.py --cache-dir outputs/context_ab/emb_cache --expect 86
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.adapters._common import read_jsonl  # noqa: E402
from src.config import load_config  # noqa: E402
from src.exam_bundle import BUNDLE_DIR_NAME, load_bundle  # noqa: E402
from src.predict import predict_exam  # noqa: E402
from src.submission import read_submission, target_hits  # noqa: E402


def load_targets(b_dir: Path, a_contexts: Path) -> dict[str, set[str]]:
    """query_id → tên file các meme đúng."""
    meme_of = {str(r["a_id"]): Path(r["meme"]).name for r in read_jsonl(a_contexts)}
    return {str(r["query_id"]): {meme_of[str(a)] for a in r["a_ids"]} for r in read_jsonl(b_dir / "targets.jsonl")}


def main() -> int:
    parser = argparse.ArgumentParser(description="Diễn tập ngày thi trên gói B")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--b-dir", type=Path, default=Path("data/context_B"))
    parser.add_argument("--a-contexts", type=Path, default=Path("data/context_A/contexts.jsonl"))
    parser.add_argument("--bundle", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument("--expect", type=int, default=None, help="số query phải trúng")
    args = parser.parse_args()
    out_dir = Path(load_config(args.config)["data"]["out_dir"])
    bundle_dir = args.bundle or out_dir / BUNDLE_DIR_NAME
    start = time.perf_counter()
    result = predict_exam(args.config, args.b_dir, bundle_dir=bundle_dir, out_dir=args.out or out_dir / "exam_check_B",
                          cache_dir=args.cache_dir)
    total = time.perf_counter() - start
    targets, library = load_targets(args.b_dir, args.a_contexts), load_bundle(bundle_dir).sha_by_name
    hits = {name: sum(target_hits(read_submission(path), targets, library).values())
            for name, path in (("mô hình cuối", result.zip_path), ("dự phòng popularity", result.fallback_path))}
    for name, seconds in result.timings.items():
        print(f"  {name}: {seconds:.1f} giây")
    print(f"HỢP LỆ: {result.zip_path}, tổng {total:.1f} giây")
    for name, n in hits.items():
        print(f"{name}: trúng {n}/{len(targets)}")
    if args.expect is not None and hits["mô hình cuối"] != args.expect:
        print(f"LỖI: cần đúng {args.expect}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
