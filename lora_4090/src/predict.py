"""Tạo submission.zip: context test → điểm gộp → Top-20 không trùng SHA → submission.csv → validator.

NGÀY THI (mô hình cuối 3 seed): python -m src.predict --config configs/context_ab.yaml --test-dir <thư mục đề>
Input: gói thi (src/exam_bundle.py) + thư mục đề (src/exam_input.py). Output: <out>/submission.zip, và file dự phòng
popularity được ghi TRƯỚC khi encode ở <out>/du_phong_popularity/. Thêm --popularity-only nếu không có GPU.

DỮ LIỆU GIẢ (đường cũ, một mô hình từ train_final, không có --test-dir):
Input: config + artifact của train_final (<out_dir>/model). Output: <out_dir>/submission/submission.zip.
Các bước: encode (cache) → tính điểm từng nguồn với dữ liệu train ĐẦY ĐỦ → gộp theo fusion.json →
lấy Top-K, bù bằng meme phổ biến nếu thiếu → ghi file → chạy validator; file không hợp lệ thì báo lỗi.
Vì sao kiểm tra manifest: artifact phải sinh từ đúng encoder và đúng thư viện meme, tránh nộp nhầm mô hình.
--answers chỉ dùng cho data giả (có đáp án) để tự chấm. Chạy: python -m src.predict --config configs/fake.yaml
"""

from __future__ import annotations

import argparse
import functools
import json
import time
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import torch

from src.baselines import BASELINES, FoldData, knn_scores, popularity_scores, top_k_indices
from src.data_io import thread_keys
from src.config import load_config
from src.data_io import ImageHasher
from src.dual_encoder import DualEncoder, DualEncoderConfig
from src.embedding_cache import encode_with_cache, is_cached
from src.encode import encode_prepared, prepare
from src.encoders import Encoder, HashingEncoder, build_encoder
from src.exam_bundle import BUNDLE_DIR_NAME, Bundle, load_bundle, score_bundle
from src.exam_input import ExamInput, load_exam_contexts, missing_images, without_images
from src.inputs import context_input
from src.metrics import bootstrap_ci
from src.rank import FusionWeights, fuse
from src.submission import ZIP_NAME, complete_ranking, write_submission
from src.train_final import artifact_dir, shas_digest
from src.validate_submission import ValidationReport, library_by_filename, validate_zip


class ArtifactError(RuntimeError):
    """Artifact thiếu hoặc không khớp với encoder / thư viện meme hiện tại."""


@dataclass(frozen=True)
class PredictResult:
    zip_path: Path
    report: ValidationReport
    recall: float | None
    seconds: float


@dataclass(frozen=True)
class ExamResult:
    zip_path: Path
    fallback_path: Path
    report: ValidationReport
    n_contexts: int
    timings: dict[str, float]  # giây của từng bước


def _load_artifacts(cfg, emb) -> tuple[dict, FusionWeights]:
    adir = artifact_dir(cfg)
    if not (adir / "manifest.json").is_file():
        raise ArtifactError(f"không thấy {adir}/manifest.json: chạy src.evaluate rồi src.train_final trước")
    manifest = json.loads((adir / "manifest.json").read_text(encoding="utf-8"))
    if manifest["encoder"] != emb.encoder_fingerprint:
        raise ArtifactError(f"encoder khác: artifact dùng {manifest['encoder']}, hiện tại {emb.encoder_fingerprint}")
    if manifest["meme_shas_digest"] != shas_digest(emb.meme_shas):
        raise ArtifactError("thư viện meme khác với lúc train (danh sách SHA không khớp)")
    fusion = json.loads((adir / "fusion.json").read_text(encoding="utf-8"))
    return manifest, FusionWeights(fusion["base"], fusion.get("extras", {}))


def _dual_scores(cfg, fold: FoldData) -> np.ndarray:
    saved = torch.load(artifact_dir(cfg) / "model.pt", map_location="cpu", weights_only=False)
    model = DualEncoder(saved["dim"], DualEncoderConfig(**saved["config"]))
    model.load_state_dict(saved["state_dict"])
    model.eval()
    with torch.no_grad():
        return model.score(torch.as_tensor(fold.val_contexts), torch.as_tensor(fold.memes)).numpy()


