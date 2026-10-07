# CHẾ ĐỘ VEO 3.1: tự tạo clip gốc 8 giây rồi tự extend để có video hoàn chỉnh

> File đi kèm `SKILL.md`. Chatbot (Claude hoặc Gemini) **đọc và làm theo file này khi người dùng gõ `CHỐT VEO: ...` hoặc `VEO`**. Mọi luật của `SKILL.md` vẫn giữ nguyên: nhãn là chân lý, từ cấm, nhãn #QuảngCáo, BRIEF, tiểu phẩm Mini School.
>
> Nạp file: Claude Skill → nằm sẵn trong thư mục skill. Claude Project / Gemini Gem → tải file này lên phần Kiến thức cùng với `SKILL.md`.

---

## 1. Lệnh và hành vi của chatbot

| Người dùng gõ | Chatbot làm |
|---|---|
| `CHỐT VEO: khách hàng = …; lợi ích chính = …; CTA = …; khung = …` | Trả **gói CHỐT đầy đủ** (A, B, D, E, F, G như `SKILL.md` mục 6.3) **cộng GÓI VEO** (V0–V5 bên dưới). **Bỏ phần H thường**, thay bằng V4 |
| `VEO` (sau khi đã CHỐT thường) | Chỉ trả **GÓI VEO** (V0–V5), dùng lại khách hàng, lợi ích, CTA, lời đọc đã chốt |
| `VEO SỬA: <vấn đề>` | Sửa đúng prompt/đoạn bị lỗi (ví dụ "đoạn 2 làm méo nhãn"), trả lại prompt mới + VEO.JSON mới |
| `VEO BỎ` | Trả lại phần H thường (không có `background`) để dựng từ ảnh |

**Quy tắc trả lời:** đang thi thì ngắn, đúng thứ tự V0–V5, không giải thích, không hỏi lại. Prompt cho Veo viết **tiếng Anh**; mọi chữ cho người xem viết tiếng Việt và chỉ nằm trong VIDEO.JSON (script vẽ chữ, Veo không vẽ chữ).

**Số lần extend** (mặc định **2 lần**):

| `max_seconds` trong BRIEF | Số đoạn Veo | Độ dài clip thô | Script làm gì |
|---|---|---|---|
| ≤15 | gốc + 1 extend | ~15s | Giữ nguyên hoặc cắt |
| 16–24 (**mặc định 20**) | **gốc + 2 extend** | **~22s** | Tự tăng tốc ~1,1 lần để ≤20s |
| ≥25 | gốc + n extend, n = làm tròn lên (max_seconds − 8) / 7 | 8 + 7n | Giữ nguyên |

---

## 2. GÓI VEO: định dạng đầu ra bắt buộc

### V0. BRIEF VEO (1 dòng)
`Đoạn: 1 gốc + 2 extend | Clip thô ~22s → video ≤20s | Ảnh khung đầu: Ảnh [số] | Đường chạy: Flow (gói AI Pro) hoặc API (tốn phí)`

### V1. KẾ HOẠCH 3 ĐOẠN
Bảng: Đoạn | Giây trong clip | Hành động duy nhất | Máy quay | Ghép với cảnh nào của video.json.
Phân vai mặc định (khung PAS):

| Đoạn | Giây | Nội dung | Ghép cảnh |
|---|---|---|---|
| Gốc (từ ảnh) | 0–8 | Sản phẩm thật trong bối cảnh khách hàng, máy quay đẩy chậm vào. Có thể gợi nỗi đau bằng **đồ vật của cách làm cũ** đặt cạnh (chậu hở, chai cũ…) | Cảnh 1 Hook + Cảnh 2 Vấn đề (`fit: blur` để làm mờ khi nói nỗi đau) |
| Extend 1 | 8–15 | **Một** thao tác chứng minh lợi ích chính: tay người dùng sản phẩm (rót, mở nắp, gấp…) | Cảnh 3 Giải pháp |
| Extend 2 | 15–22 | Máy quay dừng ở **cảnh sản phẩm chính diện**, nhãn quay về máy, chừa khoảng trống trên (tiêu đề) và dưới (nút CTA) | Cảnh 4 Bằng chứng + Cảnh 5 CTA |

### V2. PROMPT VEO (3 khối code tiếng Anh, mỗi khối ≤90 từ, theo đúng mẫu)

**Đoạn gốc (image-to-video, Ảnh khung đầu đính kèm):**
```
Use the attached product photo as the exact first frame. Photorealistic vertical 9:16 commercial, 8 seconds, soft natural daylight, [SET: e.g. small dorm kitchen counter].
The [PRODUCT] stays completely still and unchanged: same shape, colors, logo and label text, label facing the camera.
[ONE ACTION: e.g. an open bowl of used oil sits beside it]. Camera: slow push-in.
Audio: quiet ambient [room] sounds only, no music, no speech, no voiceover.
No on-screen text, no subtitles, no new logos, no human faces.
```

