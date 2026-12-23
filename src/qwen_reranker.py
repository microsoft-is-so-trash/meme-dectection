"""Reranker thật: Qwen3-VL-Reranker-2B (đóng băng) chấm từng cặp (context, meme).

Input: EncoderInput của context và của meme. Output: logit "yes" trừ "no" mỗi cặp, cao = hợp hơn.
Nguồn: https://huggingface.co/Qwen/Qwen3-VL-Reranker-2B (Apache-2.0). Mẫu hội thoại, đệm trái và cách lấy điểm ở
token cuối viết lại theo scripts/qwen3_vl_reranker.py trong repo đó.
Vì sao khác encoder: encoder nén context và meme thành hai vector riêng, reranker đọc cả hai cùng lúc nên so khớp
kỹ hơn, đổi lại phải chạy model một lần cho mỗi cặp, chỉ dùng được trên danh sách ứng viên ngắn.
Lưu logit thay vì sigmoid để các điểm gần 0 hoặc 1 không bị dồn thành bằng nhau.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image

from src.inputs import EncoderInput

MODEL_ID = "Qwen/Qwen3-VL-Reranker-2B"
SYSTEM = ('Judge whether the Document meets the requirements based on the Query and the Instruct provided. '
          'Note that the answer can only be "yes" or "no".')
INSTRUCTION = ("Given a Vietnamese social media post, its parent comment and attached images, "
               "retrieve a meme image that would be a fitting reply.")
IMAGE_PATCH_SIZE = 16
MIN_PIXELS = 4 * 32 * 32
IMAGE_CACHE = 512


@dataclass(frozen=True)
class RerankSettings:
    max_query_pixels: int = 196 * 32 * 32  # ~196 token mỗi ảnh context: ảnh này lặp lại ở mọi cặp nên phải nhỏ
    max_doc_pixels: int = 256 * 32 * 32
    max_query_chars: int = 1500  # context dài nhất khoảng 2.300 token; cắt để thời gian mỗi cặp ổn định
    dtype: str = "float16"


@lru_cache(maxsize=IMAGE_CACHE)
def _open(path: Path) -> Image.Image:
    with Image.open(path) as raw:
        image = raw.convert("RGBA")
    canvas = Image.new("RGB", image.size, "white")
    canvas.paste(image, mask=image.getchannel("A"))
    return canvas


def _content(item: EncoderInput, max_pixels: int, max_chars: int | None) -> list[dict]:
    parts: list[dict] = [{"type": "image", "image": _open(p), "min_pixels": MIN_PIXELS, "max_pixels": max_pixels}
                         for p in item.image_paths]
    text = item.text if max_chars is None else item.text[:max_chars]
    if text:
        parts.append({"type": "text", "text": text})
    return parts or [{"type": "text", "text": "NULL"}]


def build_pair(query: EncoderInput, doc: EncoderInput, settings: RerankSettings,
               instruction: str = INSTRUCTION) -> list[dict]:
    return [
        {"role": "system", "content": [{"type": "text", "text": SYSTEM}]},
        {"role": "user", "content": [
            {"type": "text", "text": f"<Instruct>: {instruction}"},
            {"type": "text", "text": "<Query>:"}, *_content(query, settings.max_query_pixels, settings.max_query_chars),
            {"type": "text", "text": "\n<Document>:"}, *_content(doc, settings.max_doc_pixels, None),
        ]},
    ]


class QwenReranker:
    def __init__(self, model, processor, settings: RerankSettings) -> None:
        import torch

        vocab = processor.tokenizer.get_vocab()
        head = model.lm_head.weight.detach()
        self._direction = (head[vocab["yes"]].float() - head[vocab["no"]].float())
        self._body = model.model
        self._processor = processor
        self._torch = torch
        self.settings = settings

    @classmethod
    def load(cls, settings: RerankSettings = RerankSettings(), model_id: str = MODEL_ID) -> QwenReranker:
        import torch
        from transformers import AutoProcessor, Qwen3VLForConditionalGeneration

        device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = getattr(torch, settings.dtype) if device == "cuda" else torch.float32
        model = Qwen3VLForConditionalGeneration.from_pretrained(model_id, dtype=dtype, attn_implementation="sdpa")
        processor = AutoProcessor.from_pretrained(model_id, padding_side="left")
        return cls(model.to(device).eval(), processor, settings)

    def _score_batch(self, pairs: Sequence[list[dict]]) -> list[float]:
        from qwen_vl_utils import process_vision_info

        torch = self._torch
        texts = [self._processor.apply_chat_template(p, tokenize=False, add_generation_prompt=True) for p in pairs]
        images, _ = process_vision_info(list(pairs), image_patch_size=IMAGE_PATCH_SIZE)
        batch = self._processor(text=texts, images=images, padding=True, do_resize=False, return_tensors="pt")
        batch = batch.to(self._body.device)
        with torch.inference_mode():
            last = self._body(**batch, use_cache=False).last_hidden_state[:, -1]
            return (last.float() @ self._direction.to(last.device)).cpu().tolist()

    def score(self, query: EncoderInput, docs: Sequence[EncoderInput], batch_size: int = 16,
              instruction: str = INSTRUCTION) -> list[float]:
        """Điểm của từng meme với một context; tràn bộ nhớ GPU thì giảm nửa batch và thử lại."""
        torch, out, size = self._torch, [], batch_size
        while len(out) < len(docs):
            chunk = docs[len(out):len(out) + size]
            try:
                out += self._score_batch([build_pair(query, d, self.settings, instruction) for d in chunk])
            except torch.cuda.OutOfMemoryError:
                if size == 1:
                    raise
                torch.cuda.empty_cache()
                size = max(1, size // 2)
        return out
