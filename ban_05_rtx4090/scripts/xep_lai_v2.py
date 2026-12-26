"""Tầng 2, bản 2: học và chấm theo trọng số giống đề, thêm ứng viên và đặc trưng. Chạy TRÊN 4090 bằng ssh/v2.sh.

  nap            đọc A và đề, lấy embedding từ cache → nop_reply/v2/tam/du_lieu.npz
  dac_trung      train tầng 1 cho từng cặp fold (GPU) → đặc trưng của ứng viên trong nop_reply/v2/tam/
  hoc <biến thể> train LightGBM (CPU), các biến thể chạy song song được
  chot           chấm, so với bản goc, ghi nop_reply/v2/<biến thể>/submission.zip và v2/ket_qua.md

Biến thể (đặt trước khi chạy):
  goc          như xep_lai: mọi lượt nặng bằng nhau, ứng viên hẹp, đặc trưng cũ (mốc so sánh)
  can          thêm trọng số giống đề: tối đa 4 lượt mỗi bài gốc, 56% lượt có reply
  can_dt       can + đặc trưng đếm theo bài gốc
  can_dt_rong  can_dt + ứng viên rộng
  tb           trung bình hạng (RRF) của ba biến thể can*
Chấm lồng nhau như xep_hang_lai.py: fold đang chấm không góp đáp án cho tầng nào. Không dùng đáp án của đề.
"""

from __future__ import annotations

import itertools
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "nop_reply/v2"
TMP = OUT / "tam"
K, DEPTH, N_FOLDS = 20, 100, 5
CAP, REPLY_RATE = 4, 0.56  # đo từ đề: tối đa 4 câu mỗi bài gốc, 56/100 câu có reply
NARROW = {"chinh": 150, "dual": 50, "cen": 50, "knn": 50, "softpop": 50, "rep_max": 30}
WIDE = {"chinh": 400, "dual": 150, "cen": 150, "knn": 150, "softpop": 100, "rep_max": 60, "cen_bai": 100}
NEW_FEATURES = ("pop_bai", "softpop_bai", "cen_bai", "max_old")
#            (có trọng số, đặc trưng mới, ứng viên rộng)
VARIANTS = {"goc": (False, False, False), "can": (True, False, False), "can_dt": (True, True, False),
            "can_dt_rong": (True, True, True)}
BLEND = ("can", "can_dt", "can_dt_rong")
THREADS = 5


def exam_like_weights(groups: np.ndarray, has: np.ndarray) -> np.ndarray:
    """Trọng số mỗi lượt để A giống đề; trung bình bằng 1."""
    _, inv, count = np.unique(groups, return_inverse=True, return_counts=True)
    w = np.minimum(1.0, CAP / count[inv])
    for value, share in ((True, REPLY_RATE), (False, 1 - REPLY_RATE)):
        w[has == value] *= share / w[has == value].sum()
    return w * len(w)


