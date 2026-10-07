# ĐƯỜNG CHÍNH: CLAUDE VIẾT, FLOW LÀM VIDEO (Veo 3.1, gốc 8 giây + 2 lần Extend)

> File đi kèm `SKILL.md`. **Claude đọc và làm theo file này mỗi khi trả GÓI THI** (sau 3 câu hỏi của `SKILL.md` mục 0.3) và với các lệnh `ĐỔI`, `CHỐT`, `FLOW`, `FLOW SỬA`, `FLOW BỎ`. Mọi luật của `SKILL.md` giữ nguyên: nhãn là chân lý, từ cấm, nhãn #QuảngCáo, BRIEF, tiểu phẩm Mini School.
>
> Nạp file: Claude Skill → nằm sẵn trong thư mục skill. Claude Project / ChatGPT Project → tải file này lên phần Kiến thức cùng với `SKILL.md`.
>
> **Không dùng app Gemini thông thường** (không Gem, không tạo ảnh hay clip trong app Gemini): app Gemini không có Extend và tách hạn mức riêng. Mọi việc tạo hình đều làm trong **Flow** (labs.google/flow) bằng tài khoản Google AI Pro.

---

## 1. Ai làm gì

| | Việc | Thời gian |
|---|---|---|
| **Claude** (Sonnet, effort thấp) | Ý tưởng, kịch bản, lời đọc, tiểu phẩm đã điền, lời Presenter **và HƯỚNG DẪN FLOW**: từng bước bấm, kèm 3 prompt dán sẵn (gốc + Extend 1 + Extend 2), cộng `video.json` | 1 lượt GÓI THI, ~60 giây |
| **Flow** (Veo 3.1 Fast) | (Chỉ khi ảnh BTC xấu) sửa nền bằng Nano Banana có sẵn trong Flow → tạo đoạn gốc 8 giây từ ảnh thật → Extend 2 lần (+7 giây/lần) → tải clip ~22 giây | ~4–6 phút, chủ yếu là chờ |
| **Script hoàn thiện** (`tao-video.bat`, tự động) | Ghép **giọng đội thu**, phụ đề, tiêu đề, nhãn "#QuảngCáo · Có sử dụng AI", nút CTA lên clip Flow; tự tăng tốc để ≤20 giây; xuất poster dự phòng | 30–60 giây |

**Vì sao vẫn cần bước hoàn thiện:** Veo không viết đúng chữ tiếng Việt (dấu, tên sản phẩm, con số), không nhận file giọng của đội, và không tự gắn nhãn quảng cáo. Bước này chạy tự động bằng 1 cú kéo thả, không phải dựng tay.

---

## 2. Lệnh và hành vi của Claude

| Người dùng gõ | Claude trả |
|---|---|
| Trả lời 3 câu hỏi (hoặc `ĐỔI`, `CHỐT: khách hàng = …; lợi ích chính = …; CTA = …; khung = …`) | GÓI THI đầy đủ của `SKILL.md` mục 6.3: 0, 1, 2, A, B, **C = GÓI FLOW (mục 3 dưới đây)**, D, E, F, G, H (`video.json` có khóa `background`) |
| `FLOW` | Chỉ GÓI FLOW, dùng lại khách hàng, lợi ích, lời đọc đã chốt |
| `FLOW SỬA: <vấn đề>` (vd "đoạn 2 làm méo nhãn", "bị chặn") | Chỉ prompt mới cho đúng đoạn lỗi + nói làm lại từ bước nào |
| `FLOW BỎ` | Không dùng Flow nữa: trả lại phần H **không có** `background` (dựng từ ảnh) |
| `CHỐT ẢNH` | GÓI THI không có Flow (phần C ghi "Không dùng Flow"), H không có `background` |

Lệnh cũ `CHỐT VEO`, `VEO`, `VEO SỬA`, `VEO BỎ` hiểu giống `CHỐT`, `FLOW`, `FLOW SỬA`, `FLOW BỎ`.

**Quy tắc trả lời:** đang thi thì ngắn, đúng thứ tự, không giải thích, không hỏi lại. Prompt cho Flow viết **tiếng Anh**. Mọi chữ cho người xem viết tiếng Việt và **chỉ nằm trong `video.json`** (script vẽ chữ, Veo không vẽ chữ).

**Số lần Extend** (mặc định **2 lần**), lấy theo `max_seconds` của BRIEF:

