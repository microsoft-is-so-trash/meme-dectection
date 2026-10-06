#!/usr/bin/env python3
"""Dựng tự động video quảng cáo 9:16 (<=20 giây) cho PTIT YES Vòng 2.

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

W, H, FPS = 1080, 1920, 30
ZOOM = 0.08                 # phóng to chậm 8% mỗi cảnh
SAFE_TOP, SAFE_BOTTOM = 120, 380
SAFE_RIGHT = int(W * 0.10)
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
AUDIO_EXT = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".flac", ".webm", ".mp4", ".3gp", ".amr"}


# ---------------------------------------------------------------- tiện ích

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
        paste_card(base, img, 700, 560, int(650 * s), s)
    elif mode == "cover":
        base = cover(img, bw, bh).convert("RGBA")
    else:
        base.alpha_composite(Image.new("RGBA", base.size, (0, 0, 0, 95)))
        paste_card(base, img, 880, 860, int(900 * s), s)   # vùng giữa tiêu đề và phụ đề
    if mode == "cover" and not is_cta:
        grad = Image.new("L", (1, bh))
        for yy in range(bh):
            t = yy / bh
            grad.putpixel((0, yy), int(170 * max(0, 0.25 - t) / 0.25 + 190 * max(0, t - 0.6) / 0.4))
        dark = Image.new("RGBA", base.size, (0, 0, 0, 255))
        dark.putalpha(grad.resize(base.size))
        base.alpha_composite(dark)
    return base.convert("RGB")


def build_overlay(scene: dict, spec: dict, brand, accent, is_cta: bool) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx = (W - SAFE_RIGHT) // 2 + 24
    label = nfc(spec.get("label") or "#QuảngCáo · Có sử dụng AI")
    lf = font("semi", 30)
    text_block(d, [label], lf, 48 + int(lf.getlength(label) / 2) + 20, SAFE_TOP + 10, (255, 255, 255),
               box=(0, 0, 0, 120), pad=(20, 10), radius=18)

    title = nfc(scene.get("title", ""))
    if title:
        tf = font("bold", 76)
        lines = wrap(title, tf, W - SAFE_RIGHT - 160, 2)
        tcol = (20, 20, 20) if luminance(accent) > 140 else (255, 255, 255)
        text_block(d, lines, tf, cx, SAFE_TOP + 90, tcol, box=(*accent, 245), pad=(34, 18), radius=28)

    if is_cta:
        cta = nfc(scene.get("cta") or scene.get("title") or "")
        cf = font("bold", 66)
        lines = wrap(cta, cf, W - SAFE_RIGHT - 170, 2)
        ccol = (20, 20, 20) if luminance(accent) > 140 else (255, 255, 255)
        text_block(d, lines, cf, cx, 990, ccol, box=(*accent, 255), pad=(44, 30), radius=60)

    cap = nfc(scene.get("caption", ""))
    if cap:
        capf = font("semi", 50)
        lines = wrap(cap, capf, W - SAFE_RIGHT - 140, 3)
        asc, desc = capf.getmetrics()
        bh = (asc + desc) * len(lines) + 10 * (len(lines) - 1) + 36
        top = H - SAFE_BOTTOM - 20 - bh
        text_block(d, lines, capf, cx, top, (255, 255, 255), box=(0, 0, 0, 165), pad=(30, 18), radius=22)
    return ov


def frame_at(base: Image.Image, overlay: Image.Image, p: float) -> Image.Image:
    bw, bh = base.size
    # cửa sổ cắt thu nhỏ dần theo p (0 -> 1) => hiệu ứng phóng to chậm ZOOM%
    scale_now = (1.0 + ZOOM + 0.02) / (1.0 + ZOOM * p)
    cw, ch = W * scale_now, H * scale_now
    x0, y0 = (bw - cw) / 2, (bh - ch) / 2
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


def prepare_audio(root: Path, scenes: list[dict], spec: dict, tmp: Path, max_sec: float):
    files = list_files(root / "giong", AUDIO_EXT)
    texts = [nfc(s.get("caption", "")) for s in scenes]
    n = len(scenes)
    if not files and spec.get("tts", True):
        print("  Chưa có file giọng -> thử đọc tự động bằng edge-tts (cần mạng)...")
        files = tts_scenes(texts, tmp, spec.get("tts_voice", "vi-VN-HoaiMyNeural"))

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
        mode = "KHÔNG có giọng đọc (chỉ nhạc) - TikTok yêu cầu có âm thanh, nên thu giọng!"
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

def render(root: Path) -> None:
    global FFMPEG
    FFMPEG = ffmpeg_bin()
    spec_path = root / "video.json"
    if not spec_path.is_file():
        die(f"Không thấy {spec_path}. Dán phần H (JSON) của gói CHỐT vào file này.")
    raw = spec_path.read_text(encoding="utf-8-sig")
    m = re.search(r"\{.*\}", raw, re.S)  # chấp nhận cả khi dán kèm ```json ... ```
    try:
        spec = json.loads(m.group(0) if m else raw)
    except json.JSONDecodeError as e:
        die(f"video.json sai định dạng JSON: {e}")
    scenes = spec.get("scenes") or die("video.json thiếu 'scenes'")
    images = list_files(root / "anh", IMG_EXT)
    if not images:
        die("Thư mục anh/ chưa có ảnh sản phẩm.")
    brand = hex_rgb(spec.get("brand_color", ""), (15, 118, 110))
    accent = hex_rgb(spec.get("accent_color", ""), (250, 204, 21))
    max_sec = float(spec.get("max_seconds", 20))

    out_dir = root / "out"
    out_dir.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="ptityes_"))
    print(f"Ảnh: {len(images)} | Cảnh: {len(scenes)}")
    voice, durs, mode = prepare_audio(root, scenes, spec, tmp, max_sec)
    print(f"  Giọng: {mode}")

    prepared = []
    for i, sc in enumerate(scenes):
        ref = sc.get("image", i + 1)
        if isinstance(ref, int) or str(ref).isdigit():
            idx = min(max(int(ref), 1), len(images)) - 1
            img_path = images[idx]
        else:
            img_path = root / "anh" / str(ref)
            if not img_path.is_file():
                img_path = images[min(i, len(images) - 1)]
        img = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
        is_cta = sc.get("type") == "cta" or i == len(scenes) - 1
        base = build_base(img, sc.get("fit", "card"), brand, is_cta)
        ov = build_overlay(sc, spec, brand, accent, is_cta)
        prepared.append((base, ov))
        print(f"  Cảnh {i + 1}: {durs[i]:.2f}s  ảnh={img_path.name}  {'[CTA]' if is_cta else ''}")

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
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music[0])]
        vol = 0.13 if voice else 0.6
        fc.append(f"[{idx}:a]volume={vol},afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[ma]")
        amap.append("[ma]")
        idx += 1
    if not amap:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
        fc.append(f"[{idx}:a]anull[sa]")
        amap.append("[sa]")
    if len(amap) == 2:
        fc.append(f"{amap[0]}{amap[1]}amix=inputs=2:duration=longest:normalize=0[a]")
    else:
        fc[-1] = fc[-1].rsplit("[", 1)[0] + "[a]"
    out_mp4 = out_dir / "quang-cao.mp4"
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-t", f"{sum(frames_per) / FPS:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", str(out_mp4)]

    print(f"Đang dựng {total:.1f}s video...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    thumbs = []
    try:
        for (base, ov), nf in zip(prepared, frames_per):
            for k in range(nf):
                fr = frame_at(base, ov, k / max(1, nf - 1))
                proc.stdin.write(fr.tobytes())
            thumbs.append(fr)
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode("utf-8", "replace")
    if proc.wait() != 0:
        die("ffmpeg lỗi khi ghi video:\n" + err[-1500:])

    thumbs[-1].save(out_dir / "poster.png")
    tw, th = 270, 480
    sheet = Image.new("RGB", (tw * len(thumbs) + 20 * (len(thumbs) + 1), th + 40), (240, 240, 240))
    for i, t in enumerate(thumbs):
        sheet.paste(t.resize((tw, th)), (20 + i * (tw + 20), 20))
    sheet.save(out_dir / "storyboard.png")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nXONG: {out_mp4}  ({sum(frames_per) / FPS:.1f}s, 1080x1920)")
    print(f"      {out_dir / 'poster.png'} (dự phòng poster)\n      {out_dir / 'storyboard.png'} (in ra làm phao)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", default=".", help="thư mục thi (chứa video.json, anh/, giong/)")
    root = Path(ap.parse_args().folder).expanduser().resolve()
    render(root)


if __name__ == "__main__":
    main()
