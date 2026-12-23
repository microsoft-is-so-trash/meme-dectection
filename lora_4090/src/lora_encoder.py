"""Qwen3-VL-Embedding-2B gắn LoRA để fine-tune trên cặp context-meme (Cổng 3 của hướng 4), chạy trên RTX 4090.

Input: EncoderInput + vai trò. Output: vector chuẩn hoá L2, dựng input giống hệt src/qwen_embedder.py để so được với
encoder đóng băng. Hạng 32, alpha 32, các lớp q/k/v/up/down/gate_proj theo https://github.com/QwenLM/Qwen3-VL-Embedding;
các tên này chỉ có ở phần ngôn ngữ nên phần đọc ảnh được giữ nguyên.
Trọng số gốc và autocast dùng encoder.dtype trong config (4090: bfloat16, không cần GradScaler), trọng số LoRA fp32.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch
import torch.nn.functional as F

from src.inputs import EncoderInput
from src.qwen_embedder import IMAGE_PATCH_SIZE, QwenSettings, _load, build_conversation, drop_degenerate_images

LORA_TARGETS = ("q_proj", "k_proj", "v_proj", "up_proj", "down_proj", "gate_proj")


def add_lora(model: torch.nn.Module, rank: int = 32, alpha: int = 32, grad_checkpoint: bool = True) -> torch.nn.Module:
    from peft import LoraConfig, get_peft_model

    model = get_peft_model(model, LoraConfig(r=rank, lora_alpha=alpha, lora_dropout=0.0, target_modules=list(LORA_TARGETS)))
    for name, param in model.named_parameters():
        if param.requires_grad:
            if "visual" in name:
                raise ValueError(f"LoRA gắn nhầm vào phần đọc ảnh: {name}")
            param.data = param.data.float()  # cập nhật nhỏ ở fp32 mới không bị làm tròn mất
    if grad_checkpoint:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    return model


def pool_last(hidden: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """Vector của token cuối không phải padding, chuẩn hoá L2, luôn ở fp32."""
    last = mask.shape[1] - mask.flip(dims=[1]).argmax(dim=1) - 1
    return F.normalize(hidden[torch.arange(len(hidden), device=hidden.device), last].float(), p=2, dim=-1)


class LoraEmbedder:
    def __init__(self, settings: QwenSettings, rank: int = 32, alpha: int = 32, grad_checkpoint: bool = True) -> None:
        self.settings = settings
        model, self.processor = _load(settings)
        self.model = add_lora(model, rank, alpha, grad_checkpoint)
        self.device = next(self.model.parameters()).device
        self.amp_dtype = getattr(torch, settings.dtype)

    @property
    def needs_scaler(self) -> bool:
        """Chỉ fp16 mới cần GradScaler; bf16 có dải số rộng như fp32."""
        return self.amp_dtype == torch.float16

    def prepare(self, items: Sequence[EncoderInput], role: str) -> dict[str, torch.Tensor]:
        """Xử lý ảnh và chữ trên CPU; kết quả dùng lại được cho cả hai lượt của GradCache."""
        from qwen_vl_utils.vision_process import process_vision_info

        s = self.settings
        instruction = s.query_instruction if role == "query" else s.doc_instruction
        talks = [build_conversation(drop_degenerate_images(i), instruction, s.min_pixels, s.max_pixels) for i in items]
        text = self.processor.apply_chat_template(talks, add_generation_prompt=True, tokenize=False)
        images, _, _ = process_vision_info(talks, image_patch_size=IMAGE_PATCH_SIZE, return_video_metadata=True,
                                           return_video_kwargs=True)
        return dict(self.processor(text=text, images=images, truncation=True, max_length=s.max_length, padding=True,
                                   do_resize=False, return_tensors="pt"))

    def embed(self, batch: dict[str, torch.Tensor]) -> torch.Tensor:
        batch = {k: v.to(self.device) for k, v in batch.items()}
        with torch.autocast(self.device.type, dtype=self.amp_dtype):
            hidden = self.model(**batch, use_cache=False)
        return pool_last(hidden, batch["attention_mask"])

    def encode_all(self, items: Sequence[EncoderInput], role: str) -> np.ndarray:
        """Encode để chấm điểm: không giữ đồ thị, tràn bộ nhớ thì giảm nửa batch."""
        self.model.eval()
        size = self.settings.batch_size_query if role == "query" else self.settings.batch_size_document
        out, start = [], 0
        with torch.no_grad():
            while start < len(items):
                try:
                    out.append(self.embed(self.prepare(items[start:start + size], role)).cpu().numpy())
                except torch.cuda.OutOfMemoryError:
                    if size == 1:
                        raise
                    torch.cuda.empty_cache()
                    size //= 2
                    continue
                start += len(out[-1])
        return np.concatenate(out)
