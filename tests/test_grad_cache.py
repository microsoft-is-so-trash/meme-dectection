"""Test GradCache cho gradient đúng bằng cả batch, và vòng train LoRA học được trên encoder giả."""

import copy

import numpy as np
import torch
import torch.nn.functional as F

from scripts.train_lora import Trainer, lr_factor
from src.cluster_loss import LossOptions, contrastive_loss
from src.grad_cache import grad_cache_step
from src.lora_encoder import pool_last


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


class FakeEmbedder:
    device = torch.device("cpu")

    def __init__(self) -> None:
        torch.manual_seed(0)
        self.model = torch.nn.Linear(16, 16)

    def prepare(self, items, role):
        return torch.as_tensor(np.array(items), dtype=torch.float32)

    def embed(self, batch):
        return F.normalize(self.model(batch), dim=1)


def test_trainer_step_reduces_loss() -> None:
    rng = np.random.default_rng(0)
    contexts, memes = rng.standard_normal((32, 16)), rng.standard_normal((32, 16))
    trainer = Trainer(FakeEmbedder(), contexts, memes, np.arange(32), np.arange(32), LossOptions(), 1e-2, 0.1, chunk=5)
    losses = [trainer.step(np.arange(32), 1.0)[0] for _ in range(40)]
    assert losses[-1] < 0.6 * losses[0]
