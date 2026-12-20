"""Mô hình chính tầng 1: dual-encoder học bằng contrastive learning (InfoNCE) trên embedding đã cache.

Input: embedding context train + chỉ số meme đúng + khoá thread, embedding toàn bộ meme.
Output: mô hình đã train; điểm(context, meme) = cosine sau hai adapter.
Kiến trúc: encoder Qwen đóng băng; mỗi tháp thêm một ADAPTER RESIDUAL HẠNG THẤP
f(x) = normalize(x + B·A·x), B khởi tạo 0 ⇒ trước khi train mô hình đúng bằng zero-shot (B2),
train chỉ học phần hiệu chỉnh. Vì sao: data ít (vài nghìn cặp), nên bắt đầu từ zero-shot và học
ít tham số (2·d·rank) an toàn hơn chiếu thẳng 2048→256 từ ngẫu nhiên.
Loss InfoNCE hai chiều, τ học được; negative = meme của context khác trong batch + meme ngẫu nhiên;
cột nào CÙNG meme (cùng SHA) với dòng đang xét thì bị che (false negative).
Early stopping theo Recall@K trên 15% thread train tách riêng (không dùng fold val bên ngoài).
"""

from __future__ import annotations

import copy
import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.model_selection import GroupShuffleSplit
from torch import nn

from src.baselines import FoldData

INNER_VAL_FRACTION = 0.15
MIN_TAU, MAX_TAU = 0.01, 1.0
EVAL_CHUNK = 4096


@dataclass(frozen=True)
class DualEncoderConfig:
    rank: int = 256
    temperature: float = 0.05
    learn_temperature: bool = True
    batch_size: int = 512
    lr: float = 1e-3
    weight_decay: float = 1e-4
    max_epochs: int = 50
    patience: int = 5
    seed: int = 0
    n_random_negatives: int = 64
    k: int = 20

    @classmethod
    def from_config(cls, section: Mapping[str, Any], seed: int, k: int) -> DualEncoderConfig:
        return cls(
            rank=int(section["proj_dim"]), temperature=float(section["temperature"]),
            learn_temperature=bool(section["learn_temperature"]), batch_size=int(section["batch_size"]),
            lr=float(section["lr"]), weight_decay=float(section["weight_decay"]),
            max_epochs=int(section["max_epochs"]), patience=int(section["patience"]), seed=seed,
            n_random_negatives=int(section.get("n_random_negatives", 64)), k=k,
        )


class ResidualAdapter(nn.Module):
    def __init__(self, dim: int, rank: int) -> None:
        super().__init__()
        self.down = nn.Linear(dim, rank, bias=False)
        self.up = nn.Linear(rank, dim, bias=False)
        nn.init.zeros_(self.up.weight)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return F.normalize(x + self.up(self.down(x)), dim=-1)


class DualEncoder(nn.Module):
    def __init__(self, dim: int, cfg: DualEncoderConfig) -> None:
        super().__init__()
        self.context_tower = ResidualAdapter(dim, cfg.rank)
        self.meme_tower = ResidualAdapter(dim, cfg.rank)
        self.log_tau = nn.Parameter(torch.tensor(math.log(cfg.temperature)), requires_grad=cfg.learn_temperature)

    @property
    def tau(self) -> torch.Tensor:
        return self.log_tau.exp()

    def score(self, contexts: torch.Tensor, memes: torch.Tensor) -> torch.Tensor:
        return self.context_tower(contexts) @ self.meme_tower(memes).T


def info_nce_loss(ctx: torch.Tensor, cols: torch.Tensor, row_ids: torch.Tensor, col_ids: torch.Tensor,
                  tau: torch.Tensor) -> torch.Tensor:
    """InfoNCE hai chiều. Cột i (i < số dòng) là positive của dòng i; các cột còn lại là negative,
    trừ cột có cùng meme id với dòng (false negative) → bị che bằng -inf."""
    n_rows = ctx.shape[0]
    logits = ctx @ cols.T / tau
    same = row_ids[:, None] == col_ids[None, :]
    same[torch.arange(n_rows), torch.arange(n_rows)] = False
    logits = logits.masked_fill(same, float("-inf"))
    target = torch.arange(n_rows, device=ctx.device)
    context_to_meme = F.cross_entropy(logits, target)
    meme_to_context = F.cross_entropy(logits[:, :n_rows].T, target)
    return (context_to_meme + meme_to_context) / 2


@dataclass(frozen=True)
class EpochLog:
    epoch: int
    loss: float
    val_recall: float


@dataclass(frozen=True)
class TrainedDualEncoder:
    model: DualEncoder
    best_epoch: int
    best_val_recall: float
    history: tuple[EpochLog, ...]
    cfg: DualEncoderConfig

    def score(self, contexts: np.ndarray, memes: np.ndarray) -> np.ndarray:
        return _score_numpy(self.model, contexts, memes)