def _components(cfg, weights: FusionWeights, fold: FoldData) -> dict[str, np.ndarray]:
    neighbors = int(cfg["retrieval"]["knn_neighbors"])
    scorers = {**BASELINES, "knn": functools.partial(knn_scores, n_neighbors=neighbors),
               "dual_encoder": functools.partial(_dual_scores, cfg)}
    needed = [weights.base, *(n for n, w in weights.extras.items() if w)]
    return {name: scorers[name](fold) for name in needed}


def _score_answers(path: Path, table, rankings) -> float:
    answers = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    sha_of_name = library_by_filename(table.sha_by_path)
    hits = np.array([
        int(table.sha_of(a["meme_image"]) in {sha_of_name[Path(f).name] for f in rankings[a["context_id"]]})
        for a in answers
    ])
    low, high = bootstrap_ci(hits)
    print(f"[TỰ CHẤM – chỉ có trên data giả] Recall@20 = {hits.mean():.3f} (CI95 {low:.3f}–{high:.3f})")
    return float(hits.mean())


def predict(config_path: str | Path, answers: Path | None = None) -> PredictResult:
    start = time.perf_counter()
    prep = prepare(config_path)
    cfg, table, k = prep.cfg, prep.table, int(prep.cfg["retrieval"]["top_k"])
    if not prep.dataset.test_contexts:
        raise ArtifactError("nguồn dữ liệu không có context test")
    emb = encode_prepared(prep)
    _, weights = _load_artifacts(cfg, emb)
    index_of = {sha: i for i, sha in enumerate(emb.meme_shas)}
    meme_idx = np.array([index_of[table.sha_of(o.meme_image)] for o in prep.dataset.occurrences])
    fold = FoldData(emb.train_contexts, meme_idx, emb.test_contexts, emb.memes,
                    train_groups=np.array(thread_keys(prep.dataset, prep.hasher)))

    top = top_k_indices(fuse(_components(cfg, weights, fold), weights), k)
    popular = range(len(table.entries))  # table.entries đã sắp theo số lần dùng giảm dần
    rankings = {
        cid: tuple(table.entries[i].filename for i in complete_ranking(row.tolist(), popular, k))
        for cid, row in zip(emb.test_context_ids, top)
    }
    zip_path = write_submission(rankings, Path(cfg["data"]["out_dir"]) / "submission")
    report = validate_zip(zip_path, emb.test_context_ids, library_by_filename(table.sha_by_path), k)
    if not report.ok:
        raise ArtifactError(f"file nộp KHÔNG hợp lệ: {list(report.errors[:10])}")
    recall = _score_answers(Path(answers), table, rankings) if answers else None
    return PredictResult(zip_path, report, recall, time.perf_counter() - start)


def needs_gpu(encoder: Encoder) -> bool:
    return not isinstance(encoder, HashingEncoder)


def _write_checked(rankings, out_dir: Path, exam: ExamInput, bundle: Bundle, k: int) -> tuple[Path, ValidationReport]:
    zip_path = write_submission(rankings, out_dir)
    report = validate_zip(zip_path, [c.context_id for c in exam.contexts], bundle.sha_by_name, k)
    if not report.ok:
        raise ArtifactError(f"file nộp KHÔNG hợp lệ: {list(report.errors[:10])}")
    return zip_path, report


def _write_popularity(out_dir: Path, exam: ExamInput, bundle: Bundle, k: int) -> tuple[Path, ValidationReport]:
    one_row = replace(bundle.history, val_contexts=bundle.history.memes[:1])  # điểm không phụ thuộc context
    top = tuple(bundle.filenames[i] for i in top_k_indices(popularity_scores(one_row), k)[0])
    return _write_checked({c.context_id: top for c in exam.contexts}, out_dir, exam, bundle, k)


def _encode_exam(exam: ExamInput, encoder: Encoder, cache_dir: Path) -> np.ndarray:
    hasher = ImageHasher(exam.media_root)
    inputs = [context_input(c, exam.media_root, hasher) for c in exam.contexts]
    if needs_gpu(encoder) and not torch.cuda.is_available() and not is_cached(encoder, inputs, "query", cache_dir):
        raise ArtifactError("context chưa có embedding và máy không có GPU: chạy trên Kaggle T4, "
                            "hoặc nộp file dự phòng popularity")
    vectors = encode_with_cache(encoder, inputs, "query", cache_dir)
    if not np.isfinite(vectors).all():
        raise ArtifactError("embedding context có NaN/inf")
    return vectors


