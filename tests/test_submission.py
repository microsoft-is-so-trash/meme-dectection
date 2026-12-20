"""Test cho src/submission.py và src/validate_submission.py.

Validator phải bắt mọi lỗi định dạng của Đề §5.4; dùng các file sai cố ý để kiểm tra.
"""

import zipfile
from pathlib import Path

import pytest

from src.submission import complete_ranking, write_submission
from src.validate_submission import library_by_filename, validate_csv, validate_zip

K = 20
CONTEXTS = ("CTX_001", "CTX_002", "CTX_003")
LIBRARY = {f"m{i:02d}.jpg": f"sha{i:02d}" for i in range(25)} | {"m00_copy.png": "sha00"}


def _good_rankings() -> dict[str, list[str]]:
    return {cid: [f"m{(i + j) % 25:02d}.jpg" for i in range(K)] for j, cid in enumerate(CONTEXTS)}


def _good_lines() -> list[str]:
    lines = ["context_id,rank,meme_filename"]
    for cid, files in _good_rankings().items():
        lines += [f"{cid},{rank},{name}" for rank, name in enumerate(files, start=1)]
    return lines


def _check(tmp_path: Path, lines: list[str]) -> tuple[str, ...]:
    path = tmp_path / "submission.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return validate_csv(path, CONTEXTS, LIBRARY, k=K).errors


def test_good_file_passes(tmp_path: Path) -> None:
    assert _check(tmp_path, _good_lines()) == ()


def test_write_submission_produces_valid_zip(tmp_path: Path) -> None:
    zip_path = write_submission(_good_rankings(), tmp_path)

    assert zip_path.name == "submission.zip"
    with zipfile.ZipFile(zip_path) as zf:
        assert zf.namelist() == ["submission.csv"]
    assert validate_zip(zip_path, CONTEXTS, LIBRARY, k=K).ok


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda ls: ["context_id,rank,filename", *ls[1:]], "header"),
        (lambda ls: ls[:-1], "20"),
        (lambda ls: [*ls, "CTX_003,21,m10.jpg"], "rank"),
        (lambda ls: [ls[0], *[ls[1].replace(",1,", ",2,")], *ls[2:]], "rank"),
        (lambda ls: [ls[0], "CTX_001,1,m00_copy.png", *ls[2:20], "CTX_001,20,m00.jpg", *ls[21:]], "SHA"),
        (lambda ls: [ls[0], ls[1].replace("m00.jpg", "m00.png"), *ls[2:]], "thư viện"),
        (lambda ls: [ls[0], *[line.replace("CTX_003", "CTX_999") for line in ls[1:]]], "CTX_999"),
        (lambda ls: [ls[0], ls[1].replace(",1,", ",một,"), *ls[2:]], "rank"),
        (lambda ls: [ls[0], ls[1] + ",thua", *ls[2:]], "cột"),
        (lambda ls: [ls[0], ls[1].replace("m00.jpg", ""), *ls[2:]], "rỗng"),
    ],
    ids=["header", "thieu_dong", "rank_21", "trung_rank", "trung_sha_khac_ten", "sai_duoi",
         "context_la", "rank_khong_phai_so", "thua_cot", "ten_rong"],
)
def test_bad_files_are_rejected(tmp_path: Path, mutate, expected: str) -> None:
    errors = _check(tmp_path, mutate(_good_lines()))
    assert errors, "file sai mà validator không bắt được"
    assert any(expected in e for e in errors), errors


def test_zip_with_wrong_inner_name_is_rejected(tmp_path: Path) -> None:
    zip_path = tmp_path / "submission.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("folder/submission.csv", "\n".join(_good_lines()) + "\n")
    report = validate_zip(zip_path, CONTEXTS, LIBRARY, k=K)
    assert not report.ok
    assert any("submission.csv" in e for e in report.errors)


def test_library_by_filename_rejects_same_name_different_content() -> None:
    with pytest.raises(ValueError, match="m1.jpg"):
        library_by_filename({"a/m1.jpg": "sha1", "b/m1.jpg": "sha2"})


def test_library_by_filename_uses_basename() -> None:
    assert library_by_filename({"media/m1.jpg": "s1"}) == {"m1.jpg": "s1"}


def test_complete_ranking_dedupes_and_pads_with_fallback() -> None:
    ranked = ["s1", "s2", "s1", "s3"]
    fallback = ["s2", "s4", "s5", "s6"]
    assert complete_ranking(ranked, fallback, k=5) == ("s1", "s2", "s3", "s4", "s5")


def test_complete_ranking_fails_when_not_enough_candidates() -> None:
    with pytest.raises(ValueError, match="20"):
        complete_ranking(["s1"], ["s2"], k=20)