# ---------------------------------------------------------------- nạp dữ liệu
def nap() -> None:
    from scripts.train_reply import with_reply
    from scripts.xep_hang_lai import clean_mask
    from src.adapters._common import read_jsonl
    from src.adapters.context_ab import leak_free_mask, load_with_queries
    from src.config import load_config
    from src.data_io import ImageHasher, group_kfold, thread_keys
    from src.embedding_cache import encode_with_cache
    from src.encoders import build_encoder
    from src.inputs import EncoderInput, context_input
    from src.predict_same_root import load_bundle, read_contexts

    data = ROOT / "data" if (ROOT / "data/context_A").is_dir() else Path.home() / "lora_4090/data"
    cfg, bundle = load_config(ROOT / "configs/context_ab.yaml"), load_bundle(ROOT / "same_root_bundle")
    ds, _ = load_with_queries(data)
    hasher, occ, memes = ImageHasher(ds.media_root), ds.occurrences, bundle.history.memes
    index_of = {bundle.sha_by_name[n]: i for i, n in enumerate(bundle.filenames)}
    y, keep = np.array([index_of[hasher.sha(o.meme_image)] for o in occ]), leak_free_mask(ds, hasher)
    if not np.array_equal(y[keep], bundle.history.train_meme_idx):
        raise SystemExit("thứ tự dữ liệu A khác với gói")
    encoder, cache = build_encoder(cfg["encoder"]), ROOT / "nop_reply/emb_cache"

    def reply_only(texts: list[str]) -> np.ndarray:
        out, some = np.zeros((len(texts), memes.shape[1]), dtype=np.float32), [i for i, t in enumerate(texts) if t.strip()]
        out[some] = encode_with_cache(encoder, [with_reply(EncoderInput("", (), ()), texts[i]) for i in some], "query", cache)
        return out

    has = np.array([bool(o.reply_text.strip()) for o in occ])
    old = np.zeros((len(occ), memes.shape[1]), dtype=np.float32)
    old[keep] = bundle.history.train_contexts
    todo, new = np.flatnonzero(has | ~keep), old.copy()
    new[todo] = encode_with_cache(encoder, [with_reply(context_input(occ[i].context, ds.media_root, hasher),
                                                       occ[i].reply_text) for i in todo], "query", cache)
    kept = [o for o, k in zip(occ, keep) if k]
    g = np.array(thread_keys(ds, hasher))[keep]
    fold = np.empty(len(g), dtype=np.int64)
    for i, f in enumerate(group_kfold(g, int(cfg["split"]["n_folds"]), int(cfg["seed"]))):
        fold[f.val_idx] = i
    if fold.max() + 1 != N_FOLDS:
        raise SystemExit(f"cấu hình chia {fold.max() + 1} fold, script cần {N_FOLDS}")

    exam_root, exam = read_contexts(ROOT / "de")
    replies = {str(r["context_id"]): r.get("reply_text") or "" for r in read_jsonl(ROOT / "de/contexts.jsonl")}
    exam_hasher, texts = ImageHasher(exam_root), [replies[c.context_id] for c in exam]
    inputs = [context_input(c, exam_root, exam_hasher) for c in exam]
    TMP.mkdir(parents=True, exist_ok=True)
    np.savez(TMP / "du_lieu.npz", memes=memes, fold=fold, clean=clean_mask(kept, g, hasher),
             a_old=old[keep], a_new=new[keep], a_rep=reply_only([o.reply_text for o in kept]), a_has=has[keep],
             a_length=np.array([len(o.context.root_text) + len(o.context.parent_text) for o in kept]), a_y=y[keep], a_g=g,
             e_old=encode_with_cache(encoder, inputs, "query", cache),
             e_new=encode_with_cache(encoder, [with_reply(i, t) for i, t in zip(inputs, texts)], "query", cache),
             e_rep=reply_only(texts), e_has=np.array([bool(t.strip()) for t in texts]),
             e_length=np.array([len(c.root_text) + len(c.parent_text) for c in exam]))
    print(f"{len(g)} lượt của A, {len(set(g))} bài gốc, {len(exam)} câu của đề", flush=True)


