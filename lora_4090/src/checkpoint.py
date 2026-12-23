"""Lưu và đọc lại trạng thái train LoRA giữa chừng, để mất kết nối hay máy bị tắt không phải train lại từ đầu.

Input: Trainer của scripts/train_lora.py, số bước đã train, các tham số quyết định kết quả (settings).
Output: một file .pt chỉ gồm trọng số LoRA, temperature, trạng thái AdamW và GradScaler; trọng số gốc 2B không lưu lại.
Ghi ra file tạm rồi mới đổi tên: bị tắt giữa lúc ghi thì bản trước vẫn còn nguyên.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import torch


class CheckpointError(ValueError):
    """Checkpoint được tạo với tham số khác hoặc mô hình khác."""


def _trainable(trainer) -> dict[str, torch.nn.Parameter]:
    return {name: p for name, p in trainer.embedder.model.named_parameters() if p.requires_grad}


def save_checkpoint(path: Path, trainer, step: int, settings: Mapping[str, Any]) -> None:
    state = {"step": step, "settings": dict(settings), "log_tau": trainer.log_tau.detach().cpu(),
             "params": {name: p.detach().cpu() for name, p in _trainable(trainer).items()},
             "optimizer": trainer.optimizer.state_dict(), "scaler": trainer.scaler.state_dict()}
    temporary = path.with_suffix(".tmp")
    torch.save(state, temporary)
    os.replace(temporary, path)


def load_checkpoint(path: Path, trainer, settings: Mapping[str, Any]) -> int:
    """Nạp trạng thái vào trainer, trả về số bước đã train."""
    saved = torch.load(path, map_location="cpu", weights_only=True)
    if saved["settings"] != dict(settings):
        changed = {k: (saved["settings"].get(k), settings.get(k)) for k in {*saved["settings"], *settings}
                   if saved["settings"].get(k) != settings.get(k)}
        raise CheckpointError(f"{path}: tham số khác lần train trước (cũ, mới): {changed}. "
                              "Dùng lại tham số cũ, hoặc đổi --out để train lượt mới")
    params = _trainable(trainer)
    if params.keys() != saved["params"].keys():
        raise CheckpointError(f"{path}: danh sách trọng số LoRA không khớp với mô hình hiện tại")
    with torch.no_grad():
        for name, param in params.items():
            param.copy_(saved["params"][name])
        trainer.log_tau.copy_(saved["log_tau"])
    trainer.optimizer.load_state_dict(saved["optimizer"])
    trainer.scaler.load_state_dict(saved["scaler"])
    return int(saved["step"])
