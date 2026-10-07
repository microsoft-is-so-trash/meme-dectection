#!/usr/bin/env python3
"""Dựng tự động ấn phẩm quảng cáo (video, poster, carousel) cho PTIT YES Vòng 2.

Các khóa định dạng trong video.json (đều tùy chọn):
    "ratio": "9:16" | "4:5" | "1:1" | "16:9"           (mặc định 9:16)
    "max_seconds": 20                                  (độ dài tối đa video)
    "outputs": ["video", "poster", "carousel"]         (mặc định ["video", "poster"])
    "product_name": "..."                              (dùng khi không có ảnh)

Đầu vào: một thư mục thi, ví dụ Desktop/thi/
    video.json      kịch bản do chatbot xuất ra (phần H của gói CHỐT)
    anh/            ảnh sản phẩm BTC đưa (đặt tên 1.jpg, 2.jpg... theo thứ tự đã gửi chatbot)
    giong/          giọng đọc tự thu: 1 file cho cả video, HOẶC mỗi cảnh 1 file (1.m4a, 2.m4a...)
    nhac/           (tùy chọn) 1 file nhạc nền miễn phí bản quyền

Chạy:  python make_video.py <thư mục thi>
Kết quả trong <thư mục thi>/out/: quang-cao.mp4, poster.png, storyboard.png

Cần: Python 3.10+, `pip install pillow imageio-ffmpeg` (hoặc ffmpeg có sẵn trong PATH).
Tùy chọn: `pip install edge-tts` để tự đọc lời bằng giọng máy khi chưa có file giọng.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

FPS = 30
ZOOM = 0.08                 # phóng to chậm 8% mỗi cảnh
# Bố cục theo tỉ lệ khung. top/bottom/left/right = vùng an toàn (giao diện nền tảng che).
LAYOUTS = {
    "9:16": dict(W=1080, H=1920, top=120, bottom=380, left=48, right=108, title_top=210,
                 card=(880, 860), card_cy=900, cta_card=(700, 560), cta_cy=650, cta_top=990,
                 title_size=76, cap_size=50, cta_size=66, label_size=30, cap_lines=3),
    "4:5": dict(W=1080, H=1350, top=50, bottom=60, left=48, right=60, title_top=120,
                card=(820, 600), card_cy=620, cta_card=(560, 380), cta_cy=480, cta_top=730,
                title_size=68, cap_size=44, cta_size=58, label_size=26, cap_lines=2),
    "1:1": dict(W=1080, H=1080, top=40, bottom=50, left=40, right=60, title_top=100,
                card=(760, 440), card_cy=500, cta_card=(480, 300), cta_cy=390, cta_top=580,
                title_size=62, cap_size=40, cta_size=54, label_size=24, cap_lines=2),
    "16:9": dict(W=1920, H=1080, top=40, bottom=50, left=40, right=60, title_top=100,
                 card=(900, 620), card_cy=545, cta_card=(560, 400), cta_cy=450, cta_top=680,
                 title_size=64, cap_size=44, cta_size=56, label_size=26, cap_lines=2),
}
L = LAYOUTS["9:16"]
W, H = L["W"], L["H"]
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXT = {".mp4", ".mov", ".webm", ".m4v"}   # clip Flow/Veo đặt chung trong anh/
AUDIO_EXT = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".flac", ".webm", ".mp4", ".3gp", ".amr"}


# ---------------------------------------------------------------- tiện ích

def set_layout(ratio: str) -> None:
    global L, W, H
    key = str(ratio or "9:16").replace("x", ":").replace("/", ":").strip()
    if key not in LAYOUTS:
        print(f"  [CẢNH BÁO] Tỉ lệ '{ratio}' chưa hỗ trợ, dùng 9:16. Hỗ trợ: {', '.join(LAYOUTS)}")
        key = "9:16"
    L = LAYOUTS[key]
    W, H = L["W"], L["H"]

def die(msg: str) -> None:
    print(f"\n[LỖI] {msg}")
    sys.exit(1)


def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # type: ignore
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        die("Không tìm thấy ffmpeg. Chạy: pip install imageio-ffmpeg")
    return ""


FFMPEG = ""


def run_ff(args: list[str]) -> str:
    p = subprocess.run([FFMPEG, "-hide_banner", "-y", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        die("ffmpeg lỗi:\n" + p.stderr[-1500:])
    return p.stderr


def natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.stem)]


def list_files(folder: Path, exts: set[str]) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted([f for f in folder.iterdir() if f.suffix.lower() in exts], key=natural_key)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text or "").strip()


def syllables(text: str) -> int:
    return max(1, len(re.findall(r"\w+", text)))


def hex_rgb(value: str, default: tuple[int, int, int]) -> tuple[int, int, int]:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (value or "").strip())
    if not m:
        return default
    v = m.group(1)
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def luminance(rgb) -> float:
    r, g, b = rgb
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# ---------------------------------------------------------------- font

FONT_CANDIDATES = {
    "bold": ["BeVietnamPro-ExtraBold.ttf", "BeVietnamPro-Bold.ttf", "Montserrat-Bold.ttf", "Roboto-Bold.ttf",
             "segoeuib.ttf", "arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"],
    "semi": ["BeVietnamPro-SemiBold.ttf", "BeVietnamPro-Medium.ttf", "Montserrat-SemiBold.ttf", "Roboto-Medium.ttf",
             "seguisb.ttf", "segoeuib.ttf", "arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"],
}
FONT_DIRS = [Path(__file__).parent / "fonts", Path("C:/Windows/Fonts"),
             Path.home() / "AppData/Local/Microsoft/Windows/Fonts", Path("/Library/Fonts"),
             Path("/System/Library/Fonts/Supplemental"), Path("/usr/share/fonts/truetype/dejavu"),
             Path("/usr/share/fonts/truetype"), Path.home() / ".fonts"]
_font_cache: dict = {}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key in _font_cache:
        return _font_cache[key]
    for name in FONT_CANDIDATES[kind]:
        for d in FONT_DIRS:
            f = d / name
            if f.is_file():
                _font_cache[key] = ImageFont.truetype(str(f), size)
                return _font_cache[key]
    die("Không tìm thấy font hỗ trợ tiếng Việt. Tải Be Vietnam Pro (Google Fonts) vào scripts/fonts/")
    raise SystemExit


def wrap(text: str, f: ImageFont.FreeTypeFont, max_w: int, max_lines: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if f.getlength(test) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        print(f"  [CẢNH BÁO] Chữ quá dài, đã cắt còn {max_lines} dòng: {text}")
        lines = lines[:max_lines]
    return lines


def fit_lines(text: str, kind: str, size: int, max_w: int, max_lines: int, min_ratio: float = 0.7):
    """Thu nhỏ chữ dần (tối đa còn 70%) để vừa 1 dòng; vẫn không vừa thì xuống dòng ở cỡ nhỏ nhất."""
    s_ = size
    while s_ >= int(size * min_ratio):
        f = font(kind, s_)
        if f.getlength(text) <= max_w:
            return f, [text]
        s_ -= 2
    f = font(kind, int(size * min_ratio))
    return f, wrap(text, f, max_w, max_lines)


def text_block(draw: ImageDraw.ImageDraw, lines: list[str], f, cx: int, top: int, fill, box=None,
               pad=(28, 18), radius=24, line_gap=10, stroke=0) -> int:
    """Vẽ khối chữ căn giữa theo cx, trả về y đáy khối."""
    if not lines:
        return top
    asc, desc = f.getmetrics()
    lh = asc + desc
    widths = [f.getlength(l) for l in lines]
    bw = max(widths) + 2 * pad[0]
    bh = lh * len(lines) + line_gap * (len(lines) - 1) + 2 * pad[1]
    x0 = int(cx - bw / 2)
    if box:
        draw.rounded_rectangle([x0, top, x0 + bw, top + bh], radius=radius, fill=box)
    y = top + pad[1]
    for line, lw in zip(lines, widths):
        draw.text((cx - lw / 2, y), line, font=f, fill=fill,
                  stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += lh + line_gap
    return top + bh


# ---------------------------------------------------------------- ảnh nền

def cover(img: Image.Image, w: int, h: int) -> Image.Image:
    return ImageOps.fit(img, (w, h), Image.LANCZOS)


def contain(img: Image.Image, w: int, h: int) -> Image.Image:
    im = img.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    return im


def rounded(img: Image.Image, r: int) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.size[0] - 1, img.size[1] - 1], radius=r, fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def paste_card(base: Image.Image, img: Image.Image, box_w: int, box_h: int, cy: int, scale: float) -> None:
    card = rounded(contain(img, int(box_w * scale), int(box_h * scale)), int(36 * scale))
    cx = base.size[0] // 2
    x, y = cx - card.size[0] // 2, cy - card.size[1] // 2
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([x + 10, y + 24, x + card.size[0] + 10, y + card.size[1] + 24],
                         radius=int(36 * scale), fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(int(28 * scale)))
    base.alpha_composite(shadow)
    base.alpha_composite(card, (x, y))


def build_base(img: Image.Image, mode: str, brand, is_cta: bool) -> Image.Image:
    """Ảnh nền to hơn khung 10% để có chỗ zoom."""
    s = 1.0 + ZOOM + 0.02
    bw, bh = int(W * s), int(H * s)
    small = cover(img, bw // 4, bh // 4).filter(ImageFilter.GaussianBlur(10))
    base = small.resize((bw, bh), Image.BILINEAR).convert("RGBA")
    if is_cta:
        base.alpha_composite(Image.new("RGBA", base.size, (*brand, 215)))
        paste_card(base, img, *L["cta_card"], int(L["cta_cy"] * s), s)
    elif mode == "cover":
        base = cover(img, bw, bh).convert("RGBA")
    elif mode == "blur":   # cảnh nói về nỗi đau: không khoe sản phẩm, chỉ nền mờ + chữ
        base.alpha_composite(Image.new("RGBA", base.size, (0, 0, 0, 150)))
    else:
        base.alpha_composite(Image.new("RGBA", base.size, (0, 0, 0, 95)))
        paste_card(base, img, *L["card"], int(L["card_cy"] * s), s)   # vùng giữa tiêu đề và phụ đề
    if mode == "cover" and not is_cta:
        grad = Image.new("L", (1, bh))
        for yy in range(bh):
            t = yy / bh
            grad.putpixel((0, yy), int(170 * max(0, 0.25 - t) / 0.25 + 190 * max(0, t - 0.6) / 0.4))
        dark = Image.new("RGBA", base.size, (0, 0, 0, 255))
        dark.putalpha(grad.resize(base.size))
        base.alpha_composite(dark)
    return base.convert("RGB")


def build_overlay(scene: dict, spec: dict, brand, accent, is_cta: bool, mode: str = "card") -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx = (L["left"] + W - L["right"]) // 2
    inner = W - L["left"] - L["right"]
    label = nfc(spec.get("label") or "#QuảngCáo · Có sử dụng AI")
    lf = font("semi", L["label_size"])
    text_block(d, [label], lf, L["left"] + int(lf.getlength(label) / 2) + 20, L["top"] + 10, (255, 255, 255),
               box=(0, 0, 0, 120), pad=(20, 10), radius=18)

    title = nfc(scene.get("title", ""))
    if title:
        big = mode == "blur" and not is_cta   # cảnh nền mờ: tiêu đề to, đặt giữa khung
        if big:
            tf = font("bold", int(L["title_size"] * 1.35))
            lines = wrap(title, tf, inner - 112, 3)
        else:
            tf, lines = fit_lines(title, "bold", L["title_size"], inner - 112, 2)
        tcol = (20, 20, 20) if luminance(accent) > 140 else (255, 255, 255)
        ttop = L["card_cy"] - 140 if big else L["title_top"]
        text_block(d, lines, tf, cx, ttop, tcol, box=(*accent, 245), pad=(34, 18), radius=28)

    if is_cta:
        cta = nfc(scene.get("cta") or scene.get("title") or "")
        cf, lines = fit_lines(cta, "bold", L["cta_size"], inner - 122, 2)
        ccol = (20, 20, 20) if luminance(accent) > 140 else (255, 255, 255)
        text_block(d, lines, cf, cx, L["cta_top"], ccol, box=(*accent, 255), pad=(44, 30), radius=60)

    cap = nfc(scene.get("caption", ""))
    if cap:
        capf = font("semi", L["cap_size"])
        lines = wrap(cap, capf, inner - 92, L["cap_lines"])
        asc, desc = capf.getmetrics()
        bh = (asc + desc) * len(lines) + 10 * (len(lines) - 1) + 36
        top = H - L["bottom"] - 20 - bh
        text_block(d, lines, capf, cx, top, (255, 255, 255), box=(0, 0, 0, 165), pad=(30, 18), radius=22)
    return ov


def frame_at(base: Image.Image, overlay: Image.Image, p: float) -> Image.Image:
    bw, bh = base.size
    # cửa sổ cắt thu nhỏ dần theo p (0 -> 1) => hiệu ứng phóng to chậm ZOOM%
    scale_now = (1.0 + ZOOM + 0.02) / (1.0 + ZOOM * p)
    cw, ch = min(W * scale_now, bw), min(H * scale_now, bh)
    x0, y0 = max(0.0, (bw - cw) / 2), max(0.0, (bh - ch) / 2)   # chặn sai số làm tròn
    fr = base.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    fr.paste(overlay, (0, 0), overlay)
    return fr


# ---------------------------------------------------------------- âm thanh

def to_wav(src: Path, dst: Path, trim_start: bool = True) -> None:
    af = "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05" if trim_start else "anull"
    # cắt cả khoảng lặng cuối bằng cách đảo chiều 2 lần
    af += ",areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.15,areverse"
    run_ff(["-i", str(src), "-vn", "-ac", "1", "-ar", "48000", "-af", af, str(dst)])


def wav_len(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / float(w.getframerate())


def detect_silences(path: Path) -> list[tuple[float, float]]:
    log = run_ff(["-i", str(path), "-af", "silencedetect=noise=-35dB:d=0.22", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return list(zip(starts, ends))


def split_points(path: Path, total: float, weights: list[int]) -> list[float]:
    """Tìm ranh giới giữa các cảnh trong 1 file giọng: khớp chỗ ngắt nghỉ gần nhất với tỉ lệ số tiếng."""
    n = len(weights)
    acc, expected = 0, []
    for w_ in weights[:-1]:
        acc += w_
        expected.append(total * acc / sum(weights))
    mids = [(a + b) / 2 for a, b in detect_silences(path) if 0.3 < (a + b) / 2 < total - 0.3]
    cuts, prev = [], 0.0
    for i, e in enumerate(expected):
        cands = [m for m in mids if m > prev + 0.6 and m not in cuts]
        best = min(cands, key=lambda m: abs(m - e)) if cands else None
        if best is None or abs(best - e) > total / n * 0.6:
            best = max(e, prev + 0.6)
        cuts.append(best)
        prev = best
    bounds = [0.0, *cuts, total]
    return [bounds[i + 1] - bounds[i] for i in range(n)]


def gemini_tts_scenes(texts: list[str], folder: Path, spec: dict) -> list[Path]:
    """Giọng máy bằng Gemini TTS (cần biến môi trường GEMINI_API_KEY lấy miễn phí ở aistudio.google.com).
    Lỗi gì cũng trả về [] để chuyển sang phương án sau."""
    import base64
    import os
    import urllib.request
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return []
    model = spec.get("gemini_tts_model", "gemini-2.5-flash-preview-tts")
    voice = spec.get("gemini_voice", "Kore")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    out: list[Path] = []
    try:
        for i, t in enumerate(texts, 1):
            body = {"contents": [{"parts": [{"text": t}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"],
                                         "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
            req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                data = json.loads(r.read().decode("utf-8"))
            pcm = base64.b64decode(data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            p = folder / f"gem_{i}.wav"
            with wave.open(str(p), "wb") as w:          # Gemini trả PCM 16-bit, 24 kHz, mono
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(pcm)
            out.append(p)
    except Exception as e:
        print(f"  [CẢNH BÁO] Gemini TTS lỗi ({e.__class__.__name__}) -> thử edge-tts.")
        return []
    return out


FORBIDDEN = ["nhất", "số 1", "số một", "duy nhất", "100%", "chữa", "trị", "khỏi bệnh", "no.1", "best",
             "tốt hơn", "hơn hẳn", "đỉnh nhất"]


def check_spec(spec: dict) -> int:
    """Tự soát kịch bản trước khi dựng. Trả về số cảnh báo (không chặn việc dựng)."""
    warns = []
    scenes = spec.get("scenes", [])
    max_sec = float(spec.get("max_seconds", 20))
    label = spec.get("label") or "#QuảngCáo"
    if "quảngcáo" not in label.lower().replace(" ", "") and "#ad" not in label.lower():
        warns.append("Nhãn thiếu '#QuảngCáo' (Luật Quảng cáo sửa đổi 2025).")
    if not any(sc.get("type") == "cta" for sc in scenes):
        warns.append("Không có cảnh CTA (\"type\": \"cta\"). Script sẽ coi cảnh cuối là CTA.")
    spoken = 0
    for i, sc in enumerate(scenes, 1):
        title = nfc(sc.get("title", ""))
        if len(title.split()) > 7:
            warns.append(f"Cảnh {i}: tiêu đề {len(title.split())} từ (nên ≤7).")
        spoken += syllables(sc.get("say") or sc.get("caption", ""))
        blob = " ".join(nfc(sc.get(k, "")) for k in ("title", "caption", "say", "cta")).lower()
        for w_ in FORBIDDEN:
            if re.search(r"(?<!\w)" + re.escape(w_) + r"(?!\w)", blob):
                warns.append(f"Cảnh {i}: có từ cần kiểm tra '{w_}' (từ cấm nếu không có tài liệu chứng minh).")
    budget = int(max_sec * 2.8)
    if "video" in {o.lower() for o in spec.get("outputs", ["video"])} and spoken > budget:
        warns.append(f"Lời đọc {spoken} tiếng > ~{budget} tiếng cho {max_sec:.0f}s: dễ phải tăng tốc giọng.")
    print("KIỂM TRA TỰ ĐỘNG: " + ("OK" if not warns else f"{len(warns)} cảnh báo"))
    for w_ in warns:
        print("  - " + w_)
    return len(warns)


def tts_scenes(texts: list[str], folder: Path, voice: str) -> list[Path]:
    """Giọng máy dự phòng. Lỗi (chưa cài, mất mạng) thì trả về [] để vẫn ra video có nhạc + phụ đề."""
    try:
        import asyncio
        import edge_tts  # type: ignore
    except ImportError:
        print("  [CẢNH BÁO] Chưa cài edge-tts (pip install edge-tts) -> dựng video không có giọng.")
        return []
    out: list[Path] = []

    async def go():
        for i, t in enumerate(texts, 1):
            p = folder / f"tts_{i}.mp3"
            await edge_tts.Communicate(t, voice, rate="+8%").save(str(p))
            out.append(p)
    try:
        asyncio.run(go())
    except Exception as e:  # mất mạng, dịch vụ đổi API...
        print(f"  [CẢNH BÁO] edge-tts lỗi ({e.__class__.__name__}) -> dựng video không có giọng.")
        return []
    return out


def prepare_audio(root: Path, scenes: list[dict], spec: dict, tmp: Path, max_sec: float,
                  allow_silent_bg: bool = False):
    files = list_files(root / "giong", AUDIO_EXT)
    # "say" = câu đọc (vd "ba lẻ tư"), "caption" = chữ hiện trên màn hình (vd "304")
    texts = [nfc(s.get("say") or s.get("caption", "")) for s in scenes]
    n = len(scenes)
    if not files and spec.get("tts", True):
        print("  Chưa có file giọng -> thử giọng máy: Gemini TTS (nếu có GEMINI_API_KEY), rồi edge-tts...")
        files = gemini_tts_scenes(texts, tmp, spec) or tts_scenes(texts, tmp, spec.get("tts_voice", "vi-VN-HoaiMyNeural"))

    if len(files) == n:
        wavs, durs = [], []
        for i, f in enumerate(files):
            w_ = tmp / f"v{i}.wav"
            to_wav(f, w_)
            wavs.append(w_)
            durs.append(wav_len(w_) + 0.25)
        lst = tmp / "concat.txt"
        parts = []
        for i, w_ in enumerate(wavs):
            pad = tmp / f"p{i}.wav"
            run_ff(["-i", str(w_), "-af", "apad=pad_dur=0.25", str(pad)])
            parts.append(pad)
        lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
        voice = tmp / "voice.wav"
        run_ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(voice)])
        mode = f"{n} file giọng (mỗi cảnh 1 file)"
    elif len(files) == 1:
        voice = tmp / "voice.wav"
        to_wav(files[0], voice)
        total = wav_len(voice)
        durs = split_points(voice, total, [syllables(t) for t in texts])
        mode = "1 file giọng, tự tìm chỗ ngắt nghỉ để chia cảnh"
    elif not files:
        voice = None
        durs = [max(2.0, syllables(t) / 3.0) for t in texts]
        mode = ("KHÔNG có giọng đọc: dùng âm thanh của clip Veo" if allow_silent_bg
                else "KHÔNG có giọng đọc (chỉ nhạc) - TikTok yêu cầu có âm thanh, nên thu giọng!")
    else:
        die(f"giong/ có {len(files)} file nhưng kịch bản có {n} cảnh. Để 1 file, hoặc đúng {n} file.")

    durs[-1] += 0.5  # giữ end card thêm nửa giây
    total = sum(durs)
    tempo = 1.0
    if total > max_sec:
        tempo = total / (max_sec - 0.1)
        if tempo > 1.35:
            die(f"Lời đọc dài {total:.1f}s, vượt {max_sec}s quá nhiều. Rút bớt lời rồi thu lại.")
        print(f"  Video {total:.1f}s > {max_sec}s -> tăng tốc giọng x{tempo:.2f}")
        durs = [d_ / tempo for d_ in durs]
        if voice:
            fast = tmp / "voice_fast.wav"
            run_ff(["-i", str(voice), "-af", f"atempo={tempo:.4f}", str(fast)])
            voice = fast
    return voice, durs, mode


# ---------------------------------------------------------------- dựng

def placeholder_image(spec: dict, brand) -> Image.Image:
    """Không có ảnh: tạo thẻ chữ tên sản phẩm trên nền màu thương hiệu."""
    im = Image.new("RGB", (1000, 1000), brand)
    d = ImageDraw.Draw(im)
    name = nfc(spec.get("product_name") or "Sản phẩm")
    f = font("bold", 84)
    lines = wrap(name, f, 860, 3)
    text_block(d, lines, f, 500, 500 - 60 * len(lines), (255, 255, 255))
    return im


def load_spec(root: Path) -> dict:
    spec_path = root / "video.json"
    if not spec_path.is_file():
        die(f"Không thấy {spec_path}. Dán phần H (JSON) của gói CHỐT vào file này.")
    raw = spec_path.read_text(encoding="utf-8-sig")
    m = re.search(r"\{.*\}", raw, re.S)  # chấp nhận cả khi dán kèm ```json ... ```
    try:
        return json.loads(m.group(0) if m else raw)
    except json.JSONDecodeError as e:
        die(f"video.json sai định dạng JSON: {e}")
    return {}


def media_duration(path: Path) -> float:
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", p.stderr)
    if not m:
        die(f"Không đọc được thời lượng của {path.name}.")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def resolve_media(root: Path, images: list[Path], ref, fallback_idx: int) -> Path:
    if isinstance(ref, int) or str(ref).isdigit():
        return images[min(max(int(ref), 1), len(images)) - 1]
    p = root / "anh" / str(ref)
    return p if p.is_file() else images[min(fallback_idx, len(images) - 1)]


def background_cfg(spec: dict, root: Path, images: list[Path]):
    """Chế độ nền liên tục (clip Veo dài): "background": 5 | "veo.mp4" | {"video": ..., "fit": "speed"|"trim",
    "audio": "mix"|"off"|"main", "audio_volume": 0.25}."""
    bg = spec.get("background")
    if not bg:
        return None
    if not isinstance(bg, dict):
        bg = {"video": bg}
    ref = bg.get("video", "veo.mp4")
    clips = [p for p in images if p.suffix.lower() in VIDEO_EXT]
    if isinstance(ref, int) or str(ref).isdigit():
        path = resolve_media(root, images, ref, 0)
    elif (root / "anh" / str(ref)).is_file():
        path = root / "anh" / str(ref)
    elif clips:  # tải từ Flow về chưa đổi tên: lấy clip mới nhất trong anh/
        path = max(clips, key=lambda p: p.stat().st_mtime)
        print(f"  Không thấy anh/{ref} -> dùng clip mới nhất: {path.name}")
    else:
        print(f"  Chưa có clip Flow (anh/{ref}) -> dựng từ ảnh (bản nháp an toàn). Có clip thì chạy lại.")
        return None
    if path.suffix.lower() not in VIDEO_EXT:
        die(f"'background' phải là clip video, đang trỏ tới {path.name}.")
    return {"path": path, "fit": bg.get("fit", "speed"), "audio": bg.get("audio", "mix"),
            "audio_volume": float(bg.get("audio_volume", 0.25))}


def render(root: Path, ignore_background: bool = False) -> None:
    global FFMPEG
    spec = load_spec(root)
    flow_mode = bool(spec.get("background"))
    if ignore_background and spec.pop("background", None):
        print("  --anh: bỏ qua clip Flow, dựng từ ảnh (bản nháp an toàn).")
    check_spec(spec)
    set_layout(spec.get("ratio", "9:16"))
    FFMPEG = ffmpeg_bin()
    outputs = {o.lower() for o in spec.get("outputs", ["video", "poster"])}
    scenes = spec.get("scenes") or die("video.json thiếu 'scenes'")
    images = list_files(root / "anh", IMG_EXT | VIDEO_EXT)
    brand = hex_rgb(spec.get("brand_color", ""), (15, 118, 110))
    accent = hex_rgb(spec.get("accent_color", ""), (250, 204, 21))
    max_sec = float(spec.get("max_seconds", 20))
    if not images:
        print("  [CẢNH BÁO] anh/ chưa có ảnh -> dùng thẻ chữ tên sản phẩm. Nên có ảnh thật!")
    bg = background_cfg(spec, root, images)
    if flow_mode and not bg:   # dựng từ ảnh: số "image" chỉ đếm ảnh tĩnh, bỏ qua clip Flow nằm chung anh/
        images = [p for p in images if p.suffix.lower() not in VIDEO_EXT] or images

    out_dir = root / "out"
    out_dir.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="ptityes_"))
    print(f"Khung {W}x{H} | Ảnh: {len(images)} | Cảnh: {len(scenes)} | Xuất: {', '.join(sorted(outputs))}")
    voice = None
    if "video" in outputs:
        voice, durs, mode = prepare_audio(root, scenes, spec, tmp, max_sec, allow_silent_bg=bool(bg))
        print(f"  Giọng: {mode}")
    else:
        durs = [3.0] * len(scenes)

    if bg:   # nền là 1 clip Veo dài: tính tốc độ phát để clip vừa với giọng đọc
        clip_len = media_duration(bg["path"])
        if voice is None and "video" in outputs:   # không giọng: độ dài theo clip, chia cảnh theo số tiếng
            total = min(clip_len, max_sec - 0.1)
            w_ = [syllables(s.get("say") or s.get("caption", "")) for s in scenes]
            durs = [total * x / sum(w_) for x in w_]
        total = sum(durs)
        speed = 1.0
        if bg["fit"] == "speed" and clip_len > total:
            speed = min(clip_len / total, 1.3)
        bg["speed"] = speed
        bg["starts"] = [sum(durs[:i]) for i in range(len(durs))]
        used = total * speed
        print(f"  Nền clip Flow: {bg['path'].name} {clip_len:.1f}s, phát x{speed:.2f}, dùng {min(used, clip_len):.1f}s"
              + ("" if used <= clip_len + 0.05 else " (giữ khung cuối phần thiếu)"))

    prepared = []
    for i, sc in enumerate(scenes):
        is_cta = sc.get("type") == "cta" or i == len(scenes) - 1
        if bg:
            blur = sc.get("fit") == "blur" and not is_cta     # cảnh nỗi đau: làm mờ chính clip Veo
            ov = build_overlay(sc, spec, brand, accent, is_cta, "blur" if blur else "cover")
            prepared.append(("BGBLUR" if blur else "BG", ov))
            print(f"  Cảnh {i + 1}: {durs[i]:.2f}s  nền Flow {'[CTA]' if is_cta else ''}")
            continue
        if not images:
            img, name = placeholder_image(spec, brand), "(thẻ chữ)"
        else:
            img_path = resolve_media(root, images, sc.get("image", i + 1), i)
            name = img_path.name
            if img_path.suffix.lower() in VIDEO_EXT:      # clip: chạy tràn khung, chữ đè lên
                ov = build_overlay(sc, spec, brand, accent, is_cta, "cover")
                prepared.append((img_path, ov))
                print(f"  Cảnh {i + 1}: {durs[i]:.2f}s  clip={name}")
                continue
            img = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
        base = build_base(img, sc.get("fit", "card"), brand, is_cta)
        ov = build_overlay(sc, spec, brand, accent, is_cta, sc.get("fit", "card"))
        prepared.append((base, ov))
        print(f"  Cảnh {i + 1}: {durs[i]:.2f}s  ảnh={name}  {'[CTA]' if is_cta else ''}")

    thumbs = []
    for i, (b, ov) in enumerate(prepared):
        if b in ("BG", "BGBLUR"):
            thumbs.append(clip_thumb(bg["path"], ov, tmp, (bg["starts"][i] + 0.3) * bg["speed"], f"bg{i}",
                                     blur=b == "BGBLUR"))
        elif isinstance(b, Path):
            thumbs.append(clip_thumb(b, ov, tmp, 0.3, f"c{i}"))
        else:
            thumbs.append(frame_at(b, ov, 0.0))
    if "video" in outputs:
        write_video(prepared, durs, voice, root, out_dir, bg)
    if "poster" in outputs:
        thumbs[-1].save(out_dir / "poster.png")
    if "carousel" in outputs:
        cdir = out_dir / "carousel"
        cdir.mkdir(exist_ok=True)
        for i, t in enumerate(thumbs, 1):
            t.save(cdir / f"{i:02d}.png")
    tw = 270
    th = int(tw * H / W)
    sheet = Image.new("RGB", (tw * len(thumbs) + 20 * (len(thumbs) + 1), th + 40), (240, 240, 240))
    for i, t in enumerate(thumbs):
        sheet.paste(t.resize((tw, th)), (20 + i * (tw + 20), 20))
    sheet.save(out_dir / "storyboard.png")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nXONG. Kết quả trong {out_dir}:")
    for f in sorted(out_dir.rglob("*")):
        if f.is_file():
            print(f"  - {f.relative_to(out_dir)}")


def clip_filter(speed: float = 1.0) -> str:
    pre = f"setpts=PTS/{speed:.4f}," if abs(speed - 1.0) > 1e-3 else ""
    return f"{pre}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"


def clip_frames(path: Path, n: int, loop: bool = True, speed: float = 1.0):
    """Đọc n khung hình từ clip đã cắt vừa khung. loop=True: lặp clip; False: hết clip thì giữ khung cuối."""
    cmd = [FFMPEG, "-v", "error", *(["-stream_loop", "-1"] if loop else []), "-i", str(path),
           "-vf", clip_filter(speed), "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size, last = W * H * 3, None
    for _ in range(n):
        buf = p.stdout.read(size)
        if len(buf) == size:
            last = Image.frombytes("RGB", (W, H), buf)
        if last is None:
            die(f"Không đọc được clip {path.name}.")
        yield last.copy()
    p.stdout.close()
    p.wait()


def blur_frame(fr: Image.Image) -> Image.Image:
    small = fr.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    out = small.resize((W, H), Image.BILINEAR)
    return Image.blend(out, Image.new("RGB", (W, H), (0, 0, 0)), 0.45)


def clip_thumb(path: Path, ov: Image.Image, tmp: Path, at: float = 0.3, tag: str = "t",
               blur: bool = False) -> Image.Image:
    png = tmp / f"thumb_{tag}.png"
    dur = media_duration(path)
    run_ff(["-ss", f"{max(0.0, min(at, dur - 0.1)):.2f}", "-i", str(path), "-vf", clip_filter(),
            "-frames:v", "1", str(png)])
    fr = Image.open(png).convert("RGB")
    if blur:
        fr = blur_frame(fr)
    fr.paste(ov, (0, 0), ov)
    return fr


def write_video(prepared, durs, voice, root: Path, out_dir: Path, bg=None) -> None:
    total = sum(durs)
    frames_per = [round(d_ * FPS) for d_ in durs]
    music = list_files(root / "nhac", AUDIO_EXT)
    cmd = [FFMPEG, "-hide_banner", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    fc, amap = [], []
    idx = 1
    if voice:
        cmd += ["-i", str(voice)]
        fc.append(f"[{idx}:a]apad[va]")
        amap.append("[va]")
        idx += 1
    if music and not (bg and bg["audio"] == "main"):
        cmd += ["-stream_loop", "-1", "-i", str(music[0])]
        vol = 0.13 if voice else 0.6
        fc.append(f"[{idx}:a]volume={vol},afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[ma]")
        amap.append("[ma]")
        idx += 1
    if bg and bg["audio"] != "off" and has_audio(bg["path"]):
        vol = 1.0 if bg["audio"] == "main" or not voice else bg["audio_volume"]
        cmd += ["-i", str(bg["path"])]
        fc.append(f"[{idx}:a]atempo={bg['speed']:.4f},volume={vol},apad[ba]")
        amap.append("[ba]")
        idx += 1
    if not amap:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
        fc.append(f"[{idx}:a]anull[sa]")
        amap.append("[sa]")
    if len(amap) >= 2:
        fc.append(f"{''.join(amap)}amix=inputs={len(amap)}:duration=longest:normalize=0[a]")
    else:
        fc[-1] = fc[-1].rsplit("[", 1)[0] + "[a]"
    out_mp4 = out_dir / "quang-cao.mp4"
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-t", f"{sum(frames_per) / FPS:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", str(out_mp4)]
    print(f"Đang dựng {total:.1f}s video...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        if bg:   # 1 luồng khung hình liên tục cho cả video, đổi lớp chữ theo cảnh
            frames = clip_frames(bg["path"], sum(frames_per), loop=False, speed=bg["speed"])
            for (kind, ov), nf in zip(prepared, frames_per):
                for _ in range(nf):
                    fr = next(frames)
                    if kind == "BGBLUR":
                        fr = blur_frame(fr)
                    fr.paste(ov, (0, 0), ov)
                    proc.stdin.write(fr.tobytes())
        else:
            for (base, ov), nf in zip(prepared, frames_per):
                if isinstance(base, Path):
                    for fr in clip_frames(base, nf):
                        fr.paste(ov, (0, 0), ov)
                        proc.stdin.write(fr.tobytes())
                    continue
                for k in range(nf):
                    proc.stdin.write(frame_at(base, ov, k / max(1, nf - 1)).tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode("utf-8", "replace")
    if proc.wait() != 0:
        die("ffmpeg lỗi khi ghi video:\n" + err[-1500:])
    print(f"  Video: {sum(frames_per) / FPS:.1f}s, {W}x{H}")


def has_audio(path: Path) -> bool:
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return "Audio:" in p.stderr


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", default=".", help="thư mục thi (chứa video.json, anh/, giong/)")
    ap.add_argument("--anh", action="store_true", help="bỏ qua 'background' (clip Flow), dựng từ ảnh")
    args = ap.parse_args()
    render(Path(args.folder).expanduser().resolve(), ignore_background=args.anh)


if __name__ == "__main__":
    main()
