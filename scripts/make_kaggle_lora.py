"""Tạo outputs/kaggle_upload/vimemerec-lora.zip cho Cổng 3: toàn bộ src/, script train, config và kế hoạch chia fold.

Ảnh không nằm trong zip: notebook 06 lấy từ dataset vimemerec-data đã có trên Kaggle.
Chạy: python scripts/train_lora.py plan --plan outputs/context_ab/exp_lora/plan.npz && python scripts/make_kaggle_lora.py
"""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "kaggle_upload" / "vimemerec-lora.zip"


def main() -> None:
    files = {p.relative_to(ROOT).as_posix(): p for p in sorted((ROOT / "src").rglob("*.py"))}
    files |= {n: ROOT / n for n in ("scripts/train_lora.py", "configs/context_ab.yaml", "requirements-kaggle.txt")}
    files["lora_plan/plan.npz"] = ROOT / "outputs" / "context_ab" / "exp_lora" / "plan.npz"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, path in files.items():
            zf.write(path, name)
    print(f"{OUT.relative_to(ROOT)}: {len(files)} file, {OUT.stat().st_size / 2**20:.1f} MB")


if __name__ == "__main__":
    main()
