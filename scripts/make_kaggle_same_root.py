"""Tạo gói tải lên Kaggle cho bản riêng có luật cùng bài gốc: outputs/kaggle_upload/vimemerec-cung-bai-goc.zip.

Input: gói thi riêng (tự đóng lại), gói B, embedding B đã cache. Output: một file zip đủ để chạy, gồm code cần thiết,
same_root_bundle/ và check_B/ (200 context B không kèm nhãn hay reply, ảnh, đáp án để tự chấm, embedding tham chiếu).
Vì sao chép code vào zip: bản trên Kaggle là bản chụp đã kiểm tra, sửa code trên máy sau đó không làm nó đổi theo.
Chạy: python scripts/make_kaggle_same_root.py
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ab_experiment import load_ab  # noqa: E402
from src.adapters._common import read_jsonl  # noqa: E402
from src.predict_same_root import BUNDLE_DIR, build  # noqa: E402

ENTRY = "src.predict_same_root"
EXTRA_FILES = ("scripts/check_predict_same_root.py", "configs/context_ab.yaml", "requirements-kaggle.txt")
ZIP_PATH = Path("outputs/kaggle_upload/vimemerec-cung-bai-goc.zip")
CHECK_DIR = "check_B"


def needed_modules(entry: str, root: Path) -> tuple[Path, ...]:
    """Mọi file trong src/ mà entry import, trực tiếp hay gián tiếp, kể cả import nằm trong hàm."""
    found: dict[str, Path] = {}
    queue = [entry]
    while queue:
        name = queue.pop()
        parts = name.split(".")
        if name in found or parts[0] != "src":
            continue
        base = root.joinpath(*parts)
        path = base / "__init__.py" if base.is_dir() else base.with_suffix(".py")
        if not path.is_file():
            continue  # `from src.x import ten_ham`: phần cuối là hàm, không phải module
        found[name] = path
        queue += [".".join(parts[:i]) for i in range(1, len(parts))]
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                queue += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                queue += [node.module, *(f"{node.module}.{a.name}" for a in node.names)]
    return tuple(sorted(found.values()))


def write_check_data(out: Path, data, b_dir: Path, a_contexts: Path) -> list[Path]:
    """Gói diễn tập; trả về các ảnh B cần chép kèm."""
    meme_of = {str(r["a_id"]): Path(r["meme"]).name for r in read_jsonl(a_contexts)}
    rows, images = [], set()
    for row in read_jsonl(b_dir / "contexts.jsonl"):
        ctx = {key: row["context"][key] for key in ("root", "root_images", "parent", "parent_images")}
        rows.append(json.dumps({"query_id": row["query_id"], "context": ctx}, ensure_ascii=False))
        images |= {*ctx["root_images"], *ctx["parent_images"]}
    truth = {str(r["query_id"]): sorted({meme_of[str(a)] for a in r["a_ids"]}) for r in read_jsonl(b_dir / "targets.jsonl")}
    out.mkdir(parents=True, exist_ok=True)
    (out / "contexts.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (out / "truth.json").write_text(json.dumps(truth), encoding="utf-8")
    np.save(out / "reference.npy", data.query_contexts)
    return sorted(b_dir / p for p in images)


def main() -> None:
    parser = argparse.ArgumentParser(description="Gói Kaggle cho bản có luật cùng bài gốc")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    parser.add_argument("--zip", type=Path, default=ZIP_PATH)
    args = parser.parse_args()
    data = load_ab(args.config)
    data_root, out_dir = Path(data.cfg["data"]["root"]), Path(data.cfg["data"]["out_dir"])
    bundle, check, b_dir = build(args.config), out_dir / "same_root_check_data", data_root / "context_B"
    images = write_check_data(check, data, b_dir, data_root / "context_A" / "contexts.jsonl")

    files = {p.relative_to(ROOT).as_posix(): p for p in needed_modules(ENTRY, ROOT)}
    files |= {name: ROOT / name for name in EXTRA_FILES}
    files |= {f"{BUNDLE_DIR}/{p.name}": p for p in sorted(bundle.iterdir())}
    files |= {f"{CHECK_DIR}/{p.name}": p for p in sorted(check.iterdir()) if p.is_file()}
    files |= {f"{CHECK_DIR}/{p.relative_to(b_dir).as_posix()}": p for p in images}
    args.zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for name, path in files.items():
            zf.write(path, name)
    print(f"{args.zip}: {len(files)} file, {args.zip.stat().st_size / 2**20:.0f} MB")


if __name__ == "__main__":
    main()
