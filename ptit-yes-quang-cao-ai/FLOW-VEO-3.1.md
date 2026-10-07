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

Claude trả đúng 3 mục C0, C1, C2 theo mẫu dưới. **C2 là kịch bản hướng dẫn bấm: Operator đọc từ trên xuống, gặp khối code nào thì dán khối đó vào Flow.** Chỉ thay chỗ `[...]`, giữ nguyên các dòng còn lại. Trong GÓI THI, **phần C in ngay sau phần 2 (khách hàng)** để Operator bấm Flow trong lúc Claude viết tiếp các phần sau.

### 3.0. Công thức prompt: ẢNH SẢN PHẨM + KEYWORD + HƯỚNG SÁNG TẠO + KHÓA SẢN PHẨM

Theo tài liệu "150+ Google Flow Keywords for Product Videos" (Mike Like Design): **cùng 1 ảnh sản phẩm, đổi keyword là ra concept khác**; keyword chỉ là điểm bắt đầu, phải thêm **bối cảnh + ánh sáng + máy quay + mood** để kết quả ổn định. Keyword là cụm định hướng, **không phải lệnh chính thức của Google**: viết có hoặc không có dấu "/" đều được (skill viết không có "/").

Mỗi prompt Flow gồm đúng 6 dòng, theo thứ tự:

| Dòng | Nội dung | Luật |
|---|---|---|
| 1. KEYWORD | 1 keyword từ bảng 3.1 + "of the exact product from the first frame" | **Đúng 1 concept** mỗi đoạn, không trộn 2 keyword đối lập |
| 2. SET | Bối cảnh + ánh sáng, **giữ nguyên văn ở cả 3 prompt** | **Phải khớp nền của ảnh khung đầu** (Frames to Video giữ nguyên khung đầu). Ảnh nền trơn/studio → "clean [màu nền] studio tabletop matching the first frame"; bối cảnh khách hàng thể hiện bằng đồ vật phụ và hành động tay |
| 3. ACTION + CAMERA + MOOD | 1 hành động duy nhất · 1 chuyển động máy · 1 mood | Hành động do **tay** hoặc đồ vật phụ làm; sản phẩm đứng yên, nhãn quay về máy |
| 4. PRODUCT LOCK | Câu khóa sản phẩm (nguyên văn bên dưới) | Bắt buộc ở cả 3 prompt |
| 5. AUDIO | Tiếng môi trường hợp hành động | Không lời, không nhạc |
| 6. TEXT + PEOPLE RULE | Không chữ mới, chỉ có tay | Nguyên văn bên dưới |

**Câu khóa sản phẩm (dòng 4, nguyên văn):**
`PRODUCT LOCK: the first frame is the single source of truth for the product. Preserve the exact product design, packaging, logo, shape, color and label text. Do not redesign, replace, duplicate or add features to the product.`

**Dòng 6 (nguyên văn):**
`No readable text except what is already printed on the product: no captions, no subtitles, no price, no fake labels, no new logos, no watermark. Hands only, no faces, no dialogue, no talking to camera, no lip movement.`

**Thêm cho Extend 2 (khung cuối):** `Do not generate a new version of the product for the final frame: it is the same product continuing from the previous shot, complete, uncropped and identical.`

Mỗi prompt ≤120 từ.

### 3.1. Bảng chọn keyword theo nhóm sản phẩm (Claude chọn 1 hàng, ghi vào C1)

Chỉ chọn keyword **giữ sản phẩm thật nhìn rõ từ giây 0** và hợp phong cách "review thật" (mục 1.3 của `SKILL.md`):

| Nhóm sản phẩm BTC đưa | Gốc 0–8s (hook + nỗi đau) | Extend 1 8–15s (lợi ích) | Extend 2 15–22s (bằng chứng + CTA) |
|---|---|---|---|
| Gia dụng, bếp, dọn dẹp (cả loại D gắn với dầu ăn, thu gom) | UGC problem solution · slow push-in | POV product demo | hero campaign shot |
| Bình, cốc, hộp đựng, đồ dùng học tập | UGC lifestyle demo · slow push-in | product handling close-up | cinematic hero close-up |
| Đồ uống, thực phẩm đóng gói | fresh ingredient showcase (nguyên liệu đặt cạnh, không đổi bao bì) | product application B-roll (tay rót/mở/chấm) | cinematic hero close-up |
| Mỹ phẩm, chăm sóc cá nhân | product detail showcase · macro product shot | beauty product application (chỉ tay, thoa lên mu bàn tay) | minimalist luxury ad · hero shot |
| Thiết bị, công nghệ, phụ kiện điện tử | product detail showcase | product setup demo / POV product demo | low angle hero shot |
| Hàng có hộp, quà tặng | packaging reveal (hộp đã thấy ở khung đầu) | hands-only unboxing | box-to-hero shot |
| Thời trang, phụ kiện đeo | product detail showcase · macro | product handling close-up (tay cầm, xoay nhẹ) | hero campaign shot |
| Dịch vụ, app, sản phẩm số (loại C) | **Không dùng Flow**: `CHỐT ẢNH`, dựng từ ảnh màn hình | | |

