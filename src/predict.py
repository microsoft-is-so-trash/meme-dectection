"""Ngày thi: context test → điểm gộp → Top-20 không trùng SHA → submission.csv → submission.zip → validator.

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
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

from src.baselines import BASELINES, FoldData, knn_scores, top_k_indices
from src.data_io import thread_keys
from src.dual_encoder import DualEncoder, DualEncoderConfig
from src.encode import encode_prepared, prepare
from src.metrics import bootstrap_ci
from src.rank import FusionWeights, fuse
from src.submission import complete_ranking, write_submission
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
    by_name = {Path(p).name: sha for p, sha in table.sha_by_path.items()}
    hits = np.array([int(table.sha_of(a["meme_image"]) in {by_name[Path(f).name] for f in rankings[a["context_id"]]})
                     for a in answers])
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo submission.zip cho context test")
    parser.add_argument("--config", required=True)
    parser.add_argument("--answers", type=Path, default=None, help="chỉ data giả: file đáp án để tự chấm")
    args = parser.parse_args()
    result = predict(args.config, args.answers)
    print(f"HỢP LỆ: {result.zip_path} ({result.seconds:.1f} giây)")


if __name__ == "__main__":
    main()