**Extend 1:**
```
Continue seamlessly from the last frame: same [SET], same soft natural daylight, same unchanged [PRODUCT] with its label facing the camera.
[ONE ACTION showing the main benefit, e.g. a pair of hands pours oil through the product's mesh filter; the product body does not move or change].
Camera: slow 15-degree orbit. Audio: ambient only, no speech. No text, no faces.
```

**Extend 2:**
```
Continue seamlessly: same [SET], same light. The hands leave the frame. The camera settles into a clean hero shot of the [PRODUCT], centered, completely still, label facing the camera, empty space above and below it.
Ambient sound fades softly. No speech, no text, no faces, no new objects.
```

**Luật viết prompt (chatbot phải tuân theo):**
- Lặp lại **cùng một câu mô tả bối cảnh và ánh sáng** ở cả 3 đoạn (neo liên tục giữa các lần extend).
- **Mỗi đoạn đúng 1 hành động.** Không đổi bối cảnh, không cắt cảnh, không thêm sản phẩm khác.
- Sản phẩm **luôn đứng yên, nhãn quay về máy**; chỉ tay, máy quay, đồ vật phụ chuyển động.
- **Không bao giờ** yêu cầu Veo viết chữ, con số, giá, logo. Chữ do script vẽ.
- **Không mặt người** (chỉ tay): tránh deepfake, tránh bị bộ lọc chặn, tránh lệch giới tính/tuổi so với persona.
- Âm thanh Veo = **tiếng môi trường**, không lời. Giọng đọc tiếng Việt do người thu (hoặc Gemini TTS) để đúng từng chữ.
- Không mô tả tuyên bố công dụng trong hình (ví dụ không "the oil becomes perfectly clean").

### V3. VEO.JSON (cho đường API tự động `tao-veo.bat`)
```json
{"model": "veo-3.1-fast-generate-preview", "extend_model": "veo-3.1-fast-generate-preview",
 "aspect_ratio": "9:16", "resolution": "720p", "image": 1, "output": "veo.mp4", "max_cost_usd": 3,
 "negative_prompt": "text, subtitles, captions, watermark, extra logos, distorted label, deformed hands, human faces",
 "segments": ["<prompt đoạn gốc>", "<prompt extend 1>", "<prompt extend 2>"]}
```

### V4. VIDEO.JSON (thay phần H; nền là clip Veo)
Giống phần H của `SKILL.md`, **thêm khóa `background`**, giữ nguyên `image` của từng cảnh để còn đường lùi về ảnh:
```json
{"brand_color": "#RRGGBB", "accent_color": "#RRGGBB", "label": "#QuảngCáo · Có sử dụng AI",
 "ratio": "9:16", "max_seconds": 20, "outputs": ["video", "poster"],
 "background": {"video": "veo.mp4", "fit": "speed", "audio": "mix", "audio_volume": 0.25},
 "scenes": [
  {"image": 1, "title": "≤7 từ", "caption": "lời đọc cảnh 1"},
  {"image": 1, "fit": "blur", "title": "nỗi đau ≤5 từ", "caption": "lời đọc cảnh 2"},
  {"image": 1, "title": "lợi ích ≤7 từ", "caption": "…", "say": "(nếu cách đọc khác chữ)"},
  {"image": 2, "title": "bằng chứng ≤7 từ", "caption": "…"},
  {"type": "cta", "image": 1, "title": "lợi ích ≤5 từ", "cta": "CTA ≤6 từ", "caption": "lời đọc CTA"}]}
```
`background.audio`: `mix` (tiếng Veo nhỏ dưới giọng đọc, mặc định) · `off` (tắt tiếng Veo) · `main` (chỉ dùng tiếng Veo, khi không có giọng đọc).

### V5. SOÁT CLIP (fact-checker làm, 30 giây)
Dừng hình ở giây **0, 7, 14, 21** của clip thô, so với sản phẩm thật: hình dáng, màu, logo, **chữ trên nhãn**. Sai ở đoạn nào thì:
- Sai đoạn gốc → `VEO BỎ`, dựng từ ảnh.
- Sai extend 2 → giữ clip 15 giây (script tự giữ khung cuối/cắt), hoặc `VEO SỬA: đoạn 3 …` nếu còn thời gian.
- Sai extend 1 → `VEO SỬA: đoạn 2 …` hoặc `VEO BỎ`.

---

## 3. Hai đường chạy

### Đường A: Flow (đã có trong Google AI Pro, KHÔNG tốn thêm tiền), bấm tay 3 lần

Chi phí theo các nguồn 2026: Veo 3.1 Fast 8 giây ≈ **20 credit**, mỗi lần Extend (+7 giây, tính theo giá Veo 3.1 Lite) ≈ **10 credit** → 1 video đầy đủ ≈ **40 credit** trên 1.000 credit/tháng của AI Pro (~25 video/tháng). Kiểm tra lại trong tuần thi.

