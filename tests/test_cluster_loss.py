"""Test loss theo cụm, hiệu chỉnh logQ, cụm ảnh; tắt mọi lựa chọn thì trùng loss và mô hình gốc."""

from pathlib import Path

import numpy as np
import pytest
import torch
import torch.nn.functional as F
from PIL import Image

from src.baselines import FoldData
from src.cluster_dual import expected_log_counts, train_cluster_dual
from src.cluster_loss import LossOptions, contrastive_loss
from src.dual_encoder import DualEncoderConfig, info_nce_loss, train_dual_encoder
from src.meme_clusters import cluster_hashes, cluster_images

TAU = torch.tensor(0.1)


def _batch(ids, rand=(4, 5)):
    torch.manual_seed(0)
    rows, cols = torch.tensor(ids), torch.tensor([*ids, *rand])
    return F.normalize(torch.randn(len(rows), 8), dim=1), F.normalize(torch.randn(len(cols), 8), dim=1), rows, cols


def test_without_options_equals_original_info_nce() -> None:
    ctx, cols, rows, col_ids = _batch([0, 1, 0, 2], rand=(1, 5))
    ours = contrastive_loss(ctx, cols, rows, col_ids, TAU, torch.arange(6), LossOptions())
    assert torch.allclose(ours, info_nce_loss(ctx, cols, rows, col_ids, TAU))


def test_cluster_positives_match_supcon_by_hand() -> None:
    ctx, cols, rows, col_ids = _batch([0, 1], rand=(3,))
    clusters = torch.tensor([0, 1, 2, 0])  # meme 3 là bản gần trùng của meme 0
    log_c = (ctx @ cols.T / TAU).log_softmax(1)
    log_m = (ctx @ cols[:2].T / TAU).T.log_softmax(1)
    expected = (-((log_c[0, 0] + log_c[0, 2]) / 2 + log_c[1, 1]) / 2 - (log_m[0, 0] + log_m[1, 1]) / 2) / 2
    assert torch.allclose(contrastive_loss(ctx, cols, rows, col_ids, TAU, clusters, LossOptions(use_clusters=True)), expected)


def test_logq_matches_formula_by_hand() -> None:
    ctx, cols, rows, col_ids = _batch([0, 1], rand=(3,))
    log_q = torch.tensor([0.5, -0.2, 1.0])
    f = ctx @ cols.T / TAU
    terms = []
    for i, neg in ((0, [1, 2]), (1, [0, 2])):
        s = torch.exp(f[i, neg] - log_q[neg]).sum()
        p = f[i, i].exp() / (f[i, i].exp() + s)
        terms.append(-(1 - p) * torch.log(f[i, i].exp() / s))
    back = F.cross_entropy(f[:, :2].T, torch.arange(2))
    ours = contrastive_loss(ctx, cols, rows, col_ids, TAU, torch.arange(4), LossOptions(use_logq=True), log_q)
    assert torch.allclose(ours, (sum(terms) / 2 + back) / 2, atol=1e-5)


def test_expected_counts_mix_popularity_and_uniform() -> None:
    q = np.exp(expected_log_counts(np.array([0, 0, 1, 2]), 4, batch_size=8, n_random=4))
    np.testing.assert_allclose(q, [5, 3, 3, 1], rtol=1e-5)


def test_training_without_options_reproduces_original_model() -> None:
    rng = np.random.default_rng(0)
    unit = lambda n: F.normalize(torch.as_tensor(rng.standard_normal((n, 16)).astype(np.float32)), dim=1).numpy()  # noqa: E731
    fold = FoldData(unit(200), rng.integers(0, 30, 200), unit(5), unit(40), np.repeat(np.arange(50), 4))
    cfg = DualEncoderConfig(rank=4, batch_size=64, max_epochs=4, n_random_negatives=8, k=5)
    ours, epoch = train_cluster_dual(fold, np.arange(40), cfg, LossOptions())
    ref = train_dual_encoder(fold.train_contexts, fold.train_meme_idx, fold.train_groups, fold.memes, cfg)
    assert epoch == ref.best_epoch
    for a, b in zip(ours.state_dict().values(), ref.model.state_dict().values()):
        torch.testing.assert_close(a, b, atol=1e-5, rtol=1e-4)


def test_clusters_join_transitively_and_keep_others_apart() -> None:
    a = np.zeros(256, bool)
    b, c, d = a.copy(), a.copy(), ~a
    b[:10], c[:20] = True, True
    labels = cluster_hashes(np.array([a, b, c, d]))
    assert labels[0] == labels[1] == labels[2] != labels[3]


def test_recompressed_image_stays_in_cluster(tmp_path: Path) -> None:
    rng = np.random.default_rng(0)
    small = [Image.fromarray(rng.integers(0, 255, (8, 8, 3), dtype=np.uint8)).resize((128, 128), Image.BICUBIC) for _ in range(2)]
    paths = [tmp_path / n for n in ("a.png", "a.jpg", "b.png")]
    small[0].save(paths[0]); small[0].resize((200, 200)).save(paths[1], quality=60); small[1].save(paths[2])
    labels = cluster_images(paths)
    assert labels[0] == labels[1] != labels[2]


def test_min_epochs_never_returns_an_earlier_epoch() -> None:
    rng = np.random.default_rng(0)
    x = rng.standard_normal((120, 16)).astype(np.float32)
    fold = FoldData(x, rng.integers(0, 30, 120), x[:5], rng.standard_normal((40, 16)).astype(np.float32), np.arange(120))
    cfg = DualEncoderConfig(rank=4, batch_size=64, max_epochs=6, patience=2, n_random_negatives=8, k=5)
    assert train_cluster_dual(fold, np.arange(40), cfg, LossOptions(), min_epochs=3)[1] >= 3
    with pytest.raises(ValueError, match="min_epochs"):
        train_cluster_dual(fold, np.arange(40), cfg, LossOptions(), min_epochs=7)
