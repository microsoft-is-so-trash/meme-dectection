"""Train dual-encoder (cùng kiến trúc, cùng tham số, cùng cách dừng sớm) với loss của src/cluster_loss.py.

Input/Output như train_dual_encoder của src/dual_encoder.py, thêm cụm meme và lựa chọn loss.
Vì sao tách khỏi src/dual_encoder.py: file đó thuộc mô hình đi thi, thí nghiệm không được làm nó đổi.
"""

from __future__ import annotations

import copy
import math

import numpy as np
import torch
from sklearn.model_selection import GroupShuffleSplit

from src.baselines import FoldData
from src.cluster_loss import LossOptions, contrastive_loss
from src.dual_encoder import INNER_VAL_FRACTION, MAX_TAU, MIN_TAU, DualEncoder, DualEncoderConfig, _recall


def expected_log_counts(train_y: np.ndarray, n_memes: int, batch_size: int, n_random: int) -> np.ndarray:
    """log số lần mỗi meme kỳ vọng xuất hiện làm cột: theo tần suất train trong batch, cộng phần lấy ngẫu nhiên đều."""
    counts = np.bincount(train_y, minlength=n_memes)
    return np.log(batch_size * counts / len(train_y) + n_random / n_memes).astype(np.float32)


def train_cluster_dual(fold: FoldData, clusters: np.ndarray, cfg: DualEncoderConfig, options: LossOptions,
                       min_epochs: int = 0) -> tuple[DualEncoder, int]:
    """(mô hình ở epoch tốt nhất theo Recall@K trên 15% bài gốc của phần train, số epoch đó).
    min_epochs: epoch nhỏ hơn mức này không được chọn và không tính vào patience, vì Recall luôn tụt ở epoch 1-2."""
    if min_epochs > cfg.max_epochs:
        raise ValueError(f"min_epochs={min_epochs} lớn hơn max_epochs={cfg.max_epochs}")
    torch.manual_seed(cfg.seed)
    gen = torch.Generator().manual_seed(cfg.seed)
    splitter = GroupShuffleSplit(n_splits=1, test_size=INNER_VAL_FRACTION, random_state=cfg.seed)
    fit, val = next(splitter.split(fold.train_contexts, groups=fold.train_groups))
    x, y = torch.as_tensor(fold.train_contexts[fit]), torch.as_tensor(fold.train_meme_idx[fit])
    memes, group_of = torch.as_tensor(fold.memes), torch.as_tensor(clusters)
    log_q = torch.as_tensor(expected_log_counts(fold.train_meme_idx[fit], len(memes), min(cfg.batch_size, len(fit)),
                                                cfg.n_random_negatives))
    model = DualEncoder(x.shape[1], cfg)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=cfg.lr, weight_decay=cfg.weight_decay)

    def val_recall() -> float:
        return _recall(model, fold.train_contexts[val], fold.train_meme_idx[val], fold.memes, cfg.k)

    best = -1.0 if min_epochs else val_recall()
    best_epoch, state, waited = 0, copy.deepcopy(model.state_dict()), 0
    for epoch in range(1, cfg.max_epochs + 1):
        model.train()
        order = torch.randperm(len(x), generator=gen)
        for start in range(0, len(x), cfg.batch_size):
            batch = order[start:start + cfg.batch_size]
            if len(batch) < 2:
                continue
            col_ids = torch.cat([y[batch], torch.randint(0, len(memes), (cfg.n_random_negatives,), generator=gen)])
            loss = contrastive_loss(model.context_tower(x[batch]), model.meme_tower(memes[col_ids]), y[batch], col_ids,
                                    model.tau, group_of, options, log_q[col_ids])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            with torch.no_grad():
                model.log_tau.clamp_(math.log(MIN_TAU), math.log(MAX_TAU))
        if epoch < min_epochs:
            continue
        recall = val_recall()
        if recall > best:
            best, best_epoch, state, waited = recall, epoch, copy.deepcopy(model.state_dict()), 0
        else:
            waited += 1
            if waited >= cfg.patience:
                break
    model.load_state_dict(state)
    return model.eval(), best_epoch