# ---------------------------------------------------------------- tầng 1
def stage1(train: dict, query: dict, memes: np.ndarray, cfgs):
    """Như xep_hang_lai.stage1, thêm đặc trưng đếm theo bài gốc. Trả (tên, đặc trưng, query, meme, thuộc ứng viên hẹp)."""
    import torch

    from scripts.xep_hang_lai import DEV, EPOCHS, centroid, max_sim, z
    from src.dual_encoder import train_dual_encoder

    m, n = len(memes), len(query["old"])
    t = {k: torch.as_tensor(v, device=DEV) for k, v in train.items() if k != "g"}
    q, mt = {k: torch.as_tensor(v, device=DEV) for k, v in query.items()}, torch.as_tensor(memes, device=DEV)
    duals = {}
    for view in ("old", "new"):
        s = [train_dual_encoder(train[view], train["y"], train["g"], memes, c, fixed_epochs=EPOCHS).score(query[view], memes)
             for c in cfgs]
        duals[view] = z(torch.as_tensor(np.mean(s, axis=0), device=DEV))
    scale = 10000 / len(train["y"])  # quy về cùng cỡ train
    counts = torch.bincount(t["y"], minlength=m).float() * scale
    # mỗi bài gốc chỉ tính một lần cho mỗi meme: mỗi lượt được chia đều theo số lượt cùng (bài gốc, meme)
    _, group = np.unique(train["g"], return_inverse=True)
    _, pair, size = np.unique(group.astype(np.int64) * m + train["y"], return_inverse=True, return_counts=True)
    share = torch.as_tensor(1.0 / size[pair], dtype=torch.float32, device=DEV)
    counts_g = torch.zeros(m, device=DEV).index_add_(0, t["y"], share) * scale
    near = torch.exp((mt @ mt.T - 1) / 0.03)
    sims = q["new"] @ t["new"].T
    top = torch.topk(sims, 200, dim=1)
    knn = torch.zeros(n, m, device=DEV).scatter_add_(1, t["y"][top.indices], top.values.clamp_min(0) ** 8)
    r = t["has"].nonzero()[:, 0]
    f = {"dual": (duals["old"] + duals["new"]) / 2, "dual_old": duals["old"], "dual_new": duals["new"],
         "pop": torch.log1p(counts).expand(n, m), "softpop": torch.log1p(near @ counts).expand(n, m),
         "cen_old": z(centroid(q["old"], t["old"], t["y"], m)), "cen_new": z(centroid(q["new"], t["new"], t["y"], m)),
         "knn": knn, "max": max_sim(sims, t["y"], m), "zero": q["new"] @ mt.T,
         "rep_cen": centroid(q["rep"], t["rep"][r], t["y"][r], m), "rep_max": max_sim(q["rep"] @ t["rep"][r].T, t["y"][r], m),
         "rep_zero": q["rep"] @ mt.T}
    f["cen"] = (f["cen_old"] + f["cen_new"]) / 2
    pop = z(f["pop"])
    f["chinh"] = f["dual"] + 0.5 * pop + 3.0 * f["cen"]
    f["gop"] = f["dual"] + 2.0 * pop + 2.0 * f["cen"]
    f["pop_bai"] = torch.log1p(counts_g).expand(n, m)
    f["softpop_bai"] = torch.log1p(near @ counts_g).expand(n, m)
    f["cen_bai"] = z(centroid(q["new"], t["new"] * share[:, None], t["y"], m))
    f["max_old"] = max_sim(q["old"] @ t["old"].T, t["y"], m)

    def candidates(sizes: dict[str, int]) -> torch.Tensor:
        mask = torch.zeros(n, m, dtype=torch.bool, device=DEV)
        for name, size in sizes.items():
            mask.scatter_(1, torch.topk(f[name], size).indices, True)
        return mask

    narrow = candidates(NARROW)
    rows, cols = (narrow | candidates(WIDE)).nonzero(as_tuple=True)
    feats = [f[k][rows, cols] for k in f]
    for name in ("dual", "cen", "chinh", "gop"):  # hạng trong hàng
        rank = torch.empty_like(f[name]).scatter_(1, f[name].argsort(1, descending=True),
                                                  torch.arange(m, device=DEV).float().expand(n, m))
        feats.append(torch.log1p(rank[rows, cols]))
    feats += [q["has"][rows].float(), q["length"][rows].float()]
    names = [*f, "r_dual", "r_cen", "r_chinh", "r_gop", "has", "length"]
    return (names, torch.stack(feats, 1).float().cpu().numpy(), rows.cpu().numpy(), cols.cpu().numpy(),
            narrow[rows, cols].cpu().numpy())


def save_part(name: str, x, rows, cols, narrow, query_ids=None, truth=None) -> None:
    """query_ids: vị trí của query trong A. truth: chỉ giữ query có đáp án trong ứng viên (phần chỉ dùng để học)."""
    if truth is not None:
        sel = (np.bincount(rows, weights=cols == truth[rows], minlength=len(truth)) > 0)[rows]
        x, rows, cols, narrow = x[sel], rows[sel], cols[sel], narrow[sel]
    np.save(TMP / f"{name}_x.npy", x)
    np.savez(TMP / f"{name}.npz", rows=rows if query_ids is None else query_ids[rows], cols=cols, narrow=narrow)


def dac_trung() -> None:
    from src.config import load_config
    from src.dual_encoder import DualEncoderConfig

    start = time.perf_counter()
    cfg = load_config(ROOT / "configs/context_ab.yaml")
    cfgs = [DualEncoderConfig.from_config(cfg["dual_encoder"], seed=int(s), k=K) for s in cfg["dual_encoder"]["seeds"]]
    with np.load(TMP / "du_lieu.npz") as f:
        d = {k: f[k] for k in f.files}
    memes, fold, y = d["memes"], d["fold"], d["a_y"]
    fields = ("old", "new", "rep", "has", "length")

    def take(idx: np.ndarray, query: bool) -> dict:
        return {k: d[f"a_{k}"][idx] for k in (*fields, *(() if query else ("y", "g")))}

    for i, j in itertools.combinations(range(N_FOLDS), 2):
        a, b = np.flatnonzero(fold == i), np.flatnonzero(fold == j)
        _, x, rows, cols, narrow = stage1(take(np.flatnonzero((fold != i) & (fold != j)), False),
                                          take(np.concatenate([a, b]), True), memes, cfgs)
        first = rows < len(a)
        save_part(f"trong_{j}_{i}", x[first], rows[first], cols[first], narrow[first], a, y[a])
        save_part(f"trong_{i}_{j}", x[~first], rows[~first] - len(a), cols[~first], narrow[~first], b, y[b])
        print(f"cặp fold {i},{j}: {time.perf_counter() - start:.0f}s", flush=True)
    found_narrow = found_wide = 0
    for i in range(N_FOLDS):
        v = np.flatnonzero(fold == i)
        _, x, rows, cols, narrow = stage1(take(np.flatnonzero(fold != i), False), take(v, True), memes, cfgs)
        right = cols == y[v][rows]
        found_narrow, found_wide = found_narrow + int((right & narrow).sum()), found_wide + int(right.sum())
        save_part(f"ngoai_{i}", x, rows, cols, narrow, v)
    names, x, rows, cols, narrow = stage1(take(np.arange(len(y)), False), {k: d[f"e_{k}"] for k in fields}, memes, cfgs)
    save_part("de", x, rows, cols, narrow)
    ceiling = np.array([found_narrow, found_wide]) / len(y)
    np.savez(TMP / "chung.npz", names=np.array(names), tran=ceiling)
    print(f"tầng 1 xong {time.perf_counter() - start:.0f}s; trần hẹp {ceiling[0]:.4f}, rộng {ceiling[1]:.4f}", flush=True)


