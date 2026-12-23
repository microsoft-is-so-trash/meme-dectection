"""Encoder thật: Qwen3-VL-Embedding-2B (đóng băng), dùng cho cả tháp context và tháp meme.

Input: EncoderInput (text + ảnh), vai trò query/document. Output: ma trận (N, 2048) chuẩn hoá L2.
Nguồn: model https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B (Apache-2.0). Cách dựng hội thoại,
pooling token cuối theo attention mask và chuẩn hoá L2 viết lại theo
https://github.com/QwenLM/Qwen3-VL-Embedding/blob/main/src/models/qwen3_vl_embedding.py (Apache-2.0).
Vì sao nạp model lười (lazy): nếu embedding đã có trong cache thì không cần nạp model 2B.
Khác bản gốc: không nuốt lỗi xử lý ảnh (bản gốc thay bằng "NULL"), lỗi phải hiện ra để sửa.
Chạy trên RTX 4090: bfloat16 + sdpa (configs/rtx4090.yaml). Đổi dtype thì fingerprint đổi, nên embedding fp16 encode
trên Kaggle không bị dùng lẫn với embedding bf16.
"""

from __future__ import annotations

import hashlib
import logging
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

from src.inputs import EncoderInput

logger = logging.getLogger(__name__)

DEFAULT_INSTRUCTION = "Represent the user's input."
IMAGE_PATCH_SIZE = 16
MAX_ASPECT_RATIO = 200  # smart_resize của Qwen báo lỗi khi cạnh dài/cạnh ngắn vượt mức này
LOG_EVERY_BATCHES = 50


@dataclass(frozen=True)
class QwenSettings:
    model_id: str
    dtype: str
    attn_implementation: str
    min_pixels: int
    max_pixels: int
    max_length: int
    batch_size_query: int
    batch_size_document: int
    dim: int
    query_instruction: str
    doc_instruction: str

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any]) -> QwenSettings:
        return cls(
            model_id=cfg["model_id"], dtype=cfg.get("dtype", "float16"),
            attn_implementation=cfg.get("attn_implementation", "sdpa"),
            min_pixels=int(cfg.get("min_pixels", 4096)), max_pixels=int(cfg.get("max_pixels", 401408)),
            max_length=int(cfg.get("max_length", 512)),
            batch_size_query=int(cfg.get("batch_size_context", 8)),
            batch_size_document=int(cfg.get("batch_size_meme", 16)),
            dim=int(cfg.get("dim", 2048)),
            query_instruction=normalize_instruction(cfg.get("query_instruction", "")),
            doc_instruction=normalize_instruction(cfg.get("doc_instruction", "")),
        )

    @property
    def fingerprint(self) -> str:
        """Chỉ gồm các tham số làm đổi embedding (batch size không làm đổi kết quả)."""
        parts = [self.model_id, self.dtype, self.attn_implementation, self.min_pixels, self.max_pixels,
                 self.max_length, self.query_instruction, self.doc_instruction]
        digest = hashlib.sha256("|".join(map(str, parts)).encode("utf-8")).hexdigest()[:12]
        return f"qwen3vl-emb-{self.model_id.split('/')[-1]}-{digest}"


def normalize_instruction(instruction: str) -> str:
    """Như bản gốc: bỏ khoảng trắng, thêm dấu chấm nếu ký tự cuối không phải dấu câu."""
    instruction = (instruction or "").strip()
    if not instruction:
        return DEFAULT_INSTRUCTION
    if not unicodedata.category(instruction[-1]).startswith("P"):
        instruction += "."
    return instruction


def drop_degenerate_images(item: EncoderInput) -> EncoderInput:
    """Bỏ ảnh quá hẹp (gói A có ảnh 1×225 px, không có nội dung) vì Qwen không nhận; có ghi log."""
    kept = []
    for path, key in zip(item.image_paths, item.image_keys):
        with Image.open(path) as image:
            width, height = image.size
        if max(width, height) / min(width, height) >= MAX_ASPECT_RATIO:
            logger.warning("Bỏ ảnh quá hẹp %s (%d×%d)", path, width, height)
            continue
        kept.append((path, key))
    if len(kept) == len(item.image_paths):
        return item
    return EncoderInput(item.text, tuple(p for p, _ in kept), tuple(k for _, k in kept))


