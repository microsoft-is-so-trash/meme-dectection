"""Test cho src/dual_encoder.py: khởi đầu bằng zero-shot, mask SHA, học được, early stopping, tái lập."""

import numpy as np
import pytest
import torch

from src.baselines import FoldData, top_k_indices, zero_shot_scores
from src.dual_encoder import (
    DualEncoderConfig,
    DualEncoder,
    dual_encoder_scores,
    info_nce_loss,
    train_dual_encoder,
)

DIM, N_MEMES, N_TRAIN, N_VAL = 16, 40, 800, 200


def _normalize(x: np.ndarray) -> np.ndarray:
    return (x / np.linalg.norm(x, axis=1, keepdims=True)).astype(np.float32)


def _synthetic(seed: int = 0):
    """Context = phép quay của meme đúng + nhiễu: zero-shot kém, nhưng học được bằng ánh xạ tuyến tính."""
    rng = np.random.default_rng(seed)
    memes = _normalize(rng.standard_normal((N_MEMES, DIM)))
    rotation, _ = np.linalg.qr(rng.standard_normal((DIM, DIM)))
    weights = 1.0 / np.arange(1, N_MEMES + 1)
    idx = rng.choice(N_MEMES, size=N_TRAIN + N_VAL, p=weights / weights.sum())
    contexts = _normalize(memes[idx] @ rotation.T + 0.3 * rng.standard_normal((len(idx), DIM)))
    groups = np.arange(N_TRAIN) // 4  # 4 occurrence mỗi thread
    return memes, contexts[:N_TRAIN], idx[:N_TRAIN], groups, contexts[N_TRAIN:], idx[N_TRAIN:]


CFG = DualEncoderConfig(rank=16, temperature=0.05, learn_temperature=True, batch_size=128, lr=1e-2,
                        weight_decay=1e-4, max_epochs=40, patience=5, seed=0, n_random_negatives=16, k=5)


def _recall(scores: np.ndarray, truth: np.ndarray, k: int = 5) -> float:
    return float((top_k_indices(scores, k) == truth[:, None]).any(axis=1).mean())


def test_untrained_model_equals_zero_shot() -> None:
    memes, train_x, train_y, groups, val_x, _ = _synthetic()
    model = DualEncoder(DIM, CFG)
    fold = FoldData(train_x, train_y, val_x, memes)
    with torch.no_grad():
        got = model.score(torch.from_numpy(val_x), torch.from_numpy(memes)).numpy()
    assert np.allclose(got, zero_shot_scores(fold), atol=1e-5)


def test_info_nce_masks_false_negatives_with_same_meme() -> None:
    ctx = torch.nn.functional.normalize(torch.randn(4, 8, generator=torch.Generator().manual_seed(0)), dim=1)
    ctx[1] = ctx[0]  # hai context giống nhau, cùng trả lời bằng một meme (cùng SHA)
    memes = ctx.clone()
    same = torch.tensor([0, 0, 1, 2])
    masked = info_nce_loss(ctx, memes, same, same, torch.tensor(0.05))
    unmasked = info_nce_loss(ctx, memes, torch.arange(4), torch.arange(4), torch.tensor(0.05))
    assert torch.isfinite(masked)
    assert masked < unmasked


def test_training_beats_zero_shot_on_learnable_data() -> None:
    memes, train_x, train_y, groups, val_x, val_y = _synthetic()
    trained = train_dual_encoder(train_x, train_y, groups, memes, CFG)

    assert trained.history, "phải có lịch sử huấn luyện"
    assert trained.best_epoch >= 1
    fold = FoldData(train_x, train_y, val_x, memes)
    before = _recall(zero_shot_scores(fold), val_y)
    after = _recall(trained.score(val_x, memes), val_y)
    assert after > before + 0.2


def test_early_stopping_respects_patience_and_max_epochs() -> None:
    memes, train_x, train_y, groups, _, _ = _synthetic()
    cfg = DualEncoderConfig(**{**CFG.__dict__, "max_epochs": 6, "patience": 2})
    trained = train_dual_encoder(train_x, train_y, groups, memes, cfg)
    assert len(trained.history) <= 6
    assert trained.best_epoch <= len(trained.history)


def test_training_is_reproducible_with_seed() -> None:
    memes, train_x, train_y, groups, val_x, _ = _synthetic()
    cfg = DualEncoderConfig(**{**CFG.__dict__, "max_epochs": 3})
    a = train_dual_encoder(train_x, train_y, groups, memes, cfg).score(val_x, memes)
    b = train_dual_encoder(train_x, train_y, groups, memes, cfg).score(val_x, memes)
    assert np.allclose(a, b, atol=1e-6)


def test_scorer_requires_train_groups() -> None:
    memes, train_x, train_y, groups, val_x, _ = _synthetic()
    with pytest.raises(ValueError, match="thread"):
        dual_encoder_scores(FoldData(train_x, train_y, val_x, memes), CFG)
    scores = dual_encoder_scores(FoldData(train_x, train_y, val_x, memes, train_groups=groups),
                                 DualEncoderConfig(**{**CFG.__dict__, "max_epochs": 2}))
    assert scores.shape == (N_VAL, N_MEMES)


def test_config_from_yaml_section() -> None:
    section = {"proj_dim": 256, "temperature": 0.05, "learn_temperature": True, "batch_size": 512,
               "lr": 1e-3, "weight_decay": 1e-4, "max_epochs": 50, "patience": 5, "seeds": [0, 1, 2]}
    cfg = DualEncoderConfig.from_config(section, seed=1, k=20)
    assert cfg.rank == 256 and cfg.seed == 1 and cfg.k == 20
