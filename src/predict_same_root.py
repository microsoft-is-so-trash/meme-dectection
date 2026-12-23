"""Bản dự đoán RIÊNG có luật cùng bài gốc. Không import và không ghi đè gì của src/predict.py hay src/exam_bundle.py.

Đóng gói (một lần, trên máy có gói A):  python -m src.predict_same_root build --config configs/context_ab.yaml
Ngày thi:  python -m src.predict_same_root run --config configs/context_ab.yaml --test-dir <thư mục đề>
Input: gói riêng <out_dir>/same_root_bundle + thư mục đề. Output: <out_dir>/same_root_exam/submission.zip, và file dự phòng
popularity ghi TRƯỚC khi encode ở du_phong_popularity/. --slots 0 tắt luật: kết quả đúng bằng mô hình gộp 3 seed.
Vì sao có gói riêng: luật cần toàn bộ lượt dùng của A theo bài gốc, còn mô hình chỉ dùng phần A đã lọc rò rỉ với B.
"""

from __future__ import annotations

import argparse
import json
import shutil
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import torch

from src.adapters._common import read_jsonl
from src.baselines import FoldData, centroid_scores, popularity_scores, top_k_indices
from src.config import load_config
from src.data_io import ImageHasher, sha256_file
from src.dual_encoder import DualEncoder, DualEncoderConfig
from src.embedding_cache import cache_key, encode_with_cache
from src.encoders import HashingEncoder, build_encoder
from src.inputs import context_input
from src.rank import FusionWeights, fuse
from src.same_root import SameRootIndex, merge_same_root
from src.schema import Context
from src.submission import ZIP_NAME, write_submission
from src.validate_submission import library_by_filename, validate_zip

MAX_SLOTS = 10  # chọn lồng nhau trên A (scripts/exp_same_root.py)
BUNDLE_DIR, OUT_DIR, FALLBACK_DIR = "same_root_bundle", "same_root_exam", "du_phong_popularity"
MANIFEST, USAGES = "manifest.json", "usages.json"
ARRAYS = {"memes": "memes.npy", "train_contexts": "history.npy", "train_meme_idx": "history_meme_idx.npy"}


class SameRootPredictError(RuntimeError):
    """Gói thi, đề thi hoặc file nộp có vấn đề; thông báo nói rõ phải làm gì."""


@dataclass(frozen=True)
class Bundle:
    history: FoldData  # val_contexts rỗng, thay bằng context thi khi chấm
    index: SameRootIndex
    models: tuple[DualEncoder, ...]
    fusion: FusionWeights
    filenames: tuple[str, ...]
    sha_by_name: Mapping[str, str]
    encoder_fingerprint: str


@dataclass(frozen=True)
class RunResult:
    zip_path: Path
    fallback_path: Path
    n_contexts: int
    n_matched: int  # context có ứng viên cùng bài gốc
    n_changed: int  # context có tập 20 meme khác với khi tắt luật
    n_same_context: int  # context trùng y hệt một lượt trong A (lượt đó không được dùng)


# ---------- gói thi ----------

def _load_model(path: Path) -> tuple[DualEncoder, dict]:
    saved = torch.load(path, map_location="cpu", weights_only=True)
    model = DualEncoder(saved["dim"], DualEncoderConfig(**saved["config"]))
    model.load_state_dict(saved["state"])
    return model.eval(), saved["fusion"]


