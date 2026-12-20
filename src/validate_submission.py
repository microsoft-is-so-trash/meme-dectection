"""Kiểm tra file nộp bài theo Đề §5.4 trước khi nộp lên AI Challenge.

Input: submission.csv hoặc submission.zip, danh sách context_id test, thư viện {tên file: SHA-256}.
Output: ValidationReport (danh sách lỗi; rỗng = hợp lệ). CLI trả mã thoát 1 nếu có lỗi.
Vì sao kiểm tra kỹ: ngày thi chỉ có 1 tiếng, file sai định dạng có thể mất trắng 40% điểm.
Các luật: header đúng, đủ 20 dòng/context, rank 1..20 không trùng, context_id khớp danh sách,
tên file (giữ nguyên tên + đuôi) có trong thư viện, không trùng ảnh theo SHA trong cùng context.
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
import zipfile
from collections import defaultdict
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

HEADER: tuple[str, ...] = ("context_id", "rank", "meme_filename")
CSV_NAME = "submission.csv"
DEFAULT_K = 20
MAX_ERRORS_SHOWN = 30


@dataclass(frozen=True)
class ValidationReport:
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors


def library_by_filename(sha_by_path: Mapping[str, str]) -> dict[str, str]:
    """{đường dẫn tương đối: sha} → {tên file: sha}. Hai file trùng tên nhưng khác nội dung là lỗi."""
    result: dict[str, str] = {}
    for path, sha in sha_by_path.items():
        name = PurePosixPath(path).name
        if name in result and result[name] != sha:
            raise ValueError(f"tên file '{name}' bị trùng giữa hai ảnh khác nội dung")
        result[name] = sha
    return result


def _parse_rows(text: str, errors: list[str]) -> list[tuple[int, str, str, str]]:
    """Đọc CSV, trả về (số dòng, context_id, rank, tên file); lỗi cấu trúc ghi vào errors."""
    reader = csv.reader(io.StringIO(text))
    header = tuple(next(reader, ()))
    if header != HEADER:
        errors.append(f"header phải là {','.join(HEADER)}, đang là {','.join(header)}")
    rows = []
    for lineno, row in enumerate(reader, start=2):
        if not row:
            continue
        if len(row) != len(HEADER):
            errors.append(f"dòng {lineno}: cần {len(HEADER)} cột, có {len(row)} cột")
            continue
        cid, rank, name = (cell.strip() for cell in row)
        if not cid or not rank or not name:
            errors.append(f"dòng {lineno}: có ô rỗng")
            continue
        rows.append((lineno, cid, rank, name))
    return rows


def _check_context(cid: str, rows: list[tuple[int, str, str]], library: Mapping[str, str], k: int) -> list[str]:
    errors = []
    if len(rows) != k:
        errors.append(f"{cid}: cần đúng {k} dòng, có {len(rows)}")
    ranks = []
    for lineno, rank, _ in rows:
        if rank.isdigit() and 1 <= int(rank) <= k:
            ranks.append(int(rank))
        else:
            errors.append(f"dòng {lineno}: rank '{rank}' không phải số nguyên 1..{k}")
    if sorted(ranks) != list(range(1, k + 1)) and len(ranks) == len(rows):
        errors.append(f"{cid}: rank phải liên tục 1..{k}, không thiếu không trùng")
    seen: dict[str, str] = {}
    for lineno, _, name in rows:
        if name not in library:
            errors.append(f"dòng {lineno}: '{name}' không có trong thư viện (kiểm tra tên và đuôi file)")
            continue
        sha = library[name]
        if sha in seen:
            errors.append(f"dòng {lineno}: '{name}' trùng SHA với '{seen[sha]}' trong {cid}")
        seen[sha] = name
    return errors


def validate_text(
    text: str, context_ids: Collection[str], library: Mapping[str, str], k: int = DEFAULT_K
) -> ValidationReport:
    errors: list[str] = []
    rows = _parse_rows(text.lstrip("﻿"), errors)
    by_context: dict[str, list[tuple[int, str, str]]] = defaultdict(list)
    for lineno, cid, rank, name in rows:
        by_context[cid].append((lineno, rank, name))
    expected = set(context_ids)
    errors += [f"context_id lạ: {cid}" for cid in sorted(set(by_context) - expected)]
    errors += [f"thiếu context: {cid}" for cid in sorted(expected - set(by_context))]
    if len(rows) != k * len(expected):
        errors.append(f"cần đúng {k * len(expected)} dòng dữ liệu ({len(expected)} context × {k}), có {len(rows)}")
    for cid in sorted(set(by_context) & expected):
        errors += _check_context(cid, by_context[cid], library, k)
    return ValidationReport(tuple(errors))


def validate_csv(path, context_ids: Collection[str], library: Mapping[str, str], k: int = DEFAULT_K) -> ValidationReport:
    with open(path, encoding="utf-8") as handle:
        return validate_text(handle.read(), context_ids, library, k)


def validate_zip(path, context_ids: Collection[str], library: Mapping[str, str], k: int = DEFAULT_K) -> ValidationReport:
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if names != [CSV_NAME]:
            return ValidationReport((f"zip phải chứa đúng một file {CSV_NAME} ở gốc, đang có {names}",))
        text = zf.read(CSV_NAME).decode("utf-8")
    return validate_text(text, context_ids, library, k)


def main(argv: list[str] | None = None) -> int:
    from src.adapters import load_dataset
    from src.config import load_config
    from src.data_io import build_meme_table

    parser = argparse.ArgumentParser(description="Kiểm tra submission.zip / submission.csv")
    parser.add_argument("path", help="đường dẫn submission.zip hoặc submission.csv")
    parser.add_argument("--config", required=True)
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    dataset = load_dataset(cfg["data"]["adapter"], cfg["data"]["root"])
    library = library_by_filename(build_meme_table(dataset).sha_by_path)
    context_ids = [c.context_id for c in dataset.test_contexts]
    check = validate_zip if str(args.path).endswith(".zip") else validate_csv
    report = check(args.path, context_ids, library, cfg["retrieval"]["top_k"])
    if report.ok:
        print(f"HỢP LỆ: {args.path} ({len(context_ids)} context)")
        return 0
    print(f"KHÔNG HỢP LỆ: {len(report.errors)} lỗi")
    for err in report.errors[:MAX_ERRORS_SHOWN]:
        print(" -", err)
    return 1


if __name__ == "__main__":
    sys.exit(main())
