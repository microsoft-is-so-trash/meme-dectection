"""Sinh chữ trong ảnh (OCR) + mô tả cho mọi meme bằng Qwen3-VL-4B-Instruct, chạy trên Kaggle.

Input: config context_ab. Output: JSONL {sha, raw}, ghi dần sau mỗi batch nên bị ngắt thì chạy lại là tiếp tục.
Nguồn model: https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct (Apache-2.0), đóng băng, không train.
Vì sao phóng ảnh lên ~512×512: meme gốc chỉ khoảng 228×213 px, để nguyên thì chữ quá nhỏ để đọc.
Chạy 2 GPU: --shard 0/2 và --shard 1/2, mỗi tiến trình một CUDA_VISIBLE_DEVICES.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.encode import prepare  # noqa: E402
from src.meme_text import PROMPT, parse_reply  # noqa: E402

MODEL_ID = "Qwen/Qwen3-VL-4B-Instruct"
TARGET_PIXELS = 512 * 512
MAX_ASPECT = 8.0
MAX_NEW_TOKENS = 220


def load_image(path: Path) -> Image.Image:
    with Image.open(path) as raw:
        image = raw.convert("RGBA")
    canvas = Image.new("RGB", image.size, "white")
    canvas.paste(image, mask=image.getchannel("A"))
    w, h = canvas.size
    if max(w, h) / min(w, h) > MAX_ASPECT:  # ảnh quá dài: đệm trắng để không vượt giới hạn của model
        side = int(max(w, h) / MAX_ASPECT)
        padded = Image.new("RGB", (max(w, side), max(h, side)), "white")
        padded.paste(canvas)
        canvas, (w, h) = padded, padded.size
    scale = (TARGET_PIXELS / (w * h)) ** 0.5
    return canvas.resize((max(32, round(w * scale)), max(32, round(h * scale))), Image.Resampling.BICUBIC)


def generate(model, processor, images: list[Image.Image]) -> list[str]:
    chats = [[{"role": "user", "content": [{"type": "image", "image": im}, {"type": "text", "text": PROMPT}]}]
             for im in images]
    texts = [processor.apply_chat_template(c, tokenize=False, add_generation_prompt=True) for c in chats]
    batch = processor(text=texts, images=[[im] for im in images], padding=True, return_tensors="pt").to(model.device)
    with torch.inference_mode():
        out = model.generate(**batch, max_new_tokens=MAX_NEW_TOKENS, do_sample=False)
    return processor.batch_decode(out[:, batch["input_ids"].shape[1]:], skip_special_tokens=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="OCR + mô tả meme bằng VLM")
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--limit", type=int, default=0, help="chỉ chạy N meme đầu của phần này (chạy thử)")
    args = parser.parse_args()
    part, total = map(int, args.shard.split("/"))

    prep = prepare(args.config)
    entries = prep.table.entries[part::total]
    if args.limit:
        entries = entries[:args.limit]
    done = set()
    if args.out.is_file():
        done = {json.loads(line)["sha"] for line in args.out.read_text(encoding="utf-8").splitlines() if line.strip()}
    todo = [e for e in entries if e.sha not in done]
    print(f"[{args.shard}] {len(todo)} meme cần làm, {len(done)} đã có", flush=True)

    from transformers import AutoModelForImageTextToText, AutoProcessor

    processor = AutoProcessor.from_pretrained(MODEL_ID)
    processor.tokenizer.padding_side = "left"
    model = AutoModelForImageTextToText.from_pretrained(MODEL_ID, dtype=torch.float16, attn_implementation="sdpa")
    model = model.to("cuda").eval()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    start, failed, size, i = time.perf_counter(), 0, args.batch, 0
    with args.out.open("a", encoding="utf-8") as sink:
        while i < len(todo):
            chunk = todo[i:i + size]
            try:
                replies = generate(model, processor, [load_image(prep.dataset.media_root / e.filename) for e in chunk])
            except torch.cuda.OutOfMemoryError:
                if size == 1:
                    raise
                torch.cuda.empty_cache()
                size = max(1, size // 2)
                print(f"[{args.shard}] tràn bộ nhớ, giảm batch còn {size}", flush=True)
                continue
            for entry, raw in zip(chunk, replies):
                failed += parse_reply(raw) is None
                sink.write(json.dumps({"sha": entry.sha, "raw": raw}, ensure_ascii=False) + "\n")
            sink.flush()
            i += len(chunk)
            if (i // size) % 10 == 0 or i == len(todo):
                speed = i / (time.perf_counter() - start)
                print(f"[{args.shard}] {i}/{len(todo)} | {speed:.2f} meme/s | còn ~{(len(todo) - i) / speed / 60:.0f} phút"
                      f" | không đọc được JSON: {failed}", flush=True)


if __name__ == "__main__":
    main()