**Máy quay được dùng** (dòng 3): slow push-in · cinematic dolly in · smooth tracking shot · top-down product reveal · overhead product shot · macro product shot · extreme close-up · slow motion product shot · product hero pan. **360 product orbit** chỉ dùng khi mặt sau sản phẩm không có chữ (orbit làm lộ mặt sau, dễ méo nhãn).

**Mood** (dòng 3): clean lifestyle ad · warm everyday realism · fresh morning energy · calm premium feel. Chọn theo khách hàng.

**Không dùng trong phòng thi** (dù có trong tài liệu): mọi kiểu *reveal* che sản phẩm ở giây đầu (smoke, fire, explosion, fog, curtain, particle, dust…), *creative worlds* (moon, space, Times Square 3D, billboard takeover, miniature/giant world, cyberpunk…), *experimental* (product morphing, duplication, material transformation, exploded view, liquid transformation, zero gravity) và mọi cảnh có người mẫu. Lý do: làm sản phẩm biến dạng hoặc giả, ngược phong cách "review thật", dễ bị coi là gây hiểu nhầm. Chỉ dùng khi **BTC yêu cầu rõ** phong cách đó; khi đó vẫn giữ PRODUCT LOCK.

### C0. DÒNG TÓM TẮT
`FLOW: Frames to Video · Veo 3.1 Fast · 9:16 · 720p · gốc + Extend ×2 · ~60–80 credit · Ảnh khung đầu: Ảnh [số] · Keyword: [gốc] → [extend 1] → [extend 2] · Clip thô ~22s → video ≤20s`

### C1. KẾ HOẠCH 3 ĐOẠN
Bảng: Đoạn | Giây | Keyword | Hành động duy nhất | Máy quay | Ghép cảnh trong `video.json`. Phân vai mặc định (khung PAS):

| Đoạn | Giây | Nội dung | Ghép cảnh |
|---|---|---|---|
| Gốc (từ ảnh thật) | 0–8 | Sản phẩm thật, máy đẩy chậm vào. Gợi nỗi đau bằng **đồ vật của cách làm cũ** đặt cạnh (chậu hở, chai cũ…) | Cảnh 1 Hook + Cảnh 2 Vấn đề (`fit: blur` làm mờ khi nói nỗi đau) |
| Extend 1 | 8–15 | **Một** thao tác chứng minh lợi ích chính: tay dùng sản phẩm (rót, mở nắp, gấp…) | Cảnh 3 Giải pháp |
| Extend 2 | 15–22 | **Cảnh sản phẩm chính diện**, nhãn quay về máy, chừa trống phía trên (tiêu đề) và phía dưới (nút CTA) | Cảnh 4 Bằng chứng + Cảnh 5 CTA |

### C2. HƯỚNG DẪN BẤM FLOW (Claude in nguyên khung này, điền chỗ `[...]`)

**Bước 0 (đã làm sẵn trước giờ thi):** tab Flow đã mở project "PTIT YES – THI", đúng tài khoản AI Pro. Cài đặt: model **Veo 3.1 – Fast**, khung **9:16 (dọc)**, độ phân giải **720p**, số bản mỗi lần tạo (outputs, x1–x4) = **2**.

**Bước 1 (chỉ khi ảnh BTC xấu/lộn xộn, Claude ghi "BỎ QUA" nếu ảnh ổn):** trong Flow chọn tạo **ảnh** (Nano Banana), đính kèm Ảnh [số], dán prompt, chọn bản giữ đúng nhãn nhất, dùng bản đó làm ảnh khung đầu ở Bước 2. Tạo ảnh không tốn credit Veo. Ảnh nền trơn nhưng rõ nhãn là **ảnh ổn** (dùng luôn).
```
Use the attached product photo. Preserve the exact product design, packaging, logo, shape, color and label text. Do not redesign or replace the product.
Only replace the background with: [bối cảnh khách hàng, vd a tidy student dorm desk beside a window, soft natural daylight].
Product in sharp focus, centered, label facing the camera, empty space at the top and bottom. No new text, no letters, no extra products. Vertical 9:16.
```