def save_bundle(out: Path, *, history: FoldData, index: SameRootIndex, filenames: Sequence[str],
                sha_by_name: Mapping[str, str], encoder_fingerprint: str, weight_paths: Sequence[Path]) -> Path:
    fusions = [_load_model(p)[1] for p in weight_paths]
    if not fusions or any(f != fusions[0] for f in fusions):
        raise SameRootPredictError(f"các seed phải có cùng trọng số gộp, đang có {fusions}")
    if len(filenames) != history.n_memes:
        raise SameRootPredictError(f"{len(filenames)} tên file nhưng {history.n_memes} embedding meme")
    out.mkdir(parents=True, exist_ok=True)
    for field, name in ARRAYS.items():
        np.save(out / name, getattr(history, field))
    (out / USAGES).write_text(json.dumps(dict(index.usages)), encoding="utf-8")
    for path in weight_paths:
        shutil.copyfile(path, out / path.name)
    weights = [p.name for p in weight_paths]
    manifest = {"encoder": encoder_fingerprint, "fusion": fusions[0], "weights": weights, "filenames": list(filenames),
                "sha_by_name": dict(sha_by_name),
                "files_sha256": {n: sha256_file(out / n) for n in (*ARRAYS.values(), USAGES, *weights)}}
    (out / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    return out


def load_bundle(path: Path) -> Bundle:
    if not (path / MANIFEST).is_file():
        raise SameRootPredictError(f"không thấy {path / MANIFEST}: chạy `python -m src.predict_same_root build` trước")
    manifest = json.loads((path / MANIFEST).read_text(encoding="utf-8"))
    for name, sha in manifest["files_sha256"].items():
        if not (path / name).is_file() or sha256_file(path / name) != sha:
            raise SameRootPredictError(f"{path / name} bị thiếu hoặc khác với lúc đóng gói")
    arrays = {field: np.load(path / name) for field, name in ARRAYS.items()}
    raw = json.loads((path / USAGES).read_text(encoding="utf-8"))
    index = SameRootIndex({root: tuple((parent, int(meme)) for parent, meme in rows) for root, rows in raw.items()})
    empty = np.zeros((0, arrays["memes"].shape[1]), dtype=np.float32)
    return Bundle(FoldData(val_contexts=empty, **arrays), index,
                  tuple(_load_model(path / n)[0] for n in manifest["weights"]),
                  FusionWeights(manifest["fusion"]["base"], manifest["fusion"]["extras"]),
                  tuple(manifest["filenames"]), manifest["sha_by_name"], manifest["encoder"])


def build(config_path: str | Path, out: Path | None = None) -> Path:
    """Đóng gói từ gói A, embedding đã cache và <out_dir>/final/dual_s*.pt."""
    from src.ab_experiment import load_ab
    from src.encode import prepare

    data, prep = load_ab(config_path), prepare(config_path)
    entries = prep.table.entries
    if tuple(e.sha for e in entries) != data.meme_shas:
        raise SameRootPredictError("thứ tự meme của bảng và của embedding không khớp")
    index_of = {e.sha: i for i, e in enumerate(entries)}
    occurrences = prep.dataset.occurrences
    index = SameRootIndex.build([o.context for o in occurrences],
                                [index_of[prep.table.sha_of(o.meme_image)] for o in occurrences], prep.hasher)
    out_dir = Path(data.cfg["data"]["out_dir"])
    return save_bundle(out or out_dir / BUNDLE_DIR, history=data.final_data(), index=index,
                       filenames=[Path(e.filename).name for e in entries],
                       sha_by_name=library_by_filename(prep.table.sha_by_path),
                       encoder_fingerprint=build_encoder(data.cfg["encoder"]).fingerprint,
                       weight_paths=[out_dir / "final" / f"dual_s{s}.pt" for s in data.cfg["dual_encoder"]["seeds"]])


# ---------- đọc đề ----------

def _images(value) -> tuple[str, ...]:
    return () if not value else (value,) if isinstance(value, str) else tuple(value)


def _to_context(row: Mapping, where: str) -> Context:
    """Nhận dạng lồng của gói B và dạng phẳng theo Đề §4.1. Đề thật khác thì sửa hàm này."""
    cid, nested = row.get("context_id") or row.get("query_id"), row.get("context")
    if cid and isinstance(nested, Mapping) and "root" in nested:
        return Context(str(cid), None, nested["root"] or "", _images(nested.get("root_images")),
                       nested.get("parent") or "", _images(nested.get("parent_images")))
    if cid and "root_text" in row:
        return Context(str(cid), None, row["root_text"] or "", _images(row.get("root_image")),
                       row.get("parent_text") or "", _images(row.get("parent_image")))
    raise SameRootPredictError(f"{where}: định dạng đề chưa hỗ trợ, các trường có trong file: {sorted(row)}")


def read_contexts(path: Path) -> tuple[Path, tuple[Context, ...]]:
    """(thư mục gốc của ảnh, các context theo thứ tự trong đề)."""
    files = [path] if path.is_file() else sorted(path.glob("*.jsonl"))
    if len(files) > 1:
        files = [f for f in files if f.name in ("contexts.jsonl", "test_contexts.jsonl")]
    if len(files) != 1:
        raise SameRootPredictError(f"{path}: không xác định được file context .jsonl, hãy truyền thẳng đường dẫn file")
    contexts = tuple(_to_context(r, f"{files[0]}:{i}") for i, r in enumerate(read_jsonl(files[0]), start=1))
    repeated = [c for c, n in Counter(c.context_id for c in contexts).items() if n > 1]
    if not contexts or repeated:
        raise SameRootPredictError(f"{files[0]}: " + (f"context_id bị trùng: {repeated[:5]}" if repeated else "file rỗng"))
    return files[0].parent, contexts


def _check_images(root: Path, contexts: tuple[Context, ...], allow_missing: bool) -> tuple[Context, ...]:
    missing = {p for c in contexts for p in (*c.root_images, *c.parent_images) if not (root / p).is_file()}
    if not missing:
        return contexts
    if not allow_missing:
        raise SameRootPredictError(f"thiếu {len(missing)} ảnh, ví dụ {sorted(missing)[:5]}; "
                                   "nếu đề thật sự thiếu ảnh thì thêm --allow-missing-images")
    print(f"CẢNH BÁO: bỏ {len(missing)} ảnh không có trên đĩa. Bài gốc thiếu ảnh sẽ không khớp được với A.")
    return tuple(replace(c, root_images=tuple(p for p in c.root_images if p not in missing),
                         parent_images=tuple(p for p in c.parent_images if p not in missing)) for c in contexts)


# ---------- dự đoán ----------

def _encode(contexts: Sequence[Context], root: Path, hasher: ImageHasher, encoder, cache_dir: Path) -> np.ndarray:
    inputs = [context_input(c, root, hasher) for c in contexts]
    cached = (cache_dir / f"query_{cache_key(encoder, inputs, 'query')}.npy").is_file()
    if not (cached or isinstance(encoder, HashingEncoder) or torch.cuda.is_available()):
        raise SameRootPredictError("context chưa có embedding và máy không có GPU: chạy trên Kaggle T4, "
                                   "hoặc nộp file dự phòng popularity")
    vectors = encode_with_cache(encoder, inputs, "query", cache_dir)
    if not np.isfinite(vectors).all():
        raise SameRootPredictError("embedding context có NaN/inf")
    return vectors


def _scores(bundle: Bundle, vectors: np.ndarray) -> np.ndarray:
    fold = replace(bundle.history, val_contexts=vectors)
    with torch.no_grad():
        dual = np.mean([m.score(torch.as_tensor(vectors), torch.as_tensor(fold.memes)).numpy() for m in bundle.models],
                       axis=0)
    return fuse({"dual_encoder": dual, "popularity": popularity_scores(fold), "centroid": centroid_scores(fold)},
                bundle.fusion)


def _write(top: np.ndarray, contexts: Sequence[Context], bundle: Bundle, out: Path, k: int) -> Path:
    rankings = {c.context_id: tuple(bundle.filenames[i] for i in row) for c, row in zip(contexts, top)}
    path = write_submission(rankings, out)
    report = validate_zip(path, list(rankings), bundle.sha_by_name, k)
    if not report.ok:
        path.unlink()
        raise SameRootPredictError(f"file nộp KHÔNG hợp lệ: {list(report.errors[:10])}")
    return path


def run(config_path: str | Path, test_dir: str | Path, *, bundle_dir: Path | None = None, out_dir: Path | None = None,
        cache_dir: Path | None = None, slots: int = MAX_SLOTS, allow_missing_images: bool = False) -> RunResult:
    cfg = load_config(config_path)
    base_dir, k = Path(cfg["data"]["out_dir"]), int(cfg["retrieval"]["top_k"])
    if not 0 <= slots <= k:
        raise SameRootPredictError(f"--slots phải trong 0..{k}, nhận {slots}")
    out = Path(out_dir or base_dir / OUT_DIR)
    for folder in (out, out / FALLBACK_DIR):  # lượt này lỗi thì không nộp nhầm file của lượt trước
        (folder / ZIP_NAME).unlink(missing_ok=True)
    bundle = load_bundle(Path(bundle_dir or base_dir / BUNDLE_DIR))
    root, contexts = read_contexts(Path(test_dir))
    popular = top_k_indices(popularity_scores(replace(bundle.history, val_contexts=bundle.history.memes[:1])), k)
    fallback = _write(np.repeat(popular, len(contexts), axis=0), contexts, bundle, out / FALLBACK_DIR, k)
    print(f"{len(contexts)} context. File dự phòng HỢP LỆ: {fallback}", flush=True)

    encoder = build_encoder(cfg["encoder"])
    if encoder.fingerprint != bundle.encoder_fingerprint:
        raise SameRootPredictError(f"encoder khác: gói dùng {bundle.encoder_fingerprint}, hiện tại {encoder.fingerprint}")
    contexts, hasher = _check_images(root, contexts, allow_missing_images), ImageHasher(root)
    scores = _scores(bundle, _encode(contexts, root, hasher, encoder, Path(cache_dir or out / "emb_cache")))
    matches = [bundle.index.lookup(c, hasher) for c in contexts]
    base = top_k_indices(scores, k)
    top = merge_same_root(base, scores, [m.counts for m in matches], slots)
    return RunResult(_write(top, contexts, bundle, out, k), fallback, len(contexts), sum(bool(m.counts) for m in matches),
                     int((np.sort(top) != np.sort(base)).any(axis=1).sum()), sum(m.n_same_context > 0 for m in matches))


def main() -> None:
    parser = argparse.ArgumentParser(description="Dự đoán có luật cùng bài gốc (bản riêng)")
    sub = parser.add_subparsers(dest="command", required=True)
    b, r = sub.add_parser("build", help="đóng gói"), sub.add_parser("run", help="tạo submission.zip")
    for p in (b, r):
        p.add_argument("--config", default="configs/context_ab.yaml")
        p.add_argument("--bundle", type=Path, help=f"mặc định <data.out_dir>/{BUNDLE_DIR}")
    r.add_argument("--test-dir", type=Path, required=True, help="thư mục đề hoặc file .jsonl")
    r.add_argument("--out", type=Path, help=f"mặc định <data.out_dir>/{OUT_DIR}")
    r.add_argument("--cache-dir", type=Path, help="cache embedding context, mặc định <out>/emb_cache")
    r.add_argument("--slots", type=int, default=MAX_SLOTS, help="số chỗ tối đa cho meme cùng bài gốc; 0 = tắt luật")
    r.add_argument("--allow-missing-images", action="store_true")
    args = parser.parse_args()
    if args.command == "build":
        print(f"Đã đóng gói vào {build(args.config, args.bundle)}")
        return
    result = run(args.config, args.test_dir, bundle_dir=args.bundle, out_dir=args.out, cache_dir=args.cache_dir,
                 slots=args.slots, allow_missing_images=args.allow_missing_images)
    print(f"Có bài gốc trong A: {result.n_matched}/{result.n_contexts} context; danh sách bị đổi: {result.n_changed}; "
          f"trùng y hệt context của A (không tra đáp án cũ): {result.n_same_context}")
    print(f"HỢP LỆ: {result.zip_path}")


if __name__ == "__main__":
    main()
