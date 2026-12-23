"""Test phần không cần model của src/qwen_embedder.py: cấu hình, fingerprint, cách dựng hội thoại.

Phần nạp model và forward chỉ kiểm tra trên Kaggle (KE_HOACH_PIPELINE.md §7.4), không chạy ở đây.
"""

from pathlib import Path

from src.inputs import EncoderInput
from src.qwen_embedder import QwenSettings, QwenVLEmbedder, build_conversation, normalize_instruction

CFG = {
    "name": "qwen3_vl_embedding", "model_id": "Qwen/Qwen3-VL-Embedding-2B", "dtype": "float16",
    "attn_implementation": "sdpa", "min_pixels": 4096, "max_pixels": 401408, "max_length": 512,
    "batch_size_meme": 16, "batch_size_context": 8, "dim": 2048,
    "query_instruction": "Retrieve a fitting meme", "doc_instruction": "Represent this meme.",
}


def test_settings_from_config_and_fingerprint_changes_with_config() -> None:
    base = QwenSettings.from_config(CFG)
    assert base.max_pixels == 401408 and base.dim == 2048
    other = QwenSettings.from_config({**CFG, "max_pixels": 200704})
    assert base.fingerprint != other.fingerprint
    assert base.fingerprint == QwenSettings.from_config(dict(CFG)).fingerprint


def test_building_embedder_does_not_load_model() -> None:
    embedder = QwenVLEmbedder.from_config(CFG)
    assert embedder.dim == 2048
    assert embedder._model is None


def test_normalize_instruction_adds_period_like_official_code() -> None:
    assert normalize_instruction("Retrieve a fitting meme") == "Retrieve a fitting meme."
    assert normalize_instruction("Represent this meme.") == "Represent this meme."
    assert normalize_instruction("  ") == "Represent the user's input."


def test_conversation_puts_images_before_text() -> None:
    item = EncoderInput("Bài đăng: xin chào", (Path("/d/a.jpg"), Path("/d/b.png")), ("k1", "k2"))
    conv = build_conversation(item, "Retrieve a fitting meme.", min_pixels=4096, max_pixels=401408)

    assert conv[0] == {"role": "system", "content": [{"type": "text", "text": "Retrieve a fitting meme."}]}
    content = conv[1]["content"]
    assert [c["type"] for c in content] == ["image", "image", "text"]
    assert content[0]["image"] == "file:///d/a.jpg"
    assert content[0]["max_pixels"] == 401408
    assert content[2]["text"] == "Bài đăng: xin chào"


def test_conversation_without_text_or_images() -> None:
    image_only = build_conversation(EncoderInput("", (Path("/d/a.jpg"),), ("k",)), "I.", 4096, 401408)
    assert [c["type"] for c in image_only[1]["content"]] == ["image"]
    empty = build_conversation(EncoderInput("", (), ()), "I.", 4096, 401408)
    assert empty[1]["content"] == [{"type": "text", "text": "NULL"}]


def test_drop_degenerate_images_keeps_normal_ones(tmp_path: Path) -> None:
    from PIL import Image

    from src.qwen_embedder import drop_degenerate_images

    thin, normal = tmp_path / "thin.png", tmp_path / "ok.png"
    Image.new("RGB", (1, 225)).save(thin)
    Image.new("RGB", (60, 40)).save(normal)

    out = drop_degenerate_images(EncoderInput("chào", (thin, normal), ("k1", "k2")))

    assert out == EncoderInput("chào", (normal,), ("k2",))
