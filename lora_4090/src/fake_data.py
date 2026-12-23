"""Sinh DATA GIẢ đúng schema occurrence (Đề §4.1) để chạy thử pipeline khi chưa có data chính thức.

Input: thư mục đích + FakeSpec. Output: occurrences.jsonl, test_contexts.jsonl, test_answers.jsonl,
library.txt, README.txt và ảnh trong media/.
Vì sao: data giả cố ý chứa các 'bẫy' của data thật (ảnh trùng SHA khác tên, long-tail, thread nhiều
occurrence, parent trùng root, trường rỗng) và có tín hiệu chủ đề để kiểm tra mô hình học được gì đó.
Mọi số liệu trên data giả chỉ để kiểm tra code, KHÔNG đưa vào report.
"""

from __future__ import annotations

import json
import random
import shutil
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

IMAGE_SIZE = 32
SAME_AS_ROOT_PROB = 0.6
IN_TOPIC_PROB = 0.85
EMPTY_ROOT_TEXT_PROB = 0.2
OCR_PROB = 0.6
COPY_NAME_PROB = 0.3
ZIPF_EXPONENT = 1.2


@dataclass(frozen=True)
class FakeSpec:
    n_memes: int = 300
    n_threads: int = 400
    n_test: int = 100
    n_duplicates: int = 10
    max_occ_per_thread: int = 8
    seed: int = 0


@dataclass(frozen=True)
class Topic:
    root_phrase: str
    ocr_phrase: str
    function: str
    stance: str
    color: tuple[int, int, int]


TOPICS: tuple[Topic, ...] = (
    Topic("Con mèo nhà tôi hôm nay", "MÈO CƯỜI", "humor", "neutral", (230, 160, 60)),
    Topic("Mai thi cuối kỳ mà chưa học gì", "HỌC ĐI", "reaction", "neutral", (70, 110, 200)),
    Topic("Trận bóng đá tối qua", "GOAL", "reaction", "support", (40, 160, 70)),
    Topic("Quán bún chả này ngon", "ĐÓI QUÁ", "humor", "neutral", (200, 60, 60)),
    Topic("Sếp bắt làm thêm cuối tuần", "MỆT", "reaction", "oppose", (120, 120, 120)),
    Topic("Người yêu cũ nhắn tin", "THÔI XONG", "mockery", "mock", (220, 100, 180)),
    Topic("Leo rank cả đêm không lên", "GG", "humor", "neutral", (100, 60, 160)),
    Topic("Hà Nội hôm nay nóng 40 độ", "NÓNG", "reaction", "neutral", (240, 200, 40)),
    Topic("Cuối tháng hết tiền", "NGHÈO", "humor", "neutral", (60, 180, 180)),
    Topic("Ý kiến này sai hoàn toàn", "SAI RỒI", "disagreement", "oppose", (30, 30, 30)),
)
COMMENT_SUFFIXES: tuple[str, ...] = ("thật luôn", "ai cũng vậy", "chuẩn không cần chỉnh", "=)))")
REPLIES: tuple[str, ...] = ("", "", "=)))", "chuẩn", "đúng rồi", "haha")


@dataclass(frozen=True)
class FakeMeme:
    index: int
    topic: int
    path: str
    weight: float
    ocr_text: str
    copy_path: str | None


def _draw_image(path: Path, color: tuple[int, int, int], seed: int) -> None:
    """Ảnh nhỏ: màu nền theo chủ đề + ô vuông vị trí theo seed, để mỗi ảnh có SHA riêng."""
    rng = random.Random(seed)
    base = tuple(max(0, min(255, c + rng.randint(-25, 25))) for c in color)
    image = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), base)
    x, y = rng.randint(0, IMAGE_SIZE - 9), rng.randint(0, IMAGE_SIZE - 9)
    ImageDraw.Draw(image).rectangle((x, y, x + 8, y + 8), fill=(255 - base[0], 255 - base[1], 255 - base[2]))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG" if path.suffix == ".png" else "JPEG", quality=90)


def _make_memes(root: Path, spec: FakeSpec, rng: random.Random) -> tuple[FakeMeme, ...]:
    memes = []
    for i in range(spec.n_memes):
        topic = i % len(TOPICS)
        rank_in_topic = i // len(TOPICS)
        path = f"media/meme_{i:04d}.{'png' if i % 2 == 0 else 'jpg'}"
        _draw_image(root / path, TOPICS[topic].color, seed=spec.seed * 100_000 + i)
        copy_path = None
        if i < spec.n_duplicates:
            copy_path = path.replace(f"meme_{i:04d}", f"meme_{i:04d}_copy")
            shutil.copyfile(root / path, root / copy_path)
        ocr = TOPICS[topic].ocr_phrase if rng.random() < OCR_PROB else ""
        weight = 1.0 / (rank_in_topic + 1) ** ZIPF_EXPONENT
        memes.append(FakeMeme(i, topic, path, weight, ocr, copy_path))
    return tuple(memes)