def build_conversation(item: EncoderInput, instruction: str, min_pixels: int, max_pixels: int) -> list[dict]:
    """Hội thoại kiểu chat: system = instruction; user = các ảnh trước, text sau (thứ tự như bản gốc)."""
    content: list[dict] = [
        {"type": "image", "image": f"file://{path}", "min_pixels": min_pixels, "max_pixels": max_pixels}
        for path in item.image_paths
    ]
    if item.text:
        content.append({"type": "text", "text": item.text})
    if not content:
        content.append({"type": "text", "text": "NULL"})
    return [{"role": "system", "content": [{"type": "text", "text": instruction}]},
            {"role": "user", "content": content}]


def _load(settings: QwenSettings):
    """Nạp processor + model (chỉ phần Qwen3VLModel, không có LM head) lên GPU; không có GPU phù hợp thì dừng."""
    import torch
    from transformers.models.qwen3_vl.modeling_qwen3_vl import Qwen3VLModel, Qwen3VLPreTrainedModel
    from transformers.models.qwen3_vl.processing_qwen3_vl import Qwen3VLProcessor

    from src.gpu import require_gpu

    class Qwen3VLForEmbedding(Qwen3VLPreTrainedModel):
        def __init__(self, config) -> None:
            super().__init__(config)
            self.model = Qwen3VLModel(config)
            self.post_init()

        def forward(self, **inputs):
            return self.model(**inputs).last_hidden_state

    require_gpu()  # bản 4090 không lùi về CPU
    device, dtype = torch.device("cuda"), getattr(torch, settings.dtype)
    model = Qwen3VLForEmbedding.from_pretrained(
        settings.model_id, dtype=dtype, attn_implementation=settings.attn_implementation
    ).to(device).eval()
    processor = Qwen3VLProcessor.from_pretrained(settings.model_id, padding_side="right")
    logger.info("Đã nạp %s trên %s (%s)", settings.model_id, device, dtype)
    return model, processor


class QwenVLEmbedder:
    def __init__(self, settings: QwenSettings) -> None:
        self.settings = settings
        self.dim = settings.dim
        self._model = None
        self._processor = None

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any]) -> QwenVLEmbedder:
        return cls(QwenSettings.from_config(cfg))

    @property
    def fingerprint(self) -> str:
        return self.settings.fingerprint

    def _encode_batch(self, items: Sequence[EncoderInput], instruction: str) -> np.ndarray:
        import torch
        import torch.nn.functional as F
        from qwen_vl_utils.vision_process import process_vision_info

        s = self.settings
        conversations = [build_conversation(drop_degenerate_images(i), instruction, s.min_pixels, s.max_pixels) for i in items]
        text = self._processor.apply_chat_template(conversations, add_generation_prompt=True, tokenize=False)
        images, _, _ = process_vision_info(
            conversations, image_patch_size=IMAGE_PATCH_SIZE, return_video_metadata=True, return_video_kwargs=True
        )
        batch = self._processor(text=text, images=images, truncation=True, max_length=s.max_length,
                                padding=True, do_resize=False, return_tensors="pt")
        batch = {k: v.to(self._model.device) for k, v in batch.items()}
        with torch.inference_mode():
            hidden = self._model(**batch)
        mask = batch["attention_mask"]
        last = mask.shape[1] - mask.flip(dims=[1]).argmax(dim=1) - 1
        pooled = hidden[torch.arange(hidden.shape[0], device=hidden.device), last]
        return F.normalize(pooled.float(), p=2, dim=-1).cpu().numpy()

    def encode(self, inputs: Sequence[EncoderInput], role: str) -> np.ndarray:
        """Encode theo batch; gặp tràn bộ nhớ GPU thì giảm nửa batch và thử lại."""
        import torch

        if self._model is None:
            self._model, self._processor = _load(self.settings)
        s = self.settings
        instruction = s.query_instruction if role == "query" else s.doc_instruction
        batch_size = s.batch_size_query if role == "query" else s.batch_size_document
        out: list[np.ndarray] = []
        start = 0
        while start < len(inputs):
            chunk = inputs[start:start + batch_size]
            try:
                out.append(self._encode_batch(chunk, instruction))
            except torch.cuda.OutOfMemoryError:
                if batch_size == 1:
                    raise
                torch.cuda.empty_cache()
                batch_size = max(1, batch_size // 2)
                logger.warning("Tràn bộ nhớ GPU, giảm batch còn %d", batch_size)
                continue
            start += len(chunk)
            if len(out) % LOG_EVERY_BATCHES == 0:
                logger.info("%s: đã encode %d/%d", role, start, len(inputs))
        vectors = np.concatenate(out) if out else np.zeros((0, self.dim), dtype=np.float32)
        if vectors.shape[1] != self.dim:
            raise ValueError(f"model trả về {vectors.shape[1]} chiều, config ghi dim={self.dim}")
        return vectors.astype(np.float32)
