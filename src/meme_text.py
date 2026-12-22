"""Chữ cho meme: đọc kết quả VLM (OCR + mô tả) và dựng input cho encoder theo từng biến thể.

Input: file JSONL mỗi dòng {sha, raw} do scripts/describe_memes.py sinh từ ảnh meme.
Output: MemeText theo SHA; EncoderInput cho biến thể 'ocr', 'ocr_mota' (kèm ảnh) hoặc 'chi_chu' (không ảnh).
Vì sao nhiều biến thể: chưa biết phần nào giúp ích (chữ trên ảnh hay mô tả), nên đo riêng thành ablation.
Mô tả chỉ sinh từ ảnh meme, không dùng context hay nhãn, nên không rò rỉ đáp án.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from src.inputs import EncoderInput

VARIANTS: tuple[str, ...] = ("ocr", "ocr_mota", "chi_chu")
FIELDS: tuple[str, ...] = ("chu", "mo_ta", "tinh_huong")
MAX_FIELD_CHARS = 400
PROMPT = (
    "Đây là một ảnh meme dùng để trả lời bình luận trên mạng xã hội Việt Nam. "
    "Chỉ trả về một JSON với đúng 3 khoá:\n"
    '"chu": chép nguyên văn mọi chữ trong ảnh, giữ dấu tiếng Việt, để "" nếu không có chữ;\n'
    '"mo_ta": một câu ngắn tả nhân vật, biểu cảm và hành động;\n'
    '"tinh_huong": một câu ngắn nêu người ta gửi ảnh này để đáp lại điều gì, với thái độ gì.'
)


@dataclass(frozen=True)
class MemeText:
    chu: str = ""
    mo_ta: str = ""
    tinh_huong: str = ""


def parse_reply(raw: str) -> MemeText | None:
    """Đọc JSON trong câu trả lời của VLM; None nếu không lấy được trường nào (nơi gọi phải đếm và báo)."""
    values = {}
    match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if match:
        try:
            loaded = json.loads(match.group(0), strict=False)
            values = {k: loaded.get(k) for k in FIELDS} if isinstance(loaded, dict) else {}
        except json.JSONDecodeError:
            values = {}
    if not any(values.values()):  # JSON bị cắt cụt vì hết token: vớt từng trường đã đóng ngoặc kép
        values = {k: m.group(1).replace('\\"', '"').replace("\\n", " ") for k in FIELDS
                  if (m := re.search(rf'"{k}"\s*:\s*"((?:[^"\\]|\\.)*)"', raw))}
    if not values:
        return None
    clean = {k: " ".join(str(v or "").split())[:MAX_FIELD_CHARS] for k, v in values.items()}
    return MemeText(**clean)


def load_meme_texts(path: Path) -> tuple[dict[str, MemeText], int]:
    """(bảng SHA → chữ, số meme không đọc được câu trả lời)."""
    texts, failed = {}, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        parsed = parse_reply(row["raw"])
        failed += parsed is None
        texts[row["sha"]] = parsed or MemeText()
    return texts, failed


def variant_input(item: EncoderInput, text: MemeText, variant: str) -> EncoderInput:
    if variant not in VARIANTS:
        raise ValueError(f"không có biến thể '{variant}'; hỗ trợ {VARIANTS}")
    parts = [f"Chữ trong ảnh: {text.chu}"] if text.chu else []
    if variant != "ocr":
        parts += [f"Mô tả: {text.mo_ta}"] if text.mo_ta else []
        parts += [f"Dùng khi: {text.tinh_huong}"] if text.tinh_huong else []
    joined = "\n".join(parts)
    if variant == "chi_chu" and joined:
        return EncoderInput(joined, (), ())
    return EncoderInput(joined, item.image_paths, item.image_keys)