| `max_seconds` | Đoạn trong Flow | Clip thô | Script làm gì |
|---|---|---|---|
| ≤15 | gốc + 1 Extend | ~15s | Giữ nguyên hoặc cắt |
| 16–24 (**mặc định 20**) | **gốc + 2 Extend** | **~22s** | Tự tăng tốc ~1,1 lần để ≤20s |
| ≥25 | gốc + n Extend, n = làm tròn lên (max_seconds − 8) / 7 | 8 + 7n | Giữ nguyên |
| BRIEF không có `video` (chỉ poster/carousel) | Không dùng Flow | — | Phần C ghi "Không dùng Flow" |

---

## 3. GÓI FLOW (phần C của GÓI THI): định dạng bắt buộc

Claude trả đúng 3 mục C0, C1, C2 theo mẫu dưới. **C2 là kịch bản hướng dẫn bấm: Operator đọc từ trên xuống, gặp khối code nào thì dán khối đó vào Flow.** Chỉ thay chỗ `[...]`, giữ nguyên các dòng còn lại.

### C0. DÒNG TÓM TẮT
`FLOW: Frames to Video · Veo 3.1 Fast · 9:16 · gốc + Extend ×2 · ~60–80 credit · Ảnh khung đầu: Ảnh [số] · Clip thô ~22s → video ≤20s`

### C1. KẾ HOẠCH 3 ĐOẠN
Bảng: Đoạn | Giây | Hành động duy nhất | Máy quay | Ghép với cảnh nào trong `video.json`. Phân vai mặc định (khung PAS):

| Đoạn | Giây | Nội dung | Ghép cảnh |
|---|---|---|---|
| Gốc (từ ảnh thật) | 0–8 | Sản phẩm thật trong bối cảnh khách hàng, máy đẩy chậm vào. Gợi nỗi đau bằng **đồ vật của cách làm cũ** đặt cạnh (chậu hở, chai cũ…) | Cảnh 1 Hook + Cảnh 2 Vấn đề (`fit: blur` làm mờ khi nói nỗi đau) |
| Extend 1 | 8–15 | **Một** thao tác chứng minh lợi ích chính: tay người dùng sản phẩm (rót, mở nắp, gấp…) | Cảnh 3 Giải pháp |
| Extend 2 | 15–22 | Máy dừng ở **cảnh sản phẩm chính diện**, nhãn quay về máy, chừa trống phía trên (tiêu đề) và phía dưới (nút CTA) | Cảnh 4 Bằng chứng + Cảnh 5 CTA |

### C2. HƯỚNG DẪN BẤM FLOW (Claude in nguyên khung này, điền chỗ `[...]`)

**Bước 0 (đã làm sẵn trước giờ thi):** tab Flow đã mở project "PTIT YES – THI", đúng tài khoản AI Pro. Cài đặt: model **Veo 3.1 – Fast**, khung **9:16 (dọc)**, số bản mỗi lần tạo (outputs per prompt) = **2**.

**Bước 1 (chỉ khi ảnh BTC xấu, Claude ghi "BỎ QUA" nếu ảnh ổn):** trong Flow chọn tạo **ảnh** (Nano Banana), đính kèm Ảnh [số], dán prompt, chọn bản giữ đúng nhãn nhất, dùng bản đó làm ảnh khung đầu ở Bước 2. Tạo ảnh không tốn credit Veo.
```
Use the attached product photo. Keep the product, logo, colors, shape and label text exactly unchanged.
Only replace the background with: [bối cảnh khách hàng, vd a tidy student rental room desk beside a window, soft natural daylight].
Product in sharp focus, centered, empty space at the top and bottom. No text, no letters, no extra objects. Vertical 9:16.
```

**Bước 2 – đoạn gốc 8 giây:** chọn **Frames to Video** → tải **Ảnh [số]** làm khung đầu (first frame), để trống khung cuối → dán prompt → Tạo. Chờ ~1–2 phút.
```
Start exactly from the provided first frame. Photorealistic vertical 9:16 product commercial, 8 seconds, [SET: câu bối cảnh + ánh sáng, giữ nguyên văn ở cả 3 prompt].
The [PRODUCT] stays completely still and unchanged: same shape, colors, logo and label text, label facing the camera.
[ONE ACTION: vd an open bowl of used oil sits beside it]. Camera: slow push-in.
Audio: quiet ambient [room] sounds only, no music, no speech, no voiceover.
No on-screen text, no subtitles, no new logos, no human faces.
```

**Bước 3 – chọn bản:** xem 2 bản, dừng hình ở giây 0 và 7, chọn bản **nhãn đúng nhất** → thêm vào cảnh (**Add to scene** / Scenebuilder). Cả 2 bản méo nhãn → `FLOW BỎ`.