# ---------------------------------------------------------------- tầng 2
def hoc(variant: str) -> None:
    import lightgbm as lgb

    from scripts.xep_hang_lai import LGB_SEEDS, PARAMS, ROUNDS

    start = time.perf_counter()
    weighted, extra, wide = VARIANTS[variant]
    with np.load(TMP / "du_lieu.npz") as f:
        y, g, has, n_exam = f["a_y"], f["a_g"], f["a_has"], len(f["e_has"])
    names = np.load(TMP / "chung.npz")["names"].tolist()
    use = [i for i, k in enumerate(names) if extra or k not in NEW_FEATURES]
    weight = exam_like_weights(g, has) if weighted else np.ones(len(y))

    def part(name: str):
        with np.load(TMP / f"{name}.npz") as f:
            rows, cols, narrow = f["rows"], f["cols"], f["narrow"]
        x = np.load(TMP / f"{name}_x.npy", mmap_mode="r")
        sel = np.arange(len(rows)) if wide else np.flatnonzero(narrow)
        return x[sel][:, use], rows[sel], cols[sel]

    def fit(parts: list[str]) -> list:
        xs, ls, gs, ws = [], [], [], []
        for name in parts:
            x, rows, cols = part(name)
            label = cols == y[rows]
            sel = (np.bincount(rows, weights=label, minlength=len(y)) > 0)[rows]
            kept = rows[sel]
            begin = np.flatnonzero(np.r_[True, np.diff(kept) != 0])
            xs.append(x[sel]), ls.append(label[sel].astype(int)), ws.append(weight[kept])
            gs.append(np.diff(np.r_[begin, len(kept)]))  # cỡ nhóm theo đúng thứ tự dòng
        data = lgb.Dataset(np.concatenate(xs), np.concatenate(ls), group=np.concatenate(gs), weight=np.concatenate(ws),
                           feature_name=[names[i] for i in use], free_raw_data=False)
        return [lgb.train({**PARAMS, "num_threads": THREADS, "seed": s}, data, ROUNDS) for s in LGB_SEEDS]

    def best(models: list, name: str, n: int) -> np.ndarray:
        """DEPTH meme đầu của mỗi query trong 0..n-1; hàng không có trong phần này để −1."""
        x, rows, cols = part(name)
        s = np.mean([b.predict(x, num_threads=THREADS) for b in models], axis=0)
        out, order = np.full((n, DEPTH), -1), np.lexsort((-s, rows))
        rows, cols = rows[order], cols[order]
        begin = np.flatnonzero(np.r_[True, np.diff(rows) != 0])
        pos = np.arange(len(rows)) - np.repeat(begin, np.diff(np.r_[begin, len(rows)]))
        head = pos < DEPTH
        out[rows[head], pos[head]] = cols[head]
        return out

    top = np.full((len(y), DEPTH), -1)
    for i in range(N_FOLDS):
        top = np.maximum(top, best(fit([f"trong_{i}_{j}" for j in range(N_FOLDS) if j != i]), f"ngoai_{i}", len(y)))
        print(f"{variant} fold {i + 1}: {time.perf_counter() - start:.0f}s", flush=True)
    final = fit([f"ngoai_{i}" for i in range(N_FOLDS)])
    (OUT / "models").mkdir(exist_ok=True)
    for s, b in zip(LGB_SEEDS, final):
        b.save_model(OUT / "models" / f"{variant}_s{s}.txt")
    gain = np.mean([b.feature_importance("gain") for b in final], axis=0)
    np.savez(TMP / f"hoc_{variant}.npz", a=top, de=best(final, "de", n_exam),
             quan_trong=np.array([f"{names[use[i]]} {gain[i] / gain.sum():.0%}" for i in np.argsort(-gain)[:8]]))
    print(f"{variant} xong {time.perf_counter() - start:.0f}s", flush=True)