def _score_numpy(model: DualEncoder, contexts: np.ndarray, memes: np.ndarray) -> np.ndarray:
    device = next(model.parameters()).device
    model.eval()
    with torch.no_grad():
        meme_vecs = model.meme_tower(torch.as_tensor(memes, device=device))
        parts = [model.context_tower(torch.as_tensor(contexts[i:i + EVAL_CHUNK], device=device)) @ meme_vecs.T
                 for i in range(0, len(contexts), EVAL_CHUNK)]
    return torch.cat(parts).cpu().numpy() if parts else np.zeros((0, len(memes)), dtype=np.float32)


def _recall(model: DualEncoder, contexts: np.ndarray, truth: np.ndarray, memes: np.ndarray, k: int) -> float:
    scores = _score_numpy(model, contexts, memes)
    top = np.argpartition(-scores, min(k, scores.shape[1]) - 1, axis=1)[:, :k]
    return float((top == truth[:, None]).any(axis=1).mean())


def _run_epoch(model, optimizer, x, y, memes_t, cfg, gen) -> float:
    model.train()
    perm = torch.randperm(len(x), generator=gen)
    losses = []
    for start in range(0, len(x), cfg.batch_size):
        batch = perm[start:start + cfg.batch_size].to(x.device)
        if len(batch) < 2:
            continue
        rand = torch.randint(0, len(memes_t), (cfg.n_random_negatives,), generator=gen).to(x.device)
        col_ids = torch.cat([y[batch], rand])
        ctx = model.context_tower(x[batch])
        cols = model.meme_tower(memes_t[col_ids])
        loss = info_nce_loss(ctx, cols, y[batch], col_ids, model.tau)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        with torch.no_grad():
            model.log_tau.clamp_(math.log(MIN_TAU), math.log(MAX_TAU))
        losses.append(loss.item())
    return float(np.mean(losses)) if losses else float("nan")


def train_dual_encoder(train_x: np.ndarray, train_y: np.ndarray, groups: np.ndarray, memes: np.ndarray,
                       cfg: DualEncoderConfig, fixed_epochs: int | None = None) -> TrainedDualEncoder:
    """Train có early stopping (tách 15% thread làm val nội bộ). fixed_epochs: train trên TOÀN BỘ
    dữ liệu đúng số epoch đó, không early stopping (dùng cho mô hình cuối sau khi đã chọn epoch)."""
    torch.manual_seed(cfg.seed)
    gen = torch.Generator().manual_seed(cfg.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if fixed_epochs is None:
        splitter = GroupShuffleSplit(n_splits=1, test_size=INNER_VAL_FRACTION, random_state=cfg.seed)
        fit_idx, val_idx = next(splitter.split(train_x, groups=groups))
    else:
        fit_idx, val_idx = np.arange(len(train_x)), np.array([], dtype=int)
    x = torch.as_tensor(train_x[fit_idx], device=device)
    y = torch.as_tensor(train_y[fit_idx], device=device)
    memes_t = torch.as_tensor(memes, device=device)
    model = DualEncoder(train_x.shape[1], cfg).to(device)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
                                  lr=cfg.lr, weight_decay=cfg.weight_decay)

    def val_recall() -> float:
        return _recall(model, train_x[val_idx], train_y[val_idx], memes, cfg.k) if len(val_idx) else float("nan")

    best_recall, best_epoch, best_state, waited = val_recall(), 0, copy.deepcopy(model.state_dict()), 0
    history = []
    for epoch in range(1, (fixed_epochs or cfg.max_epochs) + 1):
        loss = _run_epoch(model, optimizer, x, y, memes_t, cfg, gen)
        recall = val_recall()
        history.append(EpochLog(epoch, loss, recall))
        if fixed_epochs is not None or recall > best_recall:
            best_recall, best_epoch, best_state, waited = recall, epoch, copy.deepcopy(model.state_dict()), 0
        else:
            waited += 1
            if waited >= cfg.patience:
                break
    model.load_state_dict(best_state)
    return TrainedDualEncoder(model.cpu().eval(), best_epoch, best_recall, tuple(history), cfg)


def _train_on_fold(fold: FoldData, cfg: DualEncoderConfig) -> TrainedDualEncoder:
    if fold.train_groups is None:
        raise ValueError("dual-encoder cần khoá thread của context train (train_groups) để chia val nội bộ")
    return train_dual_encoder(fold.train_contexts, fold.train_meme_idx, fold.train_groups, fold.memes, cfg)


def dual_encoder_scores(fold: FoldData, cfg: DualEncoderConfig) -> np.ndarray:
    """Scorer cho evaluate: train trên phần train của fold rồi chấm context val."""
    return _train_on_fold(fold, cfg).score(fold.val_contexts, fold.memes)


class DualEncoderScorer:
    """Như dual_encoder_scores nhưng ghi lại epoch tốt nhất của từng fold
    (train_final dùng trung vị các epoch này để train mô hình cuối trên toàn bộ dữ liệu)."""

    def __init__(self, cfg: DualEncoderConfig) -> None:
        self.cfg = cfg
        self.best_epochs: list[int] = []

    def __call__(self, fold: FoldData) -> np.ndarray:
        trained = _train_on_fold(fold, self.cfg)
        self.best_epochs.append(trained.best_epoch)
        return trained.score(fold.val_contexts, fold.memes)
