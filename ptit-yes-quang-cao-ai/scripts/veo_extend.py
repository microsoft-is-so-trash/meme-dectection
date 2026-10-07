#!/usr/bin/env python3
"""Tự động tạo clip Veo 3.1 từ ảnh sản phẩm rồi tự EXTEND nhiều lần (mặc định 2 lần ~ 8 + 7 + 7 = 22 giây).

Đầu vào: <thư mục thi>/veo.json (phần "VEO.JSON" của gói CHỐT VEO) + ảnh trong <thư mục thi>/anh/
Kết quả: <thư mục thi>/anh/veo.mp4 (clip hoàn chỉnh) và <thư mục thi>/out/veo_buoc_*.mp4 (từng bước)

Chạy:   python veo_extend.py <thư mục thi>                 tạo clip
        python veo_extend.py <thư mục thi> --dung-video    tạo clip rồi tự chạy make_video.py
        python veo_extend.py <thư mục thi> --dry-run       chỉ in kế hoạch và chi phí ước tính

CHÚ Ý CHI PHÍ: Veo qua Gemini API KHÔNG có bản miễn phí và KHÔNG nằm trong gói Google AI Pro.
Cần GEMINI_API_KEY của một project đã bật thanh toán (billing). Script in chi phí ước tính và
dừng nếu vượt "max_cost_usd" trong veo.json (thêm --yes để vẫn chạy).
Cài: pip install google-genai
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_video as mv  # noqa: E402  (dùng chung hàm tìm ffmpeg, đọc ảnh, đo thời lượng)

BASE_SEC, EXT_SEC = 8, 7
# Giá tham khảo Gemini API 2026 (USD/giây), theo benchlm.ai/media-pricing/veo. Kiểm tra lại trước khi thi.
PRICE = {("lite", "720p"): 0.05, ("lite", "1080p"): 0.08, ("fast", "720p"): 0.10, ("fast", "1080p"): 0.12,
         ("std", "720p"): 0.40, ("std", "1080p"): 0.40}


def price_per_sec(model: str, res: str) -> float:
    tier = "lite" if "lite" in model else "fast" if "fast" in model else "std"
    return PRICE.get((tier, res), 0.40)


def load_cfg(root: Path) -> dict:
    p = root / "veo.json"
    if not p.is_file():
        mv.die(f"Không thấy {p}. Dán phần VEO.JSON của gói CHỐT VEO vào file này.")
    raw = p.read_text(encoding="utf-8-sig")
    m = re.search(r"\{.*\}", raw, re.S)
    try:
        cfg = json.loads(m.group(0) if m else raw)
    except json.JSONDecodeError as e:
        mv.die(f"veo.json sai định dạng JSON: {e}")
    if not cfg.get("segments"):
        mv.die("veo.json thiếu 'segments' (prompt đoạn gốc + các đoạn extend).")
    cfg.setdefault("model", "veo-3.1-fast-generate-preview")
    cfg.setdefault("extend_model", cfg["model"])
    cfg.setdefault("aspect_ratio", "9:16")
    cfg.setdefault("resolution", "720p")       # extend ổn định nhất ở 720p
    cfg.setdefault("image", 1)
    cfg.setdefault("output", "veo.mp4")
    cfg.setdefault("max_cost_usd", 3.0)
    cfg.setdefault("timeout_sec", 480)
    return cfg


def estimate(cfg: dict) -> float:
    n_ext = len(cfg["segments"]) - 1
    return (BASE_SEC * price_per_sec(cfg["model"], cfg["resolution"])
            + n_ext * EXT_SEC * price_per_sec(cfg["extend_model"], cfg["resolution"]))


def call_generate(client, types, model: str, prompt: str, image=None, video=None, config=None):
    """Gọi generate_videos theo kiểu mới (source=...) và lùi về kiểu cũ nếu SDK cũ."""
    try:
        src = types.GenerateVideosSource(prompt=prompt, image=image, video=video)
        return client.models.generate_videos(model=model, source=src, config=config)
    except (AttributeError, TypeError):
        kw = {k: v for k, v in (("image", image), ("video", video)) if v is not None}
        return client.models.generate_videos(model=model, prompt=prompt, config=config, **kw)


def wait(client, op, label: str, timeout: int):
    t0 = time.time()
    while not op.done:
        if time.time() - t0 > timeout:
            raise TimeoutError(f"{label}: quá {timeout}s chưa xong")
        print(f"  ... {label}: đang tạo ({int(time.time() - t0)}s)", flush=True)
        time.sleep(10)
        op = client.operations.get(op)
    if getattr(op, "error", None):
        raise RuntimeError(f"{label}: {op.error}")
    vids = getattr(getattr(op, "response", None), "generated_videos", None)
    if not vids:
        raise RuntimeError(f"{label}: không có video trả về (có thể bị bộ lọc an toàn chặn, sửa prompt)")
    return vids[0]


def concat(files: list[Path], dst: Path, tmp: Path) -> None:
    lst = tmp / "veo_concat.txt"
    lst.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
    mv.run_ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-c:a", "aac", str(dst)])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", default=".")
    ap.add_argument("--yes", action="store_true", help="chạy dù chi phí ước tính vượt max_cost_usd")
    ap.add_argument("--dry-run", action="store_true", help="chỉ in kế hoạch, không gọi API")
    ap.add_argument("--dung-video", action="store_true", help="xong thì tự chạy make_video.py")
    a = ap.parse_args()
    root = Path(a.folder).expanduser().resolve()
    mv.FFMPEG = mv.ffmpeg_bin()
    cfg = load_cfg(root)
    images = mv.list_files(root / "anh", mv.IMG_EXT)
    if not images:
        mv.die("anh/ chưa có ảnh sản phẩm để làm khung hình đầu.")
    img_path = mv.resolve_media(root, images, cfg["image"], 0)
    n_ext = len(cfg["segments"]) - 1
    cost = estimate(cfg)
    print(f"VEO: ảnh đầu = {img_path.name} | {cfg['model']} {cfg['resolution']} {cfg['aspect_ratio']}"
          f" | 1 đoạn gốc + {n_ext} lần extend ≈ {BASE_SEC + EXT_SEC * n_ext}s | chi phí ước tính ≈ ${cost:.2f}")
    for i, p in enumerate(cfg["segments"]):
        print(f"  [{'gốc' if i == 0 else f'extend {i}'}] {p[:110]}{'…' if len(p) > 110 else ''}")
    if a.dry_run:
        return
    if cost > float(cfg["max_cost_usd"]) and not a.yes:
        mv.die(f"Chi phí ước tính ${cost:.2f} > max_cost_usd ${cfg['max_cost_usd']}. Thêm --yes nếu vẫn muốn chạy.")
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        mv.die("Chưa đặt GEMINI_API_KEY (key của project ĐÃ BẬT THANH TOÁN; Veo không có bản miễn phí).")
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        mv.die("Chưa cài thư viện: pip install google-genai")

    client = genai.Client(api_key=key)
    out_dir = root / "out"
    out_dir.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="veo_"))
    steps: list[Path] = []
    t_all = time.time()
    try:
        cfg_base = types.GenerateVideosConfig(aspect_ratio=cfg["aspect_ratio"], resolution=cfg["resolution"],
                                              number_of_videos=1, duration_seconds=BASE_SEC,
                                              negative_prompt=cfg.get("negative_prompt") or None)
        image = types.Image.from_file(location=str(img_path))
        print("Bước 1: tạo đoạn gốc 8s từ ảnh...")
        op = call_generate(client, types, cfg["model"], cfg["segments"][0], image=image, config=cfg_base)
        vid = wait(client, op, "đoạn gốc", cfg["timeout_sec"])
        for i, prompt in enumerate([None, *cfg["segments"][1:]]):
            if i > 0:
                print(f"Bước {i + 1}: extend lần {i} (+{EXT_SEC}s)...")
                cfg_ext = types.GenerateVideosConfig(number_of_videos=1, resolution=cfg["resolution"])
                op = call_generate(client, types, cfg["extend_model"], prompt, video=vid.video, config=cfg_ext)
                vid = wait(client, op, f"extend {i}", cfg["timeout_sec"])
            client.files.download(file=vid.video)
            p = out_dir / f"veo_buoc_{i + 1}.mp4"
            vid.video.save(str(p))
            steps.append(p)
            print(f"  -> {p.name}: {mv.media_duration(p):.1f}s")
    except Exception as e:  # lỗi giữa chừng: giữ phần đã có
        print(f"\n[CẢNH BÁO] Veo dừng giữa chừng: {e.__class__.__name__}: {e}")
        if "extend" in str(e) or steps:
            print("  Gợi ý: nếu model không hỗ trợ extend, đặt \"extend_model\": \"veo-3.1-generate-preview\" (đắt hơn).")
    if not steps:
        mv.die("Không tạo được đoạn nào. Dùng đường dự phòng: video từ ảnh (make_video.py không có 'background').")

    # API trả về video ĐÃ GỘP (gốc + extend). Nếu bản này chỉ trả phần mới, tự nối các bước lại.
    final = root / "anh" / cfg["output"]
    last = steps[-1]
    expected = BASE_SEC + EXT_SEC * (len(steps) - 1)
    if len(steps) > 1 and mv.media_duration(last) < expected - 3:
        print("  API trả từng đoạn riêng -> tự nối các bước.")
        concat(steps, final, tmp)
    else:
        shutil.copyfile(last, final)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nXONG VEO: {final} ({mv.media_duration(final):.1f}s) sau {int(time.time() - t_all)}s."
          f" {'Thiếu đoạn, đã giữ phần tạo được.' if len(steps) < len(cfg['segments']) else ''}")
    print("Nhớ dừng hình soát logo/nhãn trong clip: méo thì bỏ 'background' khỏi video.json.")
    if a.dung_video:
        print("\n=== Dựng video quảng cáo ===")
        mv.render(root)


if __name__ == "__main__":
    main()