def predict_exam(config_path: str | Path, test_dir: str | Path, *, bundle_dir: Path | None = None,
                 out_dir: Path | None = None, cache_dir: Path | None = None, popularity_only: bool = False,
                 allow_missing_images: bool = False) -> ExamResult:
    """Đường ngày thi. Ghi và kiểm tra file dự phòng trước, để lỗi GPU hay ảnh vẫn còn file để nộp."""
    marks = [("", time.perf_counter())]
    cfg = load_config(config_path)
    base, k = Path(cfg["data"]["out_dir"]), int(cfg["retrieval"]["top_k"])
    out_dir = Path(out_dir or base / "exam")
    for stale in (out_dir, out_dir / "du_phong_popularity"):  # lượt này lỗi thì không nộp nhầm file của lượt trước
        (stale / ZIP_NAME).unlink(missing_ok=True)
    bundle, exam = load_bundle(bundle_dir or base / BUNDLE_DIR_NAME), load_exam_contexts(test_dir)
    fallback_path, report = _write_popularity(out_dir / "du_phong_popularity", exam, bundle, k)
    marks.append(("nạp gói thi + file dự phòng", time.perf_counter()))
    print(f"{len(exam.contexts)} context. File dự phòng HỢP LỆ: {fallback_path}", flush=True)

    zip_path = fallback_path
    if not popularity_only:
        encoder = build_encoder(cfg["encoder"])
        if encoder.fingerprint != bundle.encoder_fingerprint:
            raise ArtifactError(f"encoder khác: gói thi dùng {bundle.encoder_fingerprint}, hiện tại {encoder.fingerprint}")
        missing = missing_images(exam)
        if missing and not allow_missing_images:
            raise ArtifactError(f"thiếu {len(missing)} ảnh, ví dụ {missing[:5]}; "
                                "nếu đề thật sự thiếu ảnh thì thêm --allow-missing-images")
        if missing:
            print(f"CẢNH BÁO: bỏ {len(missing)} ảnh không có trên đĩa: {missing[:5]}")
        contexts = _encode_exam(without_images(exam, missing), encoder, Path(cache_dir or out_dir / "emb_cache"))
        marks.append(("encode context", time.perf_counter()))
        top = top_k_indices(score_bundle(bundle, contexts), k)
        rankings = {c.context_id: tuple(bundle.filenames[i] for i in row) for c, row in zip(exam.contexts, top)}
        zip_path, report = _write_checked(rankings, out_dir, exam, bundle, k)
        marks.append(("chấm điểm + ghi + kiểm tra", time.perf_counter()))
    timings = {name: end - start for (_, start), (name, end) in zip(marks, marks[1:])}
    return ExamResult(zip_path, fallback_path, report, len(exam.contexts), timings)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo submission.zip cho context test")
    exam = parser.add_argument_group("ngày thi")
    exam.add_argument("--test-dir", type=Path, help="thư mục đề (hoặc file .jsonl); có thì dùng mô hình cuối 3 seed")
    exam.add_argument("--bundle", type=Path, help=f"gói thi, mặc định <data.out_dir>/{BUNDLE_DIR_NAME}")
    exam.add_argument("--out", type=Path, help="nơi ghi file nộp, mặc định <data.out_dir>/exam")
    exam.add_argument("--cache-dir", type=Path, help="cache embedding context, mặc định <out>/emb_cache")
    exam.add_argument("--popularity-only", action="store_true", help="chỉ tạo file dự phòng, không cần GPU")
    exam.add_argument("--allow-missing-images", action="store_true", help="bỏ qua ảnh đề bị thiếu, vẫn dùng text")
    parser.add_argument("--config", required=True)
    parser.add_argument("--answers", type=Path, default=None, help="chỉ data giả: file đáp án để tự chấm")
    args = parser.parse_args()
    if args.test_dir:
        if args.answers:
            parser.error("--answers chỉ dùng cho data giả; chấm gói B bằng scripts/check_exam_pipeline.py")
        exam_result = predict_exam(
            args.config, args.test_dir, bundle_dir=args.bundle, out_dir=args.out, cache_dir=args.cache_dir,
            popularity_only=args.popularity_only, allow_missing_images=args.allow_missing_images)
        for name, seconds in exam_result.timings.items():
            print(f"  {name}: {seconds:.1f} giây")
        print(f"HỢP LỆ: {exam_result.zip_path} ({exam_result.n_contexts} context)")
        return
    result = predict(args.config, args.answers)
    print(f"HỢP LỆ: {result.zip_path} ({result.seconds:.1f} giây)")


if __name__ == "__main__":
    main()