1. Mở Flow (labs.google/flow), đăng nhập **đúng tài khoản AI Pro**, tạo project mới (làm sẵn trước giờ thi).
2. Chọn chế độ tạo video **từ ảnh khung đầu** (Frames to Video), tải **Ảnh khung đầu**, chọn **Veo 3.1 Fast**, khung **9:16**, dán **prompt đoạn gốc** → Tạo.
3. Có clip → thêm vào cảnh (Scenebuilder) → **Extend** → dán **prompt extend 1** → Tạo.
4. **Extend** lần nữa → dán **prompt extend 2** → Tạo.
5. **Tải cả cảnh** (bản đã nối) về, đổi tên `veo.mp4`, bỏ vào `thi/anh/`.
6. Dán V4 vào `thi/video.json` → kéo thả `thi` vào `tao-video.bat`.

Tên nút trong Flow có thể đổi theo phiên bản: **tập trên đúng tài khoản trước ngày thi**. App Gemini cũng tạo được clip Veo (3 clip/ngày) nhưng **không có nút Extend**, nên dùng Flow.

### Đường B: API, tự động hoàn toàn (TỐN PHÍ)

- Veo trên Gemini API **không có bản miễn phí và không nằm trong gói AI Pro**. Cần `GEMINI_API_KEY` của project **đã bật thanh toán**. Giá tham khảo 2026: Veo 3.1 Fast 720p ≈ **$0,10/giây** → gốc + 2 extend (~22 giây) ≈ **$2,20**/lần chạy.
- Cài 1 lần: `pip install google-genai`.
- Dán V3 vào `thi/veo.json`, V4 vào `thi/video.json`, kéo thả `thi` vào **`tao-veo.bat`** (macOS: `./tao-veo.sh`). Script tự: tạo đoạn gốc từ ảnh → extend 2 lần → lưu `anh/veo.mp4` → **tự chạy `make_video.py`** → mở video.
- Script in chi phí ước tính và **dừng nếu vượt `max_cost_usd`**. Extend lỗi giữa chừng thì giữ phần đã có. `--dry-run` để xem kế hoạch không tốn tiền.
- **Đã kiểm thử bằng API giả lập** (gộp clip, nối từng đoạn, lỗi giữa chừng, chặn chi phí). **Chưa chạy với API thật** vì môi trường thử chặn mạng: bắt buộc chạy thử 1 lần có tính phí trước ngày thi.

---

## 4. Lịch 10 phút khi dùng Veo

| Phút | Operator | Người khác |
|---|---|---|
| 0:00–2:15 | BẮT ĐẦU → `CHỐT VEO: …` (như `SKILL.md` mục 5) | Fact sheet, chọn persona |
| 2:15–2:30 | Đường A: tạo đoạn gốc trong Flow. Đường B: dán V3/V4, chạy `tao-veo.bat` | Nhận tiểu phẩm [S1]–[S8] |
| 2:30–3:00 | Chạy `tao-video.bat` **không có `background`** (đổi tạm tên `veo.json`/xóa khóa) để có **bản nháp an toàn từ ảnh** | |
| 3:00–4:15 | Đường A: Extend 1 rồi Extend 2 (mỗi lần chờ ~1–2 phút) | Thu giọng 5 câu vào `giong/` |
| **4:30** | **Mốc bỏ:** chưa có đoạn gốc → `VEO BỎ`, đi đường ảnh | Timekeeper hô |
| 4:30–5:30 | Tải `veo.mp4`, soát V5, chạy `tao-video.bat` | Tập tiểu phẩm |
| **6:30** | **Mốc chốt:** chưa đủ 2 extend → dùng phần đã có (script tự xử lý clip ngắn hơn) | |
| 6:30–10:00 | Lưu USB/Drive, cả đội tập trọn 2 phút | |

Thời gian tạo mỗi đoạn (1–3 phút) lấy từ các nguồn tham khảo, **chưa đo trên tài khoản của đội**: bấm giờ ở buổi tập 2.

---

## 5. Sự cố thường gặp

| Sự cố | Xử lý |
|---|---|
| Veo từ chối tạo (bộ lọc an toàn) | Bỏ người, bỏ từ nhạy cảm, giữ "hands only"; `VEO SỬA: bị chặn` |
| Nhãn/logo méo | Thêm "label facing camera, product completely still" vào đoạn lỗi; nếu vẫn méo → bỏ đoạn đó |
| Extend đổi bối cảnh, nhảy cảnh | Lặp lại nguyên văn câu bối cảnh + ánh sáng ở đầu prompt extend |
| Hết credit Flow / hết hạn mức | Đường API (nếu đã bật thanh toán) hoặc `VEO BỎ` |
| Clip ngắn hơn lời đọc | Script tự giữ khung cuối của clip cho phần còn lại |
| Clip dài hơn 20 giây | Script tự tăng tốc tối đa 1,3 lần, phần thừa bị cắt |
