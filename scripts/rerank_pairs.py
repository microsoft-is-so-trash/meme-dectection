"""Chấm điểm các cặp (context, meme ứng viên) bằng Qwen3-VL-Reranker-2B, chạy trên Kaggle.

Input: config + candidates.npz từ make_rerank_candidates.py. Output: JSONL {key, scores}, ghi sau mỗi query nên bị
ngắt thì chạy lại là tiếp tục. --check chạy ví dụ chữ của model card trước để chắc code dựng đúng input.
2 GPU: --shard 0/2 và 1/2. --max-minutes: dừng êm khi hết giờ; query A đã xáo ngẫu nhiên nên phần đã chấm vẫn dùng được.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.encode import prepare  # noqa: E402
from src.inputs import EncoderInput, context_input  # noqa: E402
from src.qwen_embedder import drop_degenerate_images  # noqa: E402
from src.qwen_reranker import QwenReranker  # noqa: E402

CARD_INSTRUCTION = "Retrieve images or text relevant to the user's query."
CARD_QUERY = "A woman playing with her dog on a beach at sunset."
CARD_DOC = ("A woman shares a joyful moment with her golden retriever on a sun-drenched beach at sunset, as the dog "
            "offers its paw in a heartwarming display of companionship and trust.")
CARD_SCORE, CARD_TOLERANCE = 0.8613, 0.03
LOG_EVERY = 5


def check_model_card(model: QwenReranker) -> None:
    logit = model.score(EncoderInput(CARD_QUERY, (), ()), [EncoderInput(CARD_DOC, (), ())], instruction=CARD_INSTRUCTION)[0]
    got = 1 / (1 + np.exp(-logit))
    print(f"ví dụ model card: {got:.4f} (công bố {CARD_SCORE})", flush=True)
    if abs(got - CARD_SCORE) > CARD_TOLERANCE:
        raise RuntimeError("điểm lệch model card: input dựng sai hoặc phiên bản thư viện khác")


def load_inputs(config: str, keys: list[str]) -> tuple[dict[str, EncoderInput], dict[str, EncoderInput]]:
    prep = prepare(config)
    root = prep.dataset.media_root
    contexts = {f"A:{o.occurrence_id}": o.context for o in prep.dataset.occurrences}
    contexts |= {f"B:{c.context_id}": c for c in prep.dataset.test_contexts}
    queries = {k: drop_degenerate_images(context_input(contexts[k], root, prep.hasher)) for k in keys}
    memes = {e.sha: EncoderInput("", (root / e.filename,), (e.sha,)) for e in prep.table.entries}
    return queries, memes


def read_done(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return {json.loads(line)["key"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Chấm cặp bằng Qwen3-VL-Reranker-2B")
    parser.add_argument("--config", required=True)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--limit", type=int, default=0, help="chỉ chấm N query đầu của phần này (chạy thử)")
    parser.add_argument("--max-minutes", type=float, default=0, help="0 = không giới hạn")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    part, total = map(int, args.shard.split("/"))
    with np.load(args.candidates) as saved:
        keys, shas, memes_of = saved["keys"].tolist(), saved["shas"].tolist(), saved["memes"]
    rows = list(range(len(keys)))[part::total]
    if args.limit:
        rows = rows[:args.limit]
    done = read_done(args.out)
    todo = [r for r in rows if keys[r] not in done]
    queries, memes = load_inputs(args.config, [keys[r] for r in todo])
    model = QwenReranker.load()
    if args.check:
        check_model_card(model)
    print(f"[{args.shard}] {len(todo)} query cần chấm, {len(done)} đã có", flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    with args.out.open("a", encoding="utf-8") as sink:
        for n, r in enumerate(todo, 1):
            scores = model.score(queries[keys[r]], [memes[shas[m]] for m in memes_of[r]], args.batch)
            if not np.isfinite(scores).all():
                raise ValueError(f"{keys[r]}: điểm có NaN/inf, thử dtype float32")
            sink.write(json.dumps({"key": keys[r], "scores": [round(s, 4) for s in scores]}) + "\n")
            sink.flush()
            minutes = (time.perf_counter() - start) / 60
            if n % LOG_EVERY == 0 or n == len(todo):
                print(f"[{args.shard}] {n}/{len(todo)} query | {n * memes_of.shape[1] / minutes / 60:.1f} cặp/s | "
                      f"còn ~{minutes / n * (len(todo) - n):.0f} phút", flush=True)
            if args.max_minutes and minutes >= args.max_minutes:
                print(f"[{args.shard}] hết {args.max_minutes:.0f} phút, dừng ở {n}/{len(todo)} query", flush=True)
                break


if __name__ == "__main__":
    main()
