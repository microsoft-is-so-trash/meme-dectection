"""Test cho src/meme_text.py: đọc câu trả lời VLM (kể cả hỏng) và dựng input từng biến thể."""

import json
from pathlib import Path

import pytest

from src.inputs import EncoderInput
from src.meme_text import MemeText, load_meme_texts, parse_reply, variant_input

ITEM = EncoderInput("", (Path("m.jpg"),), ("sha",))


def test_parse_json_inside_code_fence() -> None:
    raw = '```json\n{"chu": "HẾT  CÁCH\\nRỒI", "mo_ta": "bàn phím", "tinh_huong": "bó tay"}\n```'
    assert parse_reply(raw) == MemeText("HẾT CÁCH RỒI", "bàn phím", "bó tay")


def test_parse_truncated_json_recovers_closed_fields() -> None:
    assert parse_reply('{"chu": "a \\"b\\"", "mo_ta": "mèo", "tinh_huong": "khi đang') == MemeText('a "b"', "mèo", "")


def test_parse_garbage_returns_none() -> None:
    assert parse_reply("Xin lỗi, tôi không thể mô tả ảnh này.") is None


def test_load_counts_failures(tmp_path: Path) -> None:
    path = tmp_path / "t.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in [
        {"sha": "a", "raw": '{"chu": "", "mo_ta": "mèo", "tinh_huong": ""}'}, {"sha": "b", "raw": "?"}]), encoding="utf-8")
    texts, failed = load_meme_texts(path)
    assert failed == 1 and texts == {"a": MemeText("", "mèo", ""), "b": MemeText()}


def test_variants_differ_in_text_and_image() -> None:
    text = MemeText("chữ", "mèo", "bó tay")
    assert variant_input(ITEM, text, "ocr").text == "Chữ trong ảnh: chữ"
    assert variant_input(ITEM, text, "ocr_mota").text == "Chữ trong ảnh: chữ\nMô tả: mèo\nDùng khi: bó tay"
    assert variant_input(ITEM, text, "chi_chu").image_paths == ()
    assert variant_input(ITEM, MemeText(), "chi_chu") == ITEM  # không có chữ thì giữ ảnh
    with pytest.raises(ValueError, match="biến thể"):
        variant_input(ITEM, text, "khac")