**Bước 4 – Extend 1 (+7 giây):** trong Scenebuilder bấm **+** sau clip → **Extend** → đặt số bản = **1** → dán prompt → Tạo.
```
Continue seamlessly from the last frame: [SET: đúng câu bối cảnh ở Bước 2], same unchanged [PRODUCT] with its label facing the camera.
[ONE ACTION chứng minh lợi ích chính, vd a pair of hands pours oil through the product's mesh filter; the product body does not move or change].
Camera: slow 15-degree orbit. Audio: ambient only, no speech. No text, no faces.
```

**Bước 5 – Extend 2 (+7 giây):** **+** → **Extend** → dán prompt → Tạo.
```
Continue seamlessly: [SET: đúng câu bối cảnh ở Bước 2]. The hands leave the frame. The camera settles into a clean hero shot of the [PRODUCT], centered, completely still, label facing the camera, empty space above and below it.
Ambient sound fades softly. No speech, no text, no faces, no new objects.
```

**Bước 6 – tải và hoàn thiện:** tải **cả cảnh** (bản đã nối, 720p là đủ) → lưu vào `thi/anh/` (không cần đổi tên, script tự lấy clip mới nhất; hoặc đặt tên `veo.mp4`) → dán phần H vào `thi/video.json` → kéo thả `thi` vào `tao-video.bat`.

**Bước 7 – soát clip (Fact-checker, 30 giây):** dừng hình ở giây **0, 7, 14, 21**, so hình dáng, màu, logo, **chữ trên nhãn** với sản phẩm thật. Sai ở đâu:
- Đoạn gốc sai → `FLOW BỎ`, dùng video từ ảnh.
- Extend 2 sai → tải cảnh chỉ gồm gốc + Extend 1 (~15 giây) hoặc xóa clip cuối trong Scenebuilder rồi tải lại; script tự giữ khung cuối cho đủ lời đọc.
- Extend 1 sai → xóa clip đó, `FLOW SỬA: đoạn 2 …` nếu còn trước 5:00, không thì chỉ dùng đoạn gốc 8 giây.

**Luật viết prompt (Claude phải tuân theo):**
- Lặp lại **nguyên văn cùng một câu bối cảnh + ánh sáng** ở cả 3 prompt (neo liên tục giữa các lần Extend).
- **Mỗi đoạn đúng 1 hành động.** Không đổi bối cảnh, không cắt cảnh, không thêm sản phẩm khác.
- Sản phẩm **luôn đứng yên, nhãn quay về máy**; chỉ tay, máy quay, đồ vật phụ chuyển động.
- **Không bao giờ** yêu cầu Veo viết chữ, con số, giá, logo.
- **Không mặt người** (chỉ tay): tránh deepfake, tránh bộ lọc chặn, tránh lệch tuổi/giới so với persona.
- Âm thanh Veo = **tiếng môi trường, không lời**. Giọng tiếng Việt do đội thu để đúng từng chữ.
- Không vẽ tuyên bố công dụng thành hình (vd không "the oil becomes perfectly clean").
- Mỗi prompt ≤90 từ.

### Phần H khi dùng Flow (thay cho H thường của `SKILL.md`)
Giống H của `SKILL.md` mục 6.3, **thêm khóa `background`**, giữ nguyên `image` của từng cảnh (để chưa có clip vẫn dựng được từ ảnh):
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
- `background.audio`: `mix` (tiếng Flow nhỏ dưới giọng đọc, mặc định) · `off` (tắt tiếng Flow) · `main` (chỉ tiếng Flow, khi không có giọng).
- **Script tự xử lý:** chưa có clip trong `anh/` → dựng từ ảnh (bản nháp an toàn) với cùng file JSON; có clip → dựng trên clip, tự tăng tốc tối đa 1,3 lần cho vừa `max_seconds`; clip ngắn hơn lời đọc → giữ khung cuối. `tao-video-anh.bat` luôn dựng từ ảnh dù đã có clip.

---

## 4. Credit Flow (gói Google AI Pro) và cài đặt trước ngày thi

**Credit** (theo trang hỗ trợ Flow và các nguồn tháng 10/2026, **kiểm tra lại trong tuần thi**): AI Pro có **1.000 credit/tháng**. Veo 3.1 Fast = **20 credit/lần tạo**, **Extend tính như một lần tạo** (20 credit). Veo 3.1 Quality = 100 credit (không dùng: chậm, đắt). Mỗi bản thêm trong "outputs per prompt" tính thêm 1 lần. Tạo ảnh bằng Nano Banana trong Flow không tốn credit.

| Cách bấm | Credit/video |
|---|---|
| Gốc 2 bản + Extend 1 bản × 2 (**mặc định**) | 40 + 20 + 20 = **80** |
| Tất cả 1 bản | **60** |
| Làm lại 1 đoạn | +20 |

→ 1.000 credit ≈ 12 video. Kế hoạch: tối đa **6 lượt tập** trong tháng (~480 credit), **giữ ≥200 credit cho ngày thi**. Không tạo video Flow trong ngày thi trước giờ thi.

