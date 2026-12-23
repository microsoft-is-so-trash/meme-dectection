"""Test tầng xếp lại: luật ghép điểm, bảng hit, lấy mẫu không lệch, mẫu hội thoại của reranker."""

import numpy as np
import pytest
from PIL import Image

from scripts.exp_rerank import build_report, hit_matrix, unbiased_subset
from src.inputs import EncoderInput
from src.qwen_reranker import RerankSettings, build_pair
from src.rerank import RULES, RerankRule, rerank

CAND = np.array([[10, 11, 12, 13]])
STAGE1 = np.array([[4.0, 3.0, 2.0, 1.0]], dtype=np.float32)
MODEL = np.array([[0.0, 0.0, 0.0, 9.0]], dtype=np.float32)


@pytest.mark.parametrize("rule, expected", [
    (RerankRule(), {10, 11}), (RerankRule(weight=float("inf")), {13, 10}), (RerankRule(slots=1), {10, 13}),
])
def test_rules_pick_expected_memes(rule, expected):
    assert set(rerank(CAND, STAGE1, MODEL, rule, 2)[0].tolist()) == expected


def test_rerank_rejects_shape_mismatch():
    with pytest.raises(ValueError):
        rerank(CAND, STAGE1, MODEL[:, :2], RerankRule(), 2)


def _fake(n_queries=60, depth=40, seed=0):
    rng = np.random.default_rng(seed)
    memes = np.array([rng.permutation(200)[:depth] for _ in range(n_queries)])
    stage1 = -np.sort(-rng.normal(size=memes.shape), axis=1).astype(np.float32)
    keys = np.array([f"B:{i}" if i < 20 else f"A:{i}" for i in range(n_queries)])
    reachable = np.arange(n_queries) % 3 != 0
    truth = np.where(reachable, memes[:, 30], 999)  # đáp án ở hạng 31 của tầng 1
    answers = dict(keys=keys, truth=truth, reachable=reachable, groups=keys, weight=np.ones(n_queries),
                   fold=np.where(np.arange(n_queries) < 20, -1, np.arange(n_queries) % 5))
    candidates = dict(keys=keys[reachable], memes=memes[reachable], stage1=stage1[reachable])
    perfect = {k: (row == t).astype(float).tolist() for k, row, t in zip(candidates["keys"].tolist(), candidates["memes"], truth[reachable])}
    return candidates, answers, perfect


def test_perfect_reranker_reaches_the_ceiling():
    candidates, answers, perfect = _fake()
    hits = hit_matrix(candidates, answers, perfect)
    assert hits[0].sum() == 0
    only = [i for i, r in enumerate(RULES) if np.isinf(r.weight)][0]
    assert hits[only].mean() == pytest.approx(answers["reachable"].mean())
    assert "chọn lồng nhau" in build_report(candidates, answers, perfect)


def test_partial_scores_keep_the_share_of_unreachable_queries():
    candidates, answers, perfect = _fake(n_queries=620)
    part = answers["fold"] >= 0
    some = dict(list(perfect.items())[: len(perfect) // 2])
    index = unbiased_subset(hit_matrix(candidates, answers, some), answers["reachable"], part)
    assert len(index) < part.sum()
    assert answers["reachable"][index].mean() == pytest.approx(answers["reachable"][part].mean(), abs=0.01)


def test_pair_follows_model_card_layout(tmp_path):
    Image.new("RGBA", (50, 40), (0, 0, 0, 0)).save(tmp_path / "m.png")
    image = EncoderInput("", (tmp_path / "m.png",), ("x",))
    pair = build_pair(EncoderInput("a" * 5000, image.image_paths, ("x",)), image, RerankSettings(max_query_chars=10))
    parts = pair[1]["content"]
    assert [p["type"] for p in parts] == ["text", "text", "image", "text", "text", "image"]
    assert parts[0]["text"].startswith("<Instruct>: ") and parts[1]["text"] == "<Query>:"
    assert parts[3]["text"] == "a" * 10 and parts[4]["text"] == "\n<Document>:"
    assert parts[5]["image"].getpixel((0, 0)) == (255, 255, 255)  # nền trong suốt thành trắng
