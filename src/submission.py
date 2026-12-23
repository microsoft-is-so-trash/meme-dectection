"""Tạo file nộp: hoàn thiện danh sách Top-K không trùng SHA, ghi submission.csv và đóng submission.zip.

Input: xếp hạng {context_id: [tên file meme]} hoặc danh sách SHA đã xếp hạng + danh sách dự phòng.
Output: outputs/.../submission.csv và submission.zip. Có sẵn bản dự phòng theo popularity.
Vì sao có complete_ranking: mô hình nào cũng có thể trả thiếu ứng viên hoặc trùng ảnh;
luôn bù bằng meme phổ biến để mọi context đủ đúng K ảnh khác nhau.
Vì sao có file popularity: phương án nộp tạm khi GPU/Kaggle lỗi ngày thi, không cần model.
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
import zipfile
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path, PurePosixPath

from src.validate_submission import CSV_NAME, HEADER

DEFAULT_K = 20
ZIP_NAME = "submission.zip"


def complete_ranking(ranked: Iterable[str], fallback: Iterable[str], k: int = DEFAULT_K) -> tuple[str, ...]:
    """Lấy K phần tử khác nhau đầu tiên từ ranked, thiếu thì bù từ fallback theo thứ tự."""
    result: list[str] = []
    seen: set[str] = set()
    for item in (*ranked, *fallback):
        if item not in seen:
            seen.add(item)
            result.append(item)
            if len(result) == k:
                return tuple(result)
    raise ValueError(f"không đủ {k} ứng viên khác nhau (chỉ có {len(result)})")


def write_submission(rankings: Mapping[str, Sequence[str]], out_dir: Path) -> Path:
    """Ghi submission.csv (tên file giữ nguyên, chỉ lấy phần tên) rồi đóng submission.zip."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / CSV_NAME
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(HEADER)
        for cid, files in rankings.items():
            writer.writerows((cid, rank, PurePosixPath(name).name) for rank, name in enumerate(files, start=1))
    zip_path = out_dir / ZIP_NAME
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(csv_path, arcname=CSV_NAME)
    return zip_path


def read_submission(zip_path: str | Path) -> dict[str, tuple[str, ...]]:
    """Đọc lại submission.zip: {context_id: tên file theo rank tăng dần}."""
    with zipfile.ZipFile(zip_path) as zf:
        rows = list(csv.DictReader(io.StringIO(zf.read(CSV_NAME).decode("utf-8"))))
    ranked: dict[str, list[tuple[int, str]]] = {}
    for row in rows:
        ranked.setdefault(row["context_id"], []).append((int(row["rank"]), row["meme_filename"]))
    return {cid: tuple(name for _, name in sorted(items)) for cid, items in ranked.items()}


def target_hits(rankings: Mapping[str, Sequence[str]], targets: Mapping[str, Iterable[str]],
                sha_by_name: Mapping[str, str]) -> dict[str, bool]:
    """Context nào có meme đúng trong danh sách nộp; so theo SHA vì đề chấm theo nội dung ảnh."""
    return {cid: bool({sha_by_name[n] for n in names} & {sha_by_name[n] for n in rankings[cid]})
            for cid, names in targets.items()}


def popularity_rankings(table, context_ids: Iterable[str], k: int = DEFAULT_K) -> dict[str, tuple[str, ...]]:
    """Cùng một Top-K meme phổ biến nhất (theo SHA, đã khử trùng) cho mọi context."""
    top = tuple(entry.filename for entry in table.entries[:k])
    if len(top) < k:
        raise ValueError(f"thư viện chỉ có {len(top)} meme, không đủ {k}")
    return {cid: top for cid in context_ids}


def main(argv: list[str] | None = None) -> int:
    from src.adapters import load_dataset
    from src.config import load_config
    from src.data_io import build_meme_table
    from src.validate_submission import library_by_filename, validate_zip

    parser = argparse.ArgumentParser(description="Tạo file nộp dự phòng theo popularity")
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", type=Path, default=None, help="mặc định: <data.out_dir>/fallback_popularity")
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    k = cfg["retrieval"]["top_k"]
    dataset = load_dataset(cfg["data"]["adapter"], cfg["data"]["root"])
    if not dataset.test_contexts:
        print("Nguồn dữ liệu không có context test, không tạo được file nộp.")
        return 1
    table = build_meme_table(dataset)
    context_ids = [c.context_id for c in dataset.test_contexts]
    out_dir = args.out or Path(cfg["data"]["out_dir"]) / "fallback_popularity"
    zip_path = write_submission(popularity_rankings(table, context_ids, k), out_dir)
    report = validate_zip(zip_path, context_ids, library_by_filename(table.sha_by_path), k)
    print(f"{zip_path}: {'HỢP LỆ' if report.ok else 'KHÔNG HỢP LỆ'}")
    for err in report.errors[:30]:
        print(" -", err)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
