"""Các cách hạn chế học vẹt cho dual-encoder: weight decay, dropout, giảm learning rate dần, trung bình trọng số.

Input: FoldData, DualEncoderConfig, RegOptions, thiết bị (cpu/cuda). Output: trọng số sau từng epoch của một lượt train
trên toàn bộ phần train, để chấm nhiều mức epoch và lấy trung bình trọng số mà không phải train lại.
Mặc định của RegOptions cho đúng bản gốc. Khởi tạo và thứ tự batch sinh trên CPU, nên GPU và CPU đi cùng một đường.
Tách khỏi src/dual_encoder.py vì file đó thuộc mô hình đi thi.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

import torch
import torch.nn.functional as F

from src.baselines import FoldData
from src.dual_encoder import MAX_TAU, MIN_TAU, DualEncoder, DualEncoderConfig, info_nce_loss

State = Mapping[str, torch.Tensor]


@dataclass(frozen=True)
class RegOptions:
    weight_decay: float | None = None  # None: theo config gốc (1e-4)
    dropout: float = 0.0  # trên vector đưa vào phần hiệu chỉnh của adapter, đường tắt x giữ nguyên
    cosine_epochs: int | None = None  # learning rate giảm theo cosine về 0 sau số epoch này; None: giữ nguyên


def lr_scale(step: int, total: int) -> float:
    return 0.5 * (1 + math.cos(math.pi * min(step / total, 1.0)))


def _tower(adapter: torch.nn.Module, x: torch.Tensor, dropout: float) -> torch.Tensor:
    if not dropout:
        return adapter(x)
    return F.normalize(x + adapter.up(F.dropout(adapter.down(F.dropout(x, dropout)), dropout)), dim=-1)


def train_snapshots(fold: FoldData, cfg: DualEncoderConfig, options: RegOptions, epochs: int, device: str) -> list[State]:
    """Trọng số sau epoch 1..epochs (train đủ `epochs`, hoặc dừng ở cosine_epochs nếu ngắn hơn)."""
    if options.weight_decay is not None:
        cfg = replace(cfg, weight_decay=options.weight_decay)
    torch.manual_seed(cfg.seed)
    gen = torch.Generator().manual_seed(cfg.seed)
    model = DualEncoder(fold.train_contexts.shape[1], cfg).to(device)
    x, y, memes = (torch.as_tensor(a, device=device) for a in (fold.train_contexts, fold.train_meme_idx, fold.memes))
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    epochs = min(epochs, options.cosine_epochs or epochs)
    total, step, states = epochs * math.ceil(len(x) / cfg.batch_size), 0, []
    for _ in range(epochs):
        order = torch.randperm(len(x), generator=gen)
        for start in range(0, len(x), cfg.batch_size):
            batch = order[start:start + cfg.batch_size].to(device)
            if options.cosine_epochs:
                for group in optimizer.param_groups:
                    group["lr"] = cfg.lr * lr_scale(step, total)
            step += 1
            if len(batch) < 2:
                continue
            col_ids = torch.cat([y[batch], torch.randint(0, len(memes), (cfg.n_random_negatives,), generator=gen).to(device)])
            loss = info_nce_loss(_tower(model.context_tower, x[batch], options.dropout),
                                 _tower(model.meme_tower, memes[col_ids], options.dropout), y[batch], col_ids, model.tau)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            with torch.no_grad():
                model.log_tau.clamp_(math.log(MIN_TAU), math.log(MAX_TAU))
        states.append({k: v.detach().clone() for k, v in model.state_dict().items()})
    return states


def average_states(states: Sequence[State]) -> State:
    if not states:
        raise ValueError("cần ít nhất một bộ trọng số để lấy trung bình")
    return {k: torch.stack([s[k] for s in states]).mean(dim=0) for k in states[0]}


def load_state(state: State, dim: int, cfg: DualEncoderConfig, device: str) -> DualEncoder:
    model = DualEncoder(dim, cfg).to(device)
    model.load_state_dict(state)
    return model.eval()
