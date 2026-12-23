"""Test các cách hạn chế học vẹt: mặc định trùng bản gốc, trung bình trọng số, dropout, lịch learning rate."""

import numpy as np
import pytest
import torch

from src.baselines import FoldData
from src.dual_encoder import DualEncoderConfig, train_dual_encoder
from src.regularized_dual import RegOptions, average_states, load_state, lr_scale, train_snapshots

CFG = DualEncoderConfig(rank=4, batch_size=64, n_random_negatives=8, k=5)


@pytest.fixture
def fold() -> FoldData:
    rng = np.random.default_rng(0)
    unit = lambda n: (lambda a: a / np.linalg.norm(a, axis=1, keepdims=True))(rng.standard_normal((n, 16)).astype(np.float32))  # noqa: E731
    return FoldData(unit(150), rng.integers(0, 30, 150), unit(5), unit(40), np.arange(150))


def _same(a, b) -> bool:
    return all(torch.allclose(a[k], b[k], atol=1e-6) for k in a)


def test_default_options_reproduce_final_training(fold: FoldData) -> None:
    states = train_snapshots(fold, CFG, RegOptions(), 3, "cpu")
    ref = train_dual_encoder(fold.train_contexts, fold.train_meme_idx, fold.train_groups, fold.memes, CFG, fixed_epochs=3)
    assert len(states) == 3 and _same(states[-1], ref.model.state_dict())


@pytest.mark.parametrize("options", [RegOptions(weight_decay=0.5), RegOptions(dropout=0.3), RegOptions(cosine_epochs=2)])
def test_each_option_changes_training(fold: FoldData, options: RegOptions) -> None:
    assert not _same(train_snapshots(fold, CFG, options, 2, "cpu")[-1], train_snapshots(fold, CFG, RegOptions(), 2, "cpu")[-1])


def test_cosine_limits_epochs_and_goes_to_zero(fold: FoldData) -> None:
    assert len(train_snapshots(fold, CFG, RegOptions(cosine_epochs=2), 5, "cpu")) == 2
    assert lr_scale(0, 10) == 1 and lr_scale(5, 10) == pytest.approx(0.5) and lr_scale(10, 10) == pytest.approx(0)


def test_average_is_elementwise_mean_and_loadable(fold: FoldData) -> None:
    states = train_snapshots(fold, CFG, RegOptions(), 2, "cpu")
    mean = average_states(states)
    key = "context_tower.up.weight"
    torch.testing.assert_close(mean[key], (states[0][key] + states[1][key]) / 2)
    assert load_state(mean, 16, CFG, "cpu").training is False
    with pytest.raises(ValueError):
        average_states([])