**Bước 2 – đoạn gốc 8 giây:** chọn **Video → Frames to Video** → tải **Ảnh [số]** làm khung đầu (first frame), để trống khung cuối → dán prompt → Tạo. Chờ ~1–2 phút.
```
[KEYWORD GỐC, vd UGC problem solution] of the exact product from the first frame, photorealistic vertical 9:16, 8 seconds.
[SET: bối cảnh + ánh sáng khớp nền ảnh khung đầu, giữ nguyên văn ở cả 3 prompt].
[ONE ACTION, vd an open bowl of used oil sits beside the product]; the product stays completely still, label facing the camera. Camera: [vd slow push-in]. Mood: [vd warm everyday realism].
PRODUCT LOCK: the first frame is the single source of truth for the product. Preserve the exact product design, packaging, logo, shape, color and label text. Do not redesign, replace, duplicate or add features to the product.
Audio: quiet ambient [room] sounds only, no music, no voice-over.
No readable text except what is already printed on the product: no captions, no subtitles, no price, no fake labels, no new logos, no watermark. Hands only, no faces, no dialogue, no talking to camera, no lip movement.
```

**Bước 3 – chọn bản:** xem 2 bản, dừng hình ở giây 0 và 7, chọn bản **nhãn đúng nhất** → thêm vào cảnh (**Add to scene** / Scenebuilder). Cả 2 bản méo nhãn → `FLOW BỎ`.

**Bước 4 – Extend 1 (+7 giây):** trong Scenebuilder bấm **+** sau clip → **Extend** → đặt số bản = **1** → dán prompt → Tạo.
```
Continue seamlessly from the last frame: [KEYWORD EXTEND 1, vd POV product demo] of the same exact product.
[SET: đúng câu ở Bước 2].
[ONE ACTION chứng minh lợi ích chính, vd a pair of hands pours oil through the product's mesh filter; the product body does not move or change]. Camera: [vd smooth tracking shot]. Mood: [như Bước 2].
PRODUCT LOCK: the first frame is the single source of truth for the product. Preserve the exact product design, packaging, logo, shape, color and label text. Do not redesign, replace, duplicate or add features to the product.
Audio: [tiếng của hành động, vd soft pouring sound] and ambient room sound only, no music, no voice-over.
No readable text except what is already printed on the product: no captions, no subtitles, no price, no fake labels, no new logos, no watermark. Hands only, no faces, no dialogue, no talking to camera, no lip movement.
```

**Bước 5 – Extend 2 (+7 giây):** **+** → **Extend** → dán prompt → Tạo.
```
Continue seamlessly: [KEYWORD EXTEND 2, vd hero campaign shot] of the same exact product.
[SET: đúng câu ở Bước 2].
The hands leave the frame. The camera settles into a clean centered hero shot, the product completely still, label facing the camera, empty space above and below it. Camera: [vd slow push-in then hold]. Mood: [như Bước 2].
PRODUCT LOCK: the first frame is the single source of truth for the product. Preserve the exact product design, packaging, logo, shape, color and label text. Do not redesign, replace, duplicate or add features to the product. Do not generate a new version of the product for the final frame: it is the same product continuing from the previous shot, complete, uncropped and identical.
Audio: ambient sound fades softly, no music, no voice-over.
No readable text except what is already printed on the product: no captions, no subtitles, no price, no fake labels, no new logos, no watermark. No hands, no faces, no new objects.
```

**Bước 6 – tải và hoàn thiện:** tải **cả cảnh** (bản đã nối, 720p) → lưu vào `thi/anh/` (không cần đổi tên, script tự lấy clip mới nhất; hoặc đặt tên `veo.mp4`) → dán phần H vào `thi/video.json` → kéo thả `thi` vào `tao-video.bat`.

**Bước 7 – soát clip (Fact-checker, 30 giây):** dừng hình ở giây **0, 7, 14, 21**, so hình dáng, màu, logo, **chữ trên nhãn** với sản phẩm thật. Sai ở đâu:
- Đoạn gốc sai → `FLOW BỎ`, dùng video từ ảnh.
- Extend 2 sai → tải cảnh chỉ gồm gốc + Extend 1 (~15 giây) hoặc xóa clip cuối trong Scenebuilder rồi tải lại; script tự giữ khung cuối cho đủ lời đọc.
- Extend 1 sai → xóa clip đó, `FLOW SỬA: đoạn 2 …` nếu còn trước 5:00, không thì chỉ dùng đoạn gốc 8 giây.