# ---------------------------------------------------------------- chấm và ghi bài
def rrf(tops: list[np.ndarray], n_memes: int) -> np.ndarray:
    out, gain = np.empty((len(tops[0]), DEPTH), dtype=int), 1 / (20 + np.arange(DEPTH))
    for i in range(len(out)):
        s = np.zeros(n_memes)
        for t in tops:
            s[t[i][t[i] >= 0]] += gain[t[i] >= 0]
        out[i] = np.argsort(-s, kind="stable")[:DEPTH]
    return out


def chot() -> None:
    from src.predict_same_root import _write, load_bundle, read_contexts

    with np.load(TMP / "du_lieu.npz") as f:
        y, g, has, clean, fold, n_memes = f["a_y"], f["a_g"], f["a_has"], f["clean"], f["fold"], len(f["memes"])
    runs = {v: np.load(TMP / f"hoc_{v}.npz") for v in VARIANTS}
    a, de = {v: r["a"] for v, r in runs.items()}, {v: r["de"] for v, r in runs.items()}
    for tops in (a, de):
        tops["tb"] = rrf([tops[v] for v in BLEND], n_memes)
    hit = {v: (t[:, :K] == y[:, None]).any(1).astype(float) for v, t in a.items()}
    w = exam_like_weights(g, has)
    new = [v for v in hit if v != "goc"]
    nested, picked = np.empty(len(y)), []
    for i in range(N_FOLDS):  # chọn biến thể bằng các fold khác
        rest = fold != i
        picked.append(max(new, key=lambda v: np.average(hit[v][rest], weights=w[rest])))
        nested[fold == i] = hit[picked[-1]][fold == i]
    hit["chon_long_nhau"] = nested

    _, inv = np.unique(g, return_inverse=True)
    n_groups, rng = inv.max() + 1, np.random.default_rng(0)
    draws = np.stack([np.bincount(rng.integers(0, n_groups, n_groups), minlength=n_groups) for _ in range(4000)])

    def compare(h: np.ndarray, weights: np.ndarray) -> str:
        diff = np.bincount(inv, weights=(h - hit["goc"]) * weights, minlength=n_groups)
        boot = draws @ diff / (draws @ np.bincount(inv, weights=weights, minlength=n_groups))
        low, high = np.quantile(boot, [0.025, 0.975])
        return f"{diff.sum() / weights.sum():+.4f} [{low:+.4f}, {high:+.4f}]"

    ceiling = np.load(TMP / "chung.npz")["tran"]
    lines = [f"trần ứng viên (đều): hẹp {ceiling[0]:.4f}, rộng {ceiling[1]:.4f}",
             "| Cách | Giống đề | chênh với goc [CI 95%] | có reply | không reply | lượt sạch, chênh | Đều |", "|---|---|---|---|---|---|---|"]
    for v, h in hit.items():
        lines.append(f"| {v} | {np.average(h, weights=w):.4f} | {compare(h, w)} | {np.average(h[has], weights=w[has]):.4f} | "
                     f"{np.average(h[~has], weights=w[~has]):.4f} | {compare(h, w * clean)} | {h.mean():.4f} |")
    lines.append(f"mỗi fold chọn: {picked}")
    np.savez(OUT / "hits.npz", w=w, clean=clean, has=has, g=g, fold=fold, **hit)
    bundle, (_, exam) = load_bundle(ROOT / "same_root_bundle"), read_contexts(ROOT / "de")
    for v, t in de.items():
        if (t[:, :K] < 0).any():
            raise SystemExit(f"{v}: có câu thiếu ứng viên")
        path = _write(t[:, :K], exam, bundle, OUT / v, K)
        differ = np.mean([len(set(p) - set(q)) for p, q in zip(t[:, :K].tolist(), de["goc"][:, :K].tolist())])
        lines.append(f"{v}: {path} (khác goc {differ:.1f}/20)")
    lines += [f"đặc trưng của {v}: {', '.join(r['quan_trong'])}" for v, r in runs.items()]
    (OUT / "ket_qua.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "hoc":
        hoc(sys.argv[2])
    elif step in ("nap", "dac_trung", "chot"):
        {"nap": nap, "dac_trung": dac_trung, "chot": chot}[step]()
    else:
        raise SystemExit(__doc__)
