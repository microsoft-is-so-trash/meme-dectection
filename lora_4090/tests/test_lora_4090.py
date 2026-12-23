"""Test phần train LoRA bằng encoder giả: GradCache, chặn NaN khi không có GradScaler, xếp batch, lưu và train tiếp.

Có train một lớp tuyến tính tí hon nên chỉ chạy trên máy 4090 (ssh/setup.sh tự gọi); máy khác thì bỏ qua cả file.
"""

import copy
import math

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from scripts.train_lora import Trainer, check_step, lr_factor
from src.checkpoint import CheckpointError, load_checkpoint, save_checkpoint
from src.cluster_loss import LossOptions, contrastive_loss
from src.gpu import MIN_MEMORY_GB
from src.grad_cache import grad_cache_step
from src.lora_encoder import pool_last

ON_4090 = torch.cuda.is_available() and torch.cuda.get_device_properties(0).total_memory / 2**30 >= MIN_MEMORY_GB
pytestmark = pytest.mark.skipif(not ON_4090, reason="chỉ chạy trên máy 4090")


class FakeEmbedder:
    device = torch.device("cpu")

    def __init__(self) -> None:
        torch.manual_seed(0)
        self.model = torch.nn.Linear(16, 16)

    def prepare(self, items, role):
        return torch.as_tensor(np.array(items), dtype=torch.float32)

    def embed(self, batch):
        return F.normalize(self.model(batch), dim=1)


def make_trainer(cost=None) -> Trainer:
    rng = np.random.default_rng(0)
    contexts, memes = rng.standard_normal((32, 16)), rng.standard_normal((32, 16))
    return Trainer(FakeEmbedder(), contexts, memes, np.arange(32), np.arange(32), LossOptions(), 1e-2, 0.1, chunk=5, cost=cost)


def _loss(c, m):
    ids = torch.arange(len(c))
    return contrastive_loss(c, m, ids, ids, torch.tensor(0.1), ids, LossOptions())


def test_gradient_equals_full_batch() -> None:
    torch.manual_seed(0)
    net = torch.nn.Sequential(torch.nn.Linear(6, 8), torch.nn.Tanh(), torch.nn.Linear(8, 4)).double()
    ref, x, y = copy.deepcopy(net), torch.randn(7, 6).double(), torch.randn(7, 6).double()
    full = _loss(F.normalize(ref(x), dim=1), F.normalize(ref(y), dim=1))
    full.backward()
    loss = grad_cache_step(lambda b: F.normalize(net(b), dim=1), [x.split(3), y.split(2)], _loss)
    assert abs(loss - full.item()) < 1e-9
    for a, b in zip(net.parameters(), ref.parameters()):
        torch.testing.assert_close(a.grad, b.grad)


def test_pool_last_uses_last_real_token() -> None:
    hidden = torch.zeros(2, 3, 2)
    hidden[0, 1], hidden[1, 2] = torch.tensor([3.0, 4.0]), torch.tensor([0.0, 2.0])
    out = pool_last(hidden, torch.tensor([[1, 1, 0], [1, 1, 1]]))
    torch.testing.assert_close(out, torch.tensor([[0.6, 0.8], [0.0, 1.0]]))


def test_lr_warms_up_then_decays() -> None:
    values = [lr_factor(s, 100) for s in range(100)]
    assert values[0] == 0.1 and max(values) == 1.0 and values[-1] < 0.02


def test_trainer_step_reduces_loss_without_scaler() -> None:
    trainer = make_trainer()
    assert not trainer.scaler.is_enabled()
    losses = [trainer.step(np.arange(32), 1.0)[0] for _ in range(40)]
    assert losses[-1] < 0.6 * losses[0]


def test_sorting_by_length_keeps_loss() -> None:
    plain = make_trainer().step(np.arange(32), 1.0)[0]
    ordered = make_trainer(cost=np.arange(32)[::-1].copy()).step(np.arange(32), 1.0)[0]
    assert abs(plain - ordered) < 1e-5


def test_non_finite_step_leaves_weights_unchanged() -> None:
    trainer = make_trainer()
    trainer.contexts[0, 0] = np.nan
    before = [p.detach().clone() for p in trainer.params]
    loss, norm = trainer.step(np.arange(32), 1.0)
    assert math.isnan(norm)
    for old, new in zip(before, trainer.params):
        torch.testing.assert_close(old, new.detach())
    with pytest.raises(FloatingPointError):
        check_step("bước 1", loss, norm, 0)


def test_resume_matches_uninterrupted_run(tmp_path) -> None:
    batches = np.random.default_rng(1).permutation(np.tile(np.arange(32), 6)).reshape(12, 16)
    straight, first, second = make_trainer(), make_trainer(), make_trainer()
    for batch in batches:
        straight.step(batch, 1.0)
    for batch in batches[:5]:
        first.step(batch, 1.0)
    save_checkpoint(tmp_path / "ckpt.pt", first, 5, {"fold": 0})
    assert load_checkpoint(tmp_path / "ckpt.pt", second, {"fold": 0}) == 5
    for batch in batches[5:]:
        second.step(batch, 1.0)
    for a, b in zip([*straight.params, straight.log_tau], [*second.params, second.log_tau]):
        torch.testing.assert_close(a.detach(), b.detach())
    with pytest.raises(CheckpointError):
        load_checkpoint(tmp_path / "ckpt.pt", second, {"fold": 1})
