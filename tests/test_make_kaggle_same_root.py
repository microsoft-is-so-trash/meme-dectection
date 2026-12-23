"""Test chọn code cho gói Kaggle: đủ module gián tiếp và không kéo theo đường ngày thi cũ."""

from pathlib import Path

from scripts.make_kaggle_same_root import ENTRY, needed_modules

ROOT = Path(__file__).resolve().parents[1]


def test_follows_indirect_and_lazy_imports(tmp_path: Path) -> None:
    pkg = tmp_path / "src" / "p"
    pkg.mkdir(parents=True)
    (tmp_path / "src" / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (tmp_path / "src" / "a.py").write_text("from src.b import f\n")
    (tmp_path / "src" / "b.py").write_text("def f():\n    from src.p import c\n")
    (pkg / "c.py").write_text("import os\n")
    (tmp_path / "src" / "unused.py").write_text("")
    names = {p.relative_to(tmp_path).as_posix() for p in needed_modules("src.a", tmp_path)}
    assert names == {"src/__init__.py", "src/a.py", "src/b.py", "src/p/__init__.py", "src/p/c.py"}


def test_kaggle_package_has_encoder_but_not_the_original_exam_pipeline() -> None:
    names = {p.name for p in needed_modules(ENTRY, ROOT)}
    assert {"predict_same_root.py", "same_root.py", "qwen_embedder.py"} <= names
    assert not {"predict.py", "exam_bundle.py", "exam_input.py"} & names
