"""Cổng 3 của hướng 4: fine-tune LoRA encoder trên phần train của một fold, rồi chấm context val của fold đó.

Chạy trên RTX 4090, thường gọi qua ssh/run.sh. Ba lệnh:
Kế hoạch: python scripts/train_lora.py plan --plan plan.npz
Thử:      python scripts/train_lora.py train --plan plan.npz --fold 0 --out DIR --probe 5
Chạy:     python scripts/train_lora.py train --plan plan.npz --fold 0 --out DIR --epochs 2 --resume
Output: DIR/lora_f<fold>_e<epoch>.npz (điểm val x meme), adapter cùng tên, và DIR/ckpt_f<fold>.pt để train tiếp.
Fold val không được dùng khi train hay chọn epoch.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.adapters.context_ab import leak_free_mask  # noqa: E402
from src.checkpoint import load_checkpoint, save_checkpoint  # noqa: E402
from src.cluster_loss import LossOptions, contrastive_loss  # noqa: E402
from src.data_io import sha256_file  # noqa: E402
from src.encode import prepare  # noqa: E402
from src.gpu import require_gpu  # noqa: E402
from src.grad_cache import grad_cache_step  # noqa: E402
from src.inputs import context_input, meme_inputs  # noqa: E402

EVAL_ITEMS_PER_SECOND = 7.0  # đo trên T4, dè dặt với 4090; chỉ dùng để chừa giờ chấm điểm khi có --max-hours
MAX_BAD_STEPS = 5
TOKENS_PER_IMAGE = 392  # max_pixels / (32 * 32)
CHARS_PER_TOKEN = 3  # ước lượng thô, chỉ dùng để xếp các context dài gần nhau
PROBE_EVAL_ITEMS = 128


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
    out.mkdir(parents=True, exist_ok=True)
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
    """cost: độ dài ước lượng của từng context; có thì xếp batch theo độ dài để mỗi mảnh ít padding hơn.
    Đổi thứ tự dòng trong batch không làm đổi loss, vì context và meme đổi chỗ cùng nhau."""

    def __init__(self, embedder, contexts, memes, meme_idx, clusters, options: LossOptions, lr: float, tau: float, chunk: int,
                 cost: np.ndarray | None = None) -> None:
        self.embedder, self.contexts, self.memes, self.y = embedder, contexts, memes, meme_idx
        self.options, self.chunk, self.cost = options, chunk, cost
        self.device = embedder.device
        self.clusters = torch.as_tensor(clusters, device=self.device)
        self.log_tau = torch.nn.Parameter(torch.tensor(math.log(tau), device=self.device))
        self.params = [p for p in embedder.model.parameters() if p.requires_grad]
        self.optimizer = torch.optim.AdamW([{"params": self.params, "weight_decay": 0.01},
                                            {"params": [self.log_tau], "weight_decay": 0.0}], lr=lr)
        self.scaler = torch.amp.GradScaler(self.device.type, enabled=getattr(embedder, "needs_scaler", False),
                                           init_scale=2.0**12)
        self.lr = lr
        self.prepare_seconds = 0.0  # thời gian CPU xử lý ảnh và chữ, để biết GPU có phải chờ không

    def loss(self, ctx: torch.Tensor, cols: torch.Tensor, ids: torch.Tensor) -> torch.Tensor:
        return contrastive_loss(ctx, cols, ids, ids, self.log_tau.exp(), self.clusters, self.options)

    def _backward(self, rows: np.ndarray) -> float:
        ids = torch.as_tensor(self.y[rows], device=self.device)
        parts, begin = chunked(rows, self.chunk), time.perf_counter()
        towers = [[self.embedder.prepare([self.contexts[i] for i in p], "query") for p in parts],
                  [self.embedder.prepare([self.memes[self.y[i]] for i in p], "document") for p in parts]]
        self.prepare_seconds += time.perf_counter() - begin
        return grad_cache_step(self.embedder.embed, towers, lambda c, m: self.loss(c, m, ids), self.scaler.scale)

    def step(self, rows: np.ndarray, factor: float) -> tuple[float, float]:
        """(loss, độ lớn gradient LoRA; NaN nếu bước bị bỏ). Tràn bộ nhớ thì giảm nửa số mẫu mỗi mảnh và làm lại cả batch."""
        if self.cost is not None:
            rows = rows[np.argsort(self.cost[rows], kind="stable")]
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
        healthy = math.isfinite(loss) and math.isfinite(norm) and math.isfinite(float(self.log_tau.grad))
        if healthy or self.scaler.is_enabled():
            # fp16: scaler tự bỏ bước có inf/NaN và giảm hệ số. bf16 không có scaler nên phải tự chặn ở điều kiện trên
            self.scaler.step(self.optimizer)
            self.scaler.update()
        with torch.no_grad():
            self.log_tau.clamp_(math.log(0.01), 0.0)
        return loss, norm if healthy else math.nan


def evaluate(trainer: Trainer, val: np.ndarray, path: Path, info: dict) -> None:
    """Lưu adapter trước, file điểm sau cùng: có file điểm nghĩa là epoch đó đã xong hẳn."""
    contexts = trainer.embedder.encode_all([trainer.contexts[i] for i in val], "query")
    memes = trainer.embedder.encode_all(trainer.memes, "document")
    scores = contexts @ memes.T
    truth = trainer.y[val]
    hit = ((scores > scores[np.arange(len(val)), truth][:, None]).sum(axis=1) < 20).mean()
    trainer.embedder.model.save_pretrained(path.with_suffix(""))
    temporary = path.with_name(f".{path.name}")  # np.savez cần đuôi .npz; dấu chấm đầu để exp_lora.py không đọc nhầm
    np.savez(temporary, scores=scores.astype(np.float32), val=val, info=json.dumps(info))
    os.replace(temporary, path)
    print(f"{path.name}: Recall@20 khi dùng riêng {hit:.4f} | {info}", flush=True)


def check_step(name: str, loss: float, norm: float, bad: int) -> int:
    """Số bước hỏng liên tiếp; dừng khi loss hỏng hoặc hỏng quá nhiều bước liền nhau."""
    bad = 0 if math.isfinite(loss) and math.isfinite(norm) else bad + 1
    if not math.isfinite(loss) or bad >= MAX_BAD_STEPS:
        raise FloatingPointError(f"{name}: loss {loss}, gradient {norm}. Train không ổn định, dừng")
    return bad


def probe(trainer: Trainer, rows: np.ndarray, val: np.ndarray, per_epoch: int, args) -> None:
    """Bước đầu dùng các context dài nhất để thử bộ nhớ; các bước sau lấy ngẫu nhiên để đo tốc độ. Không lưu gì."""
    heaviest = rows[np.argsort(-trainer.cost[rows], kind="stable")[:args.batch_size]]
    order, bad, start = np.random.default_rng(args.seed).permutation(rows), 0, 0.0
    batches = [heaviest, *chunked(order, args.batch_size)[:min(args.probe, per_epoch)]]
    for i, batch in enumerate(batches):
        if i == 1:  # bước đầu gồm cả khởi động CUDA nên không tính giờ
            trainer.prepare_seconds, start = 0.0, time.perf_counter()
        loss, norm = trainer.step(batch, lr_factor(i, per_epoch * args.epochs))
        bad = check_step(f"thử bước {i}", loss, norm, bad)
        print(f"thử bước {i}: loss {loss:.4f}, grad {norm:.3f}", flush=True)
    seconds = (time.perf_counter() - start) / (len(batches) - 1)
    waiting = trainer.prepare_seconds / (len(batches) - 1)
    peak = torch.cuda.max_memory_allocated() / 2**30

    def rate(items: list, role: str) -> float:
        begin = time.perf_counter()
        trainer.embedder.encode_all(items, role)
        return len(items) / (time.perf_counter() - begin)

    memes = rate([trainer.memes[i] for i in range(min(PROBE_EVAL_ITEMS, len(trainer.memes)))], "document")
    contexts = rate([trainer.contexts[i] for i in val[:PROBE_EVAL_ITEMS]], "query")
    hours = args.epochs * (per_epoch * seconds + len(trainer.memes) / memes + len(val) / contexts) / 3600
    print(f"THỬ XONG: đỉnh bộ nhớ khi train {peak:.1f} GB, mảnh {trainer.chunk}, {seconds:.1f} giây/bước "
          f"(CPU xử lý ảnh {waiting:.1f} giây), chấm {memes:.0f} meme/giây và {contexts:.0f} context/giây. "
          f"Ước tính {hours:.1f} giờ mỗi fold cho {args.epochs} epoch", flush=True)


def train(args) -> None:
    require_gpu()
    from src.config import load_config
    from src.lora_encoder import LoraEmbedder
    from src.qwen_embedder import QwenSettings

    begin = time.perf_counter()
    args.out.mkdir(parents=True, exist_ok=True)
    checkpoint = args.out / f"ckpt_f{args.fold}.pt"
    if checkpoint.is_file() and not (args.resume or args.probe):
        raise SystemExit(f"{checkpoint} đã có: thêm --resume để train tiếp, hoặc đổi --out để train lượt mới")
    plan = np.load(args.plan)
    contexts, memes = load_items(args.config, plan)
    rows, val = np.flatnonzero(plan["fold"] != args.fold), np.flatnonzero(plan["fold"] == args.fold)
    per_epoch = len(rows) // args.batch_size
    if not len(val) or not per_epoch:
        raise SystemExit(f"fold {args.fold}: {len(val)} lượt val, {per_epoch} bước mỗi epoch; xem lại --fold và --batch-size")
    torch.manual_seed(args.seed)
    settings = QwenSettings.from_config(load_config(args.config)["encoder"])
    embedder = LoraEmbedder(settings, args.rank, args.rank, grad_checkpoint=not args.no_grad_checkpoint)
    cost = np.array([len(c.text) // CHARS_PER_TOKEN + TOKENS_PER_IMAGE * len(c.image_paths) for c in contexts])
    trainer = Trainer(embedder, contexts, memes, plan["meme_idx"], plan["clusters"], LossOptions(use_clusters=args.loss == "a"),
                      args.lr, args.tau, args.chunk, cost)
    print(f"fold {args.fold}: {len(rows)} cặp train, {len(val)} val, {per_epoch} bước/epoch, loss {args.loss}, "
          f"{settings.dtype}, GradScaler {'bật' if trainer.scaler.is_enabled() else 'tắt'}", flush=True)
    if args.probe:
        probe(trainer, rows, val, per_epoch, args)
        return

    # Mọi thứ làm đổi kết quả train; --chunk và số giờ không nằm ở đây nên được phép đổi khi train tiếp.
    run = {"fold": args.fold, "loss": args.loss, "epochs": args.epochs, "batch_size": args.batch_size, "rank": args.rank,
           "lr": args.lr, "tau": args.tau, "seed": args.seed, "encoder": settings.fingerprint, "plan": sha256_file(args.plan)}
    step = load_checkpoint(checkpoint, trainer, run) if checkpoint.is_file() else 0
    if step:
        print(f"train tiếp từ bước {step}", flush=True)
    total, eval_hours = per_epoch * args.epochs, (len(memes) + len(val)) / EVAL_ITEMS_PER_SECOND / 3600
    rng, bad, first, start = np.random.default_rng(args.seed), 0, step, time.perf_counter()

    def out_of_time(evaluations: int) -> bool:
        return (time.perf_counter() - begin) / 3600 + evaluations * eval_hours > args.max_hours

    for epoch in range(1, args.epochs + 1):
        order, stopped = rng.permutation(rows), False  # luôn xáo trộn, để train tiếp vẫn ra đúng thứ tự cũ
        done, result = min(max(step - (epoch - 1) * per_epoch, 0), per_epoch), args.out / f"lora_f{args.fold}_e{epoch}.npz"
        if done == per_epoch and result.is_file():
            continue
        for i in range(done, per_epoch):
            loss, norm = trainer.step(order[i * args.batch_size:(i + 1) * args.batch_size], lr_factor(step, total))
            step += 1
            bad = check_step(f"bước {step}", loss, norm, bad)
            if step - first <= 3 or step % 10 == 0:
                seconds = (time.perf_counter() - start) / (step - first)
                print(f"epoch {epoch} bước {step}/{total}: loss {loss:.4f}, grad {norm:.3f}, tau {trainer.log_tau.exp().item():.4f}, "
                      f"{seconds:.1f} giây/bước, mảnh {trainer.chunk}", flush=True)
            stopped = out_of_time(1)
            if bad == 0 and (stopped or step % args.save_every == 0 or i == per_epoch - 1):
                save_checkpoint(checkpoint, trainer, step, run)
            if stopped:
                print(f"hết {args.max_hours} giờ, dừng train ở bước {step} và chấm điểm", flush=True)
                break
        evaluate(trainer, val, result,
                 {"epoch": epoch, "step": step, "total": total, "loss": args.loss, "lr": args.lr, "stopped": stopped})
        if stopped or out_of_time(2):
            return


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune LoRA cho encoder (Cổng 3), bản RTX 4090")
    sub = parser.add_subparsers(dest="command", required=True)
    p, t = sub.add_parser("plan"), sub.add_parser("train")
    for q in (p, t):
        q.add_argument("--config", default="configs/rtx4090.yaml")
        q.add_argument("--plan", type=Path, required=True)
    t.add_argument("--fold", type=int, required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--loss", choices=("goc", "a"), default="goc")
    t.add_argument("--epochs", type=int, default=2)
    t.add_argument("--batch-size", type=int, default=128, help="số cặp trong một loss contrastive; đổi thì kết quả đổi")
    t.add_argument("--chunk", type=int, default=16, help="số mẫu đưa vào GPU một lúc; chỉ đổi tốc độ và bộ nhớ")
    t.add_argument("--rank", type=int, default=32)
    t.add_argument("--lr", type=float, default=1e-4)
    t.add_argument("--tau", type=float, default=0.05)
    t.add_argument("--seed", type=int, default=0)
    t.add_argument("--max-hours", type=float, default=math.inf, help="dừng và chấm điểm khi gần hết giờ thuê máy")
    t.add_argument("--save-every", type=int, default=20, help="lưu checkpoint sau mỗi N bước")
    t.add_argument("--resume", action="store_true", help="có checkpoint thì train tiếp, chưa có thì train từ đầu")
    t.add_argument("--no-grad-checkpoint", action="store_true", help="nhanh hơn nhưng tốn bộ nhớ, thường phải giảm --chunk")
    t.add_argument("--probe", type=int, default=0, help="chỉ chạy N bước để đo tốc độ, bộ nhớ, NaN")
    args = parser.parse_args()
    if args.command == "plan":
        make_plan(args.config, args.plan)
    else:
        train(args)


if __name__ == "__main__":
    main()