**Cài đặt 1 lần (làm trên đúng laptop thi):**
1. Vào labs.google/flow, đăng nhập **tài khoản có gói Google AI Pro**. Kiểm tra số credit còn lại (biểu tượng hồ sơ/credit).
2. Tạo project **"PTIT YES – THI"**. Đặt sẵn: Veo 3.1 – Fast, 9:16, outputs per prompt = 2.
3. Tập trọn Bước 2–6 với ảnh trong `scripts/mau-thi/anh/` và prompt mẫu ở trên; **bấm giờ từng bước** (thời gian tạo 1–2 phút/đoạn là số tham khảo, chưa đo trên tài khoản của đội).
4. Ghi lại **tên nút thật** (Frames to Video, Add to scene, Extend, Download) vào bản in run-sheet: giao diện Flow đổi thường xuyên.
5. Kiểm tra file tải về: có watermark hiển thị không (gói không phải Ultra có thể có). Có watermark thì **giữ nguyên, không che**: nó khớp với nhãn "Có sử dụng AI".
6. Ghim tab Flow cạnh tab Claude.

---

## 5. Lịch 10 phút

| Phút | Operator (máy) | Người khác |
|---|---|---|
| 0:00–2:00 | Gửi 3 thông tin (ảnh + yêu cầu đầu ra + lưu ý content) → GÓI THI; cần thì `ĐỔI` (như `SKILL.md` mục 5) | Soát fact sheet, khách hàng; chốt cứng 2:00 |
| 2:00–2:30 | **Flow Bước 2**: Frames to Video, dán prompt gốc, bấm Tạo | Tập tiểu phẩm (phần D), lời Presenter (phần E) |
| 2:30–3:00 | Trong lúc chờ: dán H vào `thi/video.json`, kéo thả vào `tao-video.bat` → **bản nháp an toàn từ ảnh** (chưa có clip nên script tự dựng từ ảnh) | |
| 3:00–4:00 | Bước 3 chọn bản → **Bước 4 Extend 1** | Người đọc giọng thu 5 câu vào `thi/giong/` |
| **4:30** | **Mốc bỏ:** chưa có đoạn gốc dùng được → `FLOW BỎ`, chạy lại `tao-video.bat` với giọng thật, xong | Timekeeper hô |
| 4:30–5:30 | **Bước 5 Extend 2** | Tập tiểu phẩm (nói nhỏ) |
| **6:15** | **Mốc chốt:** Extend 2 chưa xong → tải cảnh gốc + Extend 1 | Timekeeper hô |
| 6:15–7:15 | **Bước 6** tải → `tao-video.bat` → **Bước 7** soát clip + checklist 60 giây | Fact-checker soát |
| 7:15–7:30 | Lưu `out/` lên USB + Drive, mở sẵn toàn màn hình | |
| 7:30–10:00 | **Cả đội tập trọn 2 phút 2 lần** | |

Người không ngồi máy **không chờ Flow**: thời gian chờ chính là lúc thu giọng và tập tiểu phẩm.

---

## 6. Sự cố

| Sự cố | Xử lý |
|---|---|
| Flow từ chối tạo (bộ lọc an toàn) | `FLOW SỬA: bị chặn` → Claude bỏ người, bỏ từ nhạy cảm, giữ "hands only" |
| Nhãn/logo méo | Chọn bản còn lại; vẫn méo → `FLOW BỎ` (đoạn gốc) hoặc bỏ đoạn Extend lỗi |
| Extend đổi bối cảnh, nhảy cảnh | Xóa clip đó, `FLOW SỬA` để Claude lặp nguyên văn câu bối cảnh ở đầu prompt |
| Flow đứng ở hàng đợi | Quá mốc 4:30 (gốc) / 6:15 (Extend 2) thì bỏ theo lịch, không chờ thêm |
| Hết credit | Dùng video từ ảnh (`FLOW BỎ`) |
| Mất mạng | Script chạy offline: bản nháp từ ảnh vẫn dựng được |
| Không tải được cả cảnh | Tải từng clip, bỏ hết vào `anh/`, ghi `"background": "<tên clip cuối>"`; hoặc dùng clip đoạn gốc |
| BTC không cho chạy script | Tải clip Flow → CapCut Free: thêm phụ đề, tiêu đề, nhãn #QuảngCáo, nút CTA và giọng theo phần A–B (`SKILL.md` mục 4.4, ~4 phút) |
| Clip ngắn hơn lời đọc | Script tự giữ khung cuối |
| Clip dài hơn 20 giây | Script tự tăng tốc tối đa 1,3 lần, phần thừa bị cắt |
