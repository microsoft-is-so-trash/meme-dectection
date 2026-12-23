"""Cổng 3 của hướng 4: fine-tune LoRA encoder trên phần train của một fold, rồi chấm context val của fold đó.

Tạo kế hoạch (trên máy, để fold giống hệt các thí nghiệm trước): python scripts/train_lora.py plan --config ... --plan plan.npz
Thử (Kaggle): python scripts/train_lora.py train --plan plan.npz --fold 0 --out DIR --probe 3
Chạy:        python scripts/train_lora.py train --plan plan.npz --fold 0 --out DIR --epochs 2 --max-hours 7
Output: DIR/lora_f<fold>_e<epoch>.npz (điểm val x meme) và adapter. Fold val không được dùng khi train hay chọn epoch.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.adapters.context_ab import leak_free_mask  # noqa: E402
from src.cluster_loss import LossOptions, contrastive_loss  # noqa: E402
from src.encode import prepare  # noqa: E402
from src.grad_cache import grad_cache_step  # noqa: E402
from src.inputs import context_input, meme_inputs  # noqa: E402

EVAL_ITEMS_PER_SECOND = 7.0  # dè dặt hơn mức 9 đã đo khi encode gói A/B
MAX_BAD_STEPS = 5


def make_plan(config: str, path: Path) -> None:
    from scripts.exp_cluster_loss import load_clusters
    from src.ab_experiment import load_ab

    data, prep = load_ab(config), prepare(config)
    keep = leak_free_mask(prep.dataset, prep.hasher)
    ids = np.array([o.occurrence_id for o in prep.dataset.occurrences])[keep]
    folds = np.zeros(len(ids), dtype=int)
    for i, fold in enumerate(data.folds):
        folds[fold.val_idx] = i
    out = Path(data.cfg["data"]["out_dir"]) / "exp_cluster_loss"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, occurrence_ids=ids, meme_idx=data.meme_idx, fold=folds, meme_shas=np.array(data.meme_shas),
             clusters=load_clusters(data, out))
    print(f"{path}: {len(ids)} lượt, val mỗi fold {np.bincount(folds).tolist()}")


def load_items(config: str, plan) -> tuple[list, tuple]:
    """(input context theo thứ tự của kế hoạch, input meme theo thứ tự của kế hoạch)."""
    prep = prepare(config)
    if tuple(e.sha for e in prep.table.entries) != tuple(plan["meme_shas"].tolist()):
        raise ValueError("thư viện meme khác với lúc lập kế hoạch: dùng đúng gói A đã huấn luyện")
    by_id = {o.occurrence_id: o.context for o in prep.dataset.occurrences}
    root = prep.dataset.media_root
    contexts = [context_input(by_id[i], root, prep.hasher) for i in plan["occurrence_ids"].tolist()]
    return contexts, meme_inputs(prep.table, root, {})


def lr_factor(step: int, total: int, warmup: float = 0.1) -> float:
    start = max(1, int(total * warmup))
    return (step + 1) / start if step < start else max(0.0, (total - step) / max(1, total - start))


def chunked(values: np.ndarray, size: int) -> list[np.ndarray]:
    return [values[i:i + size] for i in range(0, len(values), size)]


class Trainer:
    def __init__(self, embedder, contexts, memes, meme_idx, clusters, options: LossOptions, lr: float, tau: float, chunk: int) -> None:
        self.embedder, self.contexts, self.memes, self.y = embedder, contexts, memes, meme_idx
        self.options, self.chunk = options, chunk
        self.device = embedder.device
        self.clusters = torch.as_tensor(clusters, device=self.device)
        self.log_tau = torch.nn.Parameter(torch.tensor(math.log(tau), device=self.device))
        self.params = [p for p in embedder.model.parameters() if p.requires_grad]
        self.optimizer = torch.optim.AdamW([{"params": self.params, "weight_decay": 0.01},
                                            {"params": [self.log_tau], "weight_decay": 0.0}], lr=lr)
        self.scaler = torch.amp.GradScaler(self.device.type, enabled=self.device.type == "cuda", init_scale=2.0**12)
        self.lr = lr

    def loss(self, ctx: torch.Tensor, cols: torch.Tensor, ids: torch.Tensor) -> torch.Tensor:
        return contrastive_loss(ctx, cols, ids, ids, self.log_tau.exp(), self.clusters, self.options)

    def _backward(self, rows: np.ndarray) -> float:
        ids = torch.as_tensor(self.y[rows], device=self.device)
        parts = chunked(rows, self.chunk)
        towers = [[self.embedder.prepare([self.contexts[i] for i in p], "query") for p in parts],
                  [self.embedder.prepare([self.memes[self.y[i]] for i in p], "document") for p in parts]]
        return grad_cache_step(self.embedder.embed, towers, lambda c, m: self.loss(c, m, ids), self.scaler.scale)

    def step(self, rows: np.ndarray, factor: float) -> tuple[float, float]:
        """(loss, độ lớn gradient LoRA). Tràn bộ nhớ thì giảm nửa số mẫu mỗi mảnh và làm lại cả batch."""
        self.embedder.model.train()
        for group in self.optimizer.param_groups:
            group["lr"] = self.lr * factor
        while True:
            self.optimizer.zero_grad(set_to_none=True)
            try:
                loss = self._backward(rows)
                break
            except torch.cuda.OutOfMemoryError:
                if self.chunk == 1:
                    raise
                self.chunk //= 2
            self.optimizer.zero_grad(set_to_none=True)
            torch.cuda.empty_cache()
            print(f"tràn bộ nhớ, giảm mảnh còn {self.chunk}", flush=True)
        self.scaler.unscale_(self.optimizer)
        norm = float(torch.nn.utils.clip_grad_norm_(self.params, 1.0))
        self.scaler.step(self.optimizer)  # gradient inf/NaN thì scaler tự bỏ bước này
        self.scaler.update()
        with torch.no_grad():
            self.log_tau.clamp_(math.log(0.01), 0.0)
        return loss, norm


def evaluate(trainer: Trainer, val: np.ndarray, path: Path, info: dict) -> None:
    contexts = trainer.embedder.encode_all([trainer.contexts[i] for i in val], "query")
    memes = trainer.embedder.encode_all(trainer.memes, "document")
    scores = contexts @ memes.T
    truth = trainer.y[val]
    hit = ((scores > scores[np.arange(len(val)), truth][:, None]).sum(axis=1) < 20).mean()
    np.savez(path, scores=scores.astype(np.float32), val=val, info=json.dumps(info))
    trainer.embedder.model.save_pretrained(path.with_suffix(""))
    print(f"{path.name}: Recall@20 khi dùng riêng {hit:.4f} | {info}", flush=True)


def train(args) -> None:
    from src.config import load_config
    from src.lora_encoder import LoraEmbedder
    from src.qwen_embedder import QwenSettings

    begin = time.perf_counter()
    args.out.mkdir(parents=True, exist_ok=True)
    plan = np.load(args.plan)
    contexts, memes = load_items(args.config, plan)
    rows, val = np.flatnonzero(plan["fold"] != args.fold), np.flatnonzero(plan["fold"] == args.fold)
    torch.manual_seed(args.seed)
    embedder = LoraEmbedder(QwenSettings.from_config(load_config(args.config)["encoder"]), args.rank, args.rank)
    options = LossOptions(use_clusters=args.loss == "a")
    trainer = Trainer(embedder, contexts, memes, plan["meme_idx"], plan["clusters"], options, args.lr, args.tau, args.chunk)
    per_epoch = len(rows) // args.batch_size
    total, eval_hours = per_epoch * args.epochs, (len(memes) + len(val)) / EVAL_ITEMS_PER_SECOND / 3600
    rng, bad, step, start = np.random.default_rng(args.seed), 0, 0, time.perf_counter()
    print(f"fold {args.fold}: {len(rows)} cặp train, {len(val)} val, {per_epoch} bước/epoch, loss {args.loss}", flush=True)
    for epoch in range(1, args.epochs + 1):
        order, stopped = rng.permutation(rows), False
        for i in range(per_epoch):
            loss, norm = trainer.step(order[i * args.batch_size:(i + 1) * args.batch_size], lr_factor(step, total))
            step += 1
            bad = 0 if math.isfinite(loss) and math.isfinite(norm) else bad + 1
            if not math.isfinite(loss) or bad >= MAX_BAD_STEPS:
                raise FloatingPointError(f"bước {step}: loss {loss}, gradient {norm}. fp16 không ổn định, dừng")
            seconds = (time.perf_counter() - start) / step
            if step <= 3 or step % 10 == 0:
                print(f"epoch {epoch} bước {step}/{total}: loss {loss:.4f}, grad {norm:.3f}, tau {trainer.log_tau.exp().item():.4f}, "
                      f"{seconds:.0f} giây/bước", flush=True)
            if args.probe and step >= args.probe:
                peak = torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else 0.0
                hours = (per_epoch * seconds / 3600 + eval_hours) * args.epochs
                print(f"THỬ XONG: đỉnh bộ nhớ {peak:.1f} GB, mảnh {trainer.chunk}, ước tính {hours:.1f} giờ cho {args.epochs} epoch")
                return
            stopped = (time.perf_counter() - begin) / 3600 + eval_hours > args.max_hours
            if stopped:
                print(f"hết {args.max_hours} giờ, dừng train ở bước {step} và chấm điểm", flush=True)
                break
        evaluate(trainer, val, args.out / f"lora_f{args.fold}_e{epoch}.npz",
                 {"epoch": epoch, "step": step, "total": total, "loss": args.loss, "lr": args.lr, "stopped": stopped})
        if stopped or (time.perf_counter() - begin) / 3600 + 2 * eval_hours > args.max_hours:
            return


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune LoRA cho encoder (Cổng 3)")
    sub = parser.add_subparsers(dest="command", required=True)
    p, t = sub.add_parser("plan"), sub.add_parser("train")
    for q in (p, t):
        q.add_argument("--config", default="configs/context_ab.yaml")
        q.add_argument("--plan", type=Path, required=True)
    t.add_argument("--fold", type=int, required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--loss", choices=("goc", "a"), default="goc")
    t.add_argument("--epochs", type=int, default=2)
    t.add_argument("--batch-size", type=int, default=128)
    t.add_argument("--chunk", type=int, default=4)
    t.add_argument("--rank", type=int, default=32)
    t.add_argument("--lr", type=float, default=1e-4)
    t.add_argument("--tau", type=float, default=0.05)
    t.add_argument("--seed", type=int, default=0)
    t.add_argument("--max-hours", type=float, default=7.0)
    t.add_argument("--probe", type=int, default=0, help="chỉ chạy N bước để đo tốc độ, bộ nhớ, NaN")
    args = parser.parse_args()
    if args.command == "plan":
        make_plan(args.config, args.plan)
    else:
        train(args)


if __name__ == "__main__":
    main()