**Luật viết prompt (Claude phải tuân theo):**
- Đúng công thức 6 dòng ở mục 3.0; keyword lấy từ bảng 3.1, đúng nhóm sản phẩm.
- Câu SET **giống hệt nhau** ở cả 3 prompt và **khớp nền ảnh khung đầu**.
- **Mỗi đoạn đúng 1 hành động, 1 keyword.** Không đổi bối cảnh, không cắt cảnh, không thêm sản phẩm khác.
- Sản phẩm **luôn đứng yên, nhãn quay về máy**; chỉ tay, máy quay, đồ vật phụ chuyển động.
- **Không bao giờ** yêu cầu Veo viết chữ, con số, giá, logo. Chữ tiếng Việt do script vẽ.
- **Không mặt người, không người mẫu** (chỉ tay).
- Âm thanh = tiếng môi trường/tiếng của hành động, **không lời, không nhạc**. Giọng tiếng Việt do đội thu.
- Không vẽ tuyên bố công dụng thành hình (vd không "the oil becomes perfectly clean").
- `FLOW SỬA`: chỉ đổi dòng 1 (keyword) hoặc dòng 3 (hành động/máy quay) của đúng đoạn lỗi; giữ nguyên SET và PRODUCT LOCK.

### 3.2. Frames to Video hay Ingredients?

| Chế độ | Khi nào | Đánh đổi |
|---|---|---|
| **Frames to Video** (mặc định) | Mọi lần thi | Khung đầu chính là ảnh thật → nhãn đúng nhất ở giây 0; bối cảnh bị giới hạn theo nền ảnh |
| **Ingredients** (ảnh sản phẩm làm reference) | Chỉ khi ảnh BTC không làm khung đầu được (sản phẩm quá nhỏ, nghiêng, bị che) và không kịp sửa ảnh ở Bước 1 | Bối cảnh tự do hơn nhưng sản phẩm dễ bị "vẽ lại": dòng 1 đổi thành "[KEYWORD] of the exact product from the reference image", PRODUCT LOCK đổi "the first frame" thành "the reference image". Soát nhãn kỹ hơn ở Bước 7 |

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
2. Tạo project **"PTIT YES – THI"**. Đặt sẵn: Veo 3.1 – Fast, 9:16, 720p, outputs = 2. Tên model trong giao diện có thể khác (tài liệu Mike Like Design chụp một bản giao diện có model khác và tùy chọn 4/6/8/10 giây, 360p/720p): chọn **model nhanh nhất có nút Extend**, thời lượng **8 giây**.
3. Tập trọn Bước 2–6 với ảnh trong `scripts/mau-thi/anh/` và prompt mẫu ở trên; **bấm giờ từng bước** (thời gian tạo 1–2 phút/đoạn là số tham khảo, chưa đo trên tài khoản của đội).
4. Ghi lại **tên nút thật** (Frames to Video, Add to scene, Extend, Download) vào bản in run-sheet: giao diện Flow đổi thường xuyên.
5. Kiểm tra file tải về: có watermark hiển thị không (gói không phải Ultra có thể có). Có watermark thì **giữ nguyên, không che**: nó khớp với nhãn "Có sử dụng AI".
6. Ghim tab Flow cạnh tab Claude.

**Tập keyword trước ngày thi** (quy trình "1 ảnh → nhiều concept" của tài liệu keyword, làm ở 360p để đỡ credit):
1. Lấy 1 ảnh sản phẩm thật (hoặc `mau-thi/anh/1.jpg`), giữ nguyên ảnh, model, thời lượng; chỉ đổi dòng 1 (keyword).
2. Mỗi nhóm sản phẩm ở bảng 3.1 thử 2–3 keyword cho đoạn gốc, **360p, x3**. Chấm: nhãn còn đúng không, sản phẩm có bị vẽ lại không, có hợp "review thật" không.
3. Giữ 1 keyword thắng cho mỗi đoạn, thử lại ở **720p** với cả 2 lần Extend.
4. Keyword nào thắng khác bảng 3.1 thì **sửa bảng 3.1** trong file này trước ngày thi, để Claude dùng đúng keyword đội đã tập.
5. Trong phòng thi **không thử keyword**: 720p, đúng keyword trong bảng, không tạo nhiều biến thể.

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