def _pick_meme(rng: random.Random, memes: tuple[FakeMeme, ...], topic: int) -> tuple[FakeMeme, str]:
    pool = [m for m in memes if m.topic == topic] if rng.random() < IN_TOPIC_PROB else list(memes)
    meme = rng.choices(pool, weights=[m.weight for m in pool])[0]
    use_copy = meme.copy_path is not None and rng.random() < COPY_NAME_PROB
    return meme, (meme.copy_path if use_copy else meme.path)


def _make_context(root: Path, rng: random.Random, thread_id: str, topic: int, seed: int) -> dict:
    """Root + parent của một context. parent trùng root với xác suất SAME_AS_ROOT_PROB."""
    t = TOPICS[topic]
    root_text = "" if rng.random() < EMPTY_ROOT_TEXT_PROB else t.root_phrase
    root_image = f"media/ctx_{thread_id}.jpg"
    if not (root / root_image).exists():
        _draw_image(root / root_image, t.color, seed=seed)
    if rng.random() < SAME_AS_ROOT_PROB:
        return {"root_text": root_text, "root_image": [root_image], "parent_text": root_text,
                "parent_image": [root_image], "thread_depth": 1}
    parent_image: list[str] = []
    if rng.random() < 0.5:
        parent_image = [f"media/ctxp_{thread_id}_{rng.randint(0, 9999):04d}.jpg"]
        _draw_image(root / parent_image[0], t.color, seed=seed + 1 + rng.randint(0, 9999))
    parent_text = f"{t.root_phrase.split()[0]} {rng.choice(COMMENT_SUFFIXES)}"
    return {"root_text": root_text, "root_image": [root_image], "parent_text": parent_text,
            "parent_image": parent_image, "thread_depth": 2}


def _make_train_rows(root: Path, spec: FakeSpec, rng: random.Random, memes: tuple[FakeMeme, ...]) -> list[dict]:
    rows = []
    for t in range(spec.n_threads):
        thread_id, topic = f"T{t:05d}", rng.randrange(len(TOPICS))
        n_occ = min(spec.max_occ_per_thread, 1 + int(rng.expovariate(0.6)))
        for j in range(n_occ):
            ctx = _make_context(root, rng, thread_id, topic, seed=spec.seed * 1_000_000 + t * 100 + j)
            meme, meme_path = _pick_meme(rng, memes, topic)
            labels = {"target": "entity_in_context", "stance": TOPICS[meme.topic].stance,
                      "function": TOPICS[meme.topic].function, "context_requirement": "root_needed",
                      "confidence": 2}
            rows.append({"occurrence_id": f"O{len(rows):06d}", "thread_id": thread_id, **ctx,
                         "reply_text": rng.choice(REPLIES), "meme_image": meme_path,
                         "ocr_text": meme.ocr_text, "labels": labels})
    return rows


def _make_test(root: Path, spec: FakeSpec, rng: random.Random, memes: tuple[FakeMeme, ...]) -> tuple[list, list]:
    contexts, answers = [], []
    for k in range(spec.n_test):
        thread_id, topic = f"X{k:05d}", rng.randrange(len(TOPICS))
        ctx = _make_context(root, rng, thread_id, topic, seed=spec.seed * 1_000_000 + 900_000 + k)
        context_id = f"CTX_{k + 1:03d}"
        contexts.append({"context_id": context_id, "thread_id": thread_id, **ctx})
        answers.append({"context_id": context_id, "meme_image": _pick_meme(rng, memes, topic)[1]})
    return contexts, answers


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def generate(root: Path, spec: FakeSpec = FakeSpec()) -> None:
    """Sinh toàn bộ data giả vào thư mục root (tạo mới nếu chưa có)."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    rng = random.Random(spec.seed)
    memes = _make_memes(root, spec, rng)
    _write_jsonl(root / "occurrences.jsonl", _make_train_rows(root, spec, rng, memes))
    contexts, answers = _make_test(root, spec, rng, memes)
    _write_jsonl(root / "test_contexts.jsonl", contexts)
    _write_jsonl(root / "test_answers.jsonl", answers)
    library = [m.path for m in memes] + [m.copy_path for m in memes if m.copy_path]
    (root / "library.txt").write_text("\n".join(library) + "\n", encoding="utf-8")
    (root / "README.txt").write_text(
        "DATA GIẢ sinh bởi src/fake_data.py. Chỉ dùng để kiểm tra code, không dùng cho report.\n"
        "test_answers.jsonl là đáp án giả để tự chấm; data thật không có file này.\n",
        encoding="utf-8",
    )
