---
name: ptit-yes-quang-cao-ai
description: Quy trình chuẩn cho Vòng 2 "Kỹ năng kinh doanh số" PTIT YES. Đội nhận 1 sản phẩm ngẫu nhiên, có 10 phút để dùng AI làm video quảng cáo dọc 9:16 dài tối đa 20 giây (dự phòng là poster hoặc carousel), rồi trình bày 2 phút có tiểu phẩm. Chatbot lên ý tưởng, kịch bản và hướng dẫn bấm kèm prompt cho Flow (Veo 3.1, đoạn gốc 8 giây + 2 lần Extend); scripts/make_video.py tự ghép giọng tự thu, chữ, nhãn và CTA lên clip Flow. Dùng skill này khi người dùng gửi ảnh, nhãn hoặc thông tin sản phẩm và cần fact sheet, chân dung khách hàng, kịch bản video ≤20s, lời đọc TTS, prompt ảnh/video, kịch bản tiểu phẩm, bài nói 2 phút, CTA hoặc kiểm tra luật quảng cáo. Cũng dùng khi luyện tập, chọn công cụ, model hoặc mức effort cho bài thi này. Khi thi chỉ hỏi 1 lần đúng 3 câu (vật dụng BTC đưa, yêu cầu đầu ra, lưu ý content) rồi trả GÓI THI gồm cả gói Flow (file FLOW-VEO-3.1.md) và tiểu phẩm Mini School nguyên văn đã điền chỗ trống. Lệnh phụ gồm "ĐỔI", "CHỐT", "FLOW SỬA", "FLOW BỎ", "SỬA", "CỨU".
---

# Quảng cáo AI trong 10 phút: video ≤20s + tiểu phẩm 2 phút

> File này gộp 2 báo cáo nghiên cứu "Trend TikTok cho thi AI quảng bá" và "Cẩm nang thi Kỹ năng kinh doanh số". Khi hai báo cáo mâu thuẫn, file này đã chọn sẵn một phương án (xem mục 15). Mọi số liệu về hạn mức hay giá công cụ AI là số liệu tháng 10/2026 và **phải kiểm tra lại trong tuần thi**.

---

## 0. Cách dùng skill này

### 0.1. Với đội thi

1. **Trước ngày thi:** nạp file này vào Claude Pro trên **đúng chiếc laptop thi**: tải cả thư mục `ptit-yes-quang-cao-ai/` (nén zip) lên làm Skill, hoặc tạo 1 Project "PTIT YES Vòng 2", dán toàn bộ file này vào phần hướng dẫn (instructions) và tải **`FLOW-VEO-3.1.md`** lên phần Kiến thức. Làm thêm **bản sao dự phòng** trên ChatGPT Plus (một Project, cùng 2 file). **Không dùng app Gemini thông thường**: mọi việc tạo hình làm trong **Flow**. Thông tin đội (thành viên, vai, slogan, kênh) đã cố định ở mục 1.4, **không cần khai báo**. Việc cài đặt máy xem mục 13 (gõ `CHUẨN BỊ` để Claude in danh sách). Sau đó chạy thử 1 vòng trọn vẹn (mục 14).
2. **Trong phòng thi: Claude chỉ hỏi 3 thứ, 1 lần duy nhất** (mục 0.3):
   - Hình ảnh/vật dụng BTC đưa là gì (gửi ảnh, hoặc mô tả nếu không có ảnh).
   - Yêu cầu về đầu ra sản phẩm (nếu có).
   - Lưu ý về content (nếu có).
   Gửi cả 3 trong 1 tin nhắn (gửi ảnh ngay từ đầu cũng được, Claude không hỏi lại). Claude trả về **GÓI THI** trong 1 lượt: BRIEF, fact sheet, khách hàng đã chọn, kịch bản video, lời đọc, **hướng dẫn bấm Flow kèm 3 prompt dán sẵn** (gốc 8 giây + Extend 1 + Extend 2), **tiểu phẩm Mini School nguyên văn đã điền đủ chỗ trống**, lời Presenter, bảng đối chiếu và **file `video.json`** (mục 6.3).
   - Lệnh phụ: `ĐỔI` (dùng khách hàng dự phòng), `CHỐT: ...` (tự chọn khách hàng/lợi ích/CTA), `SỬA: ...`, `FLOW SỬA: ...` khi 1 đoạn Flow lỗi, `FLOW BỎ` để quay về video từ ảnh, `CỨU: ...` để hạ cấp đầu ra (mục 6.4).
   - **Flow làm video:** Operator đọc phần C từ trên xuống, dán từng prompt vào Flow (đoạn gốc từ ảnh thật → Extend → Extend), tải clip ~22 giây về `thi/anh/`. Chi tiết ở **`FLOW-VEO-3.1.md`**.
   - Con người chỉ đưa dữ liệu (ảnh BTC đưa, giọng tự thu) và bấm theo hướng dẫn. **Chữ, nhãn, CTA và giọng do `scripts/make_video.py` tự ghép lên clip Flow** (mục 4.0).
3. **Sau mỗi vòng tập:** gửi video và kịch bản cho chatbot (Claude, hoặc ChatGPT Plus ở chế độ suy nghĩ sâu) để chấm theo checklist ở mục 11.4.

### 0.2. Quy tắc cho Claude khi skill này được kích hoạt

- **Chỉ hỏi đúng 3 câu ở mục 0.3, tối đa 1 lần.** Không hỏi thông tin đội, tài khoản, máy hay bất cứ điều gì khác: dùng giá trị cố định ở mục 1.4 và mặc định của skill. Nhận được câu trả lời (hoặc tin nhắn đầu đã có ảnh/mô tả đồ vật) thì **trả ngay GÓI THI** (mục 6.3), không hỏi thêm. Câu 2, 3 bỏ trống nghĩa là "không có".
- **Đang thi:** trả lời **ngắn, đúng định dạng đầu ra đã quy định, không giải thích**. Thiếu thông tin thì tự chọn phương án an toàn nhất và ghi `[giả định]`.
- **GÓI THI và các lệnh `CHỐT`, `ĐỔI`, `FLOW`, `FLOW SỬA`, `FLOW BỎ`** (và lệnh cũ `CHỐT VEO`, `VEO…`): đọc và làm đúng file `FLOW-VEO-3.1.md` (cùng thư mục với file này, hoặc trong phần Kiến thức) để viết phần C (GÓI FLOW) và phần H có `background`. Không thấy file đó thì nói rõ, phần C dùng mẫu rút gọn ở mục 8.2, phần H vẫn thêm `background`. `CHỐT ẢNH` hoặc BRIEF không có `video` thì không dùng Flow.
- **Luôn chuẩn hóa đề bài trước** (mục 6.0): GÓI THI mở đầu bằng bảng BRIEF CHUẨN HÓA, lấy từ câu trả lời 2 và 3. Mọi thứ phía sau (khung, JSON, tiểu phẩm) lấy giá trị từ bảng này.
- **Tiểu phẩm (phần D):** giữ **nguyên văn** kịch bản của đội ở mục 9.2, chỉ điền 13 chỗ trống theo luật điền ở mục 9.2, đúng với **thực tế sản phẩm** (fact sheet) và **thực tế dự án** (đội Mini School, ECOllect, mục 1.4).
- **Nhãn là chân lý:** chỉ dùng thông tin đọc được trên ảnh nhãn hoặc do BTC cung cấp. Chữ không đọc rõ thì ghi `[không rõ]`. Không bịa công dụng, giá, khuyến mãi, số liệu, đánh giá hay chứng nhận.
- Luôn tự soát danh sách từ cấm (mục 11.1) trước khi trả kết quả.
- Viết tiếng Việt có dấu chuẩn. Prompt cho công cụ tạo ảnh hoặc video viết bằng tiếng Anh.
- Claude **không tạo ảnh, video hay giọng đọc**. Claude tạo chữ: fact sheet, kịch bản, lời đọc, **hướng dẫn bấm Flow + prompt** và **`video.json`** để script tự hoàn thiện (mục 4.0). GÓI THI luôn phải có phần C và phần H; lệnh SỬA đụng tới chữ trên video thì trả lại cả khối JSON đã sửa.
- Đánh số ảnh theo đúng thứ tự người dùng gửi (Ảnh 1, Ảnh 2…) và ghi 1 dòng mỗi ảnh chụp gì, để `image` trong JSON khớp với tên file 1.jpg, 2.jpg… trong `thi/anh/`.
- **Không ở chế độ thi** (đang luyện tập hoặc hỏi đáp): giải thích đầy đủ, dẫn mục liên quan trong file này. Gõ `CHUẨN BỊ` thì in checklist mục 13, không hỏi gì.

### 0.3. Ba câu hỏi duy nhất

**Khi nào hỏi:** tin nhắn của người dùng **chưa có** ảnh hay mô tả đồ vật BTC đưa (ví dụ chỉ gõ `BẮT ĐẦU`, "bắt đầu thi", "chào"). Tin nhắn đã có ảnh hoặc mô tả đồ vật thì **không hỏi**, trả GÓI THI luôn (câu 2, 3 không nói = "không có").

**Claude gửi nguyên khối sau, không thêm lời nào:**

```
Gửi mình 3 thứ trong 1 tin nhắn:
1. Hình ảnh/vật dụng BTC đưa: ảnh chụp mặt trước, mặt sau, nhãn (chụp rõ chữ). Không có ảnh thì mô tả đồ vật.
2. Yêu cầu về đầu ra (nếu có): loại ấn phẩm (video/poster/carousel), tỉ lệ khung, độ dài, kênh, cách nộp. Không có thì ghi "không".
3. Lưu ý về content (nếu có): khách hàng bắt buộc, câu/slogan/CTA bắt buộc, điều cấm, ngôn ngữ, thông tin BTC nói thêm về sản phẩm. Không có thì ghi "không".
```

**Câu trả lời đi vào đâu:**

| Câu | Đi vào | Ghi chú |
|---|---|---|
| 1. Hình ảnh/vật dụng | ẢNH, FACT SHEET, loại đồ vật A–E (mục 6.0 bước 1) | Thông tin BTC nói miệng về sản phẩm cũng ghi vào FACT SHEET, đánh dấu "(BTC nói)" |
| 2. Yêu cầu đầu ra | BRIEF: `outputs`, `ratio`, `max_seconds`, số cảnh, kênh (mục 6.0 bước 2) | Không có → mặc định: video 9:16 ≤20 giây + poster, TikTok |
| 3. Lưu ý content | BRIEF: khách hàng bắt buộc, thông điệp/CTA bắt buộc, ngôn ngữ, điều cấm thêm; tự soát phần G | Câu bắt buộc: xem luật "câu bắt buộc" ở mục 6.0 bước 2 |

---

## 1. Thành phẩm mong muốn: định nghĩa "thắng"

### 1.1. Đầu ra bắt buộc

| Thành phẩm | Chuẩn |
|---|---|
| **Video quảng cáo** | 9:16, 1080×1920, MP4, **15–20 giây (giới hạn cứng ≤20 giây)**, nền là clip Flow tạo từ chính ảnh sản phẩm thật, có âm thanh và phụ đề, **sản phẩm thật xuất hiện ở giây 0–3**, CTA vừa nói vừa hiện chữ ở cuối, có dòng "#QuảngCáo · Có sử dụng AI" |
| **Tiểu phẩm "Mini School"** | Diễn trực tiếp theo kịch bản cố định ở mục 9.2, tổng khoảng 55 giây, chia 2 phần bọc quanh video |
| **Thuyết trình** | Đúng 2:00, gồm tiểu phẩm, chiếu video và phần giải thích 4 tiêu chí |
| **Dự phòng** | Poster/carousel 9:16 hoặc 4:5 trên Canva với cùng thông điệp |

**Vì sao video chỉ cần ≤20 giây:** 2 phút trình bày phải chứa cả tiểu phẩm nguyên văn của đội (khoảng 75–85 giây) và lời mở, lời nối của Presenter (khoảng 15 giây). TikTok cũng khuyến nghị đưa thông điệp sản phẩm vào 3 giây đầu và đặt hook trong 6 giây đầu, nên một video 15–20 giây đã đủ chỗ cho Hook → Vấn đề → Lợi ích → CTA.

**Chia việc giữa video và tiểu phẩm để không nói lặp:** video là quảng cáo, lo phần **tính năng → lợi ích → bằng chứng trên nhãn → CTA**. Tiểu phẩm lo phần **con người**: khách hàng là ai, nỗi đau và cách làm cũ, sự nghi ngờ, trải nghiệm thử, lời khuyên trung thực "không dành cho tất cả" và hành động theo CTA.

### 1.2. Bốn tiêu chí chấm phải "nhìn thấy được"

Vòng 2 chiếm 70% tổng điểm và chấm 4 tiêu chí: khách hàng mục tiêu, lợi ích nổi bật, CTA và thông tin chính xác. Mỗi tiêu chí phải **hiện ra trên video trong vài giây**, không chỉ được giải thích bằng lời.

| Tiêu chí | Trên video | Trong tiểu phẩm | Khi thuyết trình |
|---|---|---|---|
| Khách hàng mục tiêu | Hook gọi tên persona ("Sinh viên ở trọ ơi…"), bối cảnh đúng persona | Diễn viên **đóng chính persona** | Câu job story "Khi…, tôi muốn…, để…" |
| Lợi ích nổi bật | **Đúng 1** lợi ích, lặp ở hook, thân và CTA | Cảnh 2: vấn đề được giải quyết | "Thông số X trên nhãn nghĩa là bạn được Y" |
| CTA | 1 hành động, vừa nói vừa hiện chữ, có end card | Diễn viên **làm đúng CTA** trên sân khấu | Lý do chọn CTA này (ít ma sát, hợp kênh) |
| Thông tin chính xác | Mọi tuyên bố truy được về nhãn, dùng ảnh sản phẩm thật, đúng dấu | Lời thoại cũng không bịa | Giơ fact sheet, nói về nhãn #QuảngCáo/AI |

**Mã nhớ 1-1-1-1-0:** **1** khách hàng, **1** lợi ích chính, **1** bằng chứng thật trên nhãn, **1** CTA, **0** lời nói sai.

### 1.3. Vì sao chọn phong cách "review thật"

- Báo cáo **TikTok Next 2026** nêu 3 xu hướng: Reali-TEA (chân thực), Curiosity Detours (tò mò khám phá) và Emotional ROI (mua có chủ đích, tin "thử nghiệm thực tế"). Theo tóm tắt của CafeBiz, 81% người dùng muốn thấy sản phẩm được dùng thật.
- **95% người tiêu dùng Việt Nam** nói nội dung chân thực ảnh hưởng trực tiếp đến quyết định mua (TikTok Shop Summit VN 2026).
- Hướng dẫn quảng cáo chính thức của TikTok: thông điệp trong 3 giây đầu, phụ đề, bắt buộc có âm thanh, CTA rõ ở cuối, phong cách DIY và ít bóng bẩy.
- Hệ quả: **clip Flow luôn bắt đầu từ ảnh thật của sản phẩm (sản phẩm đứng yên, nhãn giữ nguyên), giọng kiểu UGC nói thẳng với người xem, AI chỉ tạo chuyển động và bối cảnh.** Đừng xây chiến lược quanh một bài nhạc trend. Meme (ví dụ nhại cấu trúc "đậm đà, …, hậu vị …" của Laura Coffee) chỉ nên là lớp gia vị.

### 1.4. Bản sắc đội Mini School và cầu nối với dự án ECOllect

Đội **Mini School** thi PTIT Young E-Business Star 2026 với dự án **ECOllect**: nền tảng B2B số hóa chuỗi thu gom dầu ăn đã qua sử dụng (UCO) từ quán ăn nhỏ, gồm Zalo Mini App cho quán và người thu gom, Dashboard cho doanh nghiệp thu mua và AI hỗ trợ kiểm tra chất lượng, dự báo, tối ưu tuyến. Vòng 2 dùng sản phẩm ngẫu nhiên, nhưng đội nên mang theo **3 nguyên tắc của ECOllect**, vì chúng trùng với cách chấm của vòng này:

| Nguyên tắc trong ECOllect | Áp vào quảng cáo vòng 2 | Câu nói khi thuyết trình |
|---|---|---|
| "Dầu được ghi nhận theo **khối lượng cân thực tế**, không phải ước lượng bằng mắt" | **Nhãn là chân lý**: mọi tuyên bố truy được về nhãn, có bảng đối chiếu | "Như ECOllect cân dầu thật thay vì ước lượng, Mini School viết quảng cáo bằng thông tin thật trên nhãn." |
| "AI **đề xuất**, con người **quyết định**" (AI-1 chỉ cảnh báo, nhân viên xác nhận hạng dầu) | AI viết nháp và đổi nền, người chọn insight và kiểm chứng | "AI của chúng tôi gợi ý, con người chịu trách nhiệm." |
| "Mọi tính năng phụ thuộc thiết bị đều có **đường thủ công song song**" | Thang hạ cấp đầu ra (mục 4.5) và tiểu phẩm làm phao khi video lỗi | (không cần nói, chỉ cần làm) |

**Câu cầu nối chỉ dùng 1 lần, tối đa 5 giây.** Giám khảo chấm quảng cáo cho sản phẩm được giao, không chấm lại ECOllect. Nói dài về dự án là lạc đề.

**Phân vai cố định (Claude dùng luôn, không hỏi lại):**

| Thành viên | Chuyên ngành | Vai đề xuất |
|---|---|---|
| Phạm Gia Khánh | Trí tuệ nhân tạo | **Operator** (ngồi máy: Claude, Flow, script, bấm phát video). Cuối tiểu phẩm ra đồng thanh |
| Doãn Thanh Phương | Công nghệ thông tin | **Fact-checker + timekeeper** (giữ fact sheet, quyền phủ quyết, kiểm tra file xuất). Đóng **Chủ nhà** |
| Trần Mai Trang | Marketing | **Strategist** (persona, khung, CTA). Đóng **Người tư vấn** |
| Thái Thùy Trang | Thương mại điện tử | Đóng **Bạn khách**. Phụ trách kênh và CTA (TikTok, Zalo OA) khi trả lời Q&A |
| Phạm Tài Thu | Công nghệ tài chính | **Presenter** (lời mở và lời nối 15 giây, Q&A). Trong tiểu phẩm là **người quay ra giám khảo nói "Vì chúng tôi là Mini School!"** |

**Slogan cố định:** "Mini School – Hiểu đúng nhu cầu, nói đúng sự thật." **Màu:** lấy theo bao bì sản phẩm mỗi lần thi. **Máy thi:** Windows, chạy `tao-video.bat`. **Model:** Sonnet, effort thấp nhất.

Kênh và CTA lấy từ kinh nghiệm ECOllect: khách hàng trung niên hoặc chủ quán thì dùng CTA kiểu **"Nhắn Zalo OA '[TỪ KHÓA]'"**; khách Gen Z/sinh viên thì dùng **"Bình luận '[TỪ KHÓA]'"** trên TikTok.

---

## 2. Chatbot, model và mức effort (đội dùng Claude Pro + ChatGPT Plus + Google AI Pro cho Flow + Canva Pro)

### 2.1. Đội đang có gì

| Tài khoản | Dùng được | Hạn mức đáng chú ý |
|---|---|---|
| **Claude Pro** | Sonnet 5.5, Opus 5.5, Haiku 4.5 (và Fable 5.1 nếu có trong danh sách chọn model); Projects; tải Skill; **Claude Design** (research preview) | Hạn mức theo cửa sổ 5 giờ, rộng hơn bản Free nhiều; Claude Design và model lớn tiêu hạn mức nhanh hơn |
| **ChatGPT Plus** | Model chính của gói Plus, chế độ suy nghĩ sâu, ChatGPT Images 2.0 | Dự phòng nóng cho chatbot |
| **Google AI Pro → chỉ dùng Flow** | **Flow** (labs.google/flow): Veo 3.1 Fast, Frames to Video, Extend, Scenebuilder; Nano Banana tạo/sửa ảnh ngay trong Flow | **1.000 credit/tháng**; Veo 3.1 Fast 20 credit/lần tạo, Extend cũng 20 credit → ~60–80 credit/video. **Giữ ≥200 credit cho ngày thi**. Không dùng app Gemini thông thường |
| **Canva Pro** | Template Pro, Brand Kit, xóa nền, Bulk Create | API tự điền template (Autofill) chỉ mở cho Canva Enterprise, nên **không tự động hóa Canva từ chatbot được** |

### 2.2. Bảng chọn

| Giai đoạn | Dùng gì | Mức suy nghĩ (effort) | Lý do |
|---|---|---|---|
| **Trong phòng thi**: GÓI THI, ĐỔI/CHỐT, SỬA | **Claude Sonnet 5.5**, trong Project (hoặc Skill) đã nạp file này | **Thấp nhất** / tắt extended thinking | Nhanh, đọc ảnh nhãn tốt, tiếng Việt tốt. Mục tiêu mỗi lượt ≤45 giây |
| Trong phòng thi, phương án B | Claude Opus 5.5 | **low** (mặc định của Opus 5.5 là medium, phải hạ xuống) | Dùng nếu khi tập thấy Sonnet đọc nhãn chưa chuẩn. Chậm hơn Sonnet |
| Trong phòng thi, dự phòng nóng | ChatGPT Plus (Project chứa cùng file), trả lời nhanh | Thấp | Khi Claude chậm/hết lượt |
| **Trong phòng thi: tạo video** | **Flow + Veo 3.1 Fast**, làm theo phần C của GÓI THI | — | Đoạn gốc từ ảnh thật + 2 lần Extend ≈ 22 giây. Xem `FLOW-VEO-3.1.md` |
| Trong phòng thi, ấn phẩm tĩnh đẹp (tùy chọn) | **Claude Design** ở tab riêng, chạy song song với script | — | Chỉ khi BTC yêu cầu poster/ấn phẩm tĩnh, hoặc muốn thêm poster đẹp hơn `poster.png`. Xem mục 4.6 |
| **Trước ngày thi**: chiến lược, sửa skill, chấm video tập | **Claude Opus 5.5, effort high** (Fable 5.1 nếu có, cho phần review sâu) | Cao | Không bị giới hạn thời gian |
| **Trước ngày thi**: bộ nhận diện, template poster | **Claude Design** → xuất sang Canva Pro | — | Làm 1 lần, dùng lại trong phòng thi |

### 2.3. Quy tắc dùng trong phòng thi

- **Giữ hạn mức:** hạn chế dùng Claude (nhất là Claude Design và Opus) trong khoảng 5 giờ trước giờ thi.
- **Không bật suy nghĩ sâu / effort cao trong 10 phút thi.** Phần sáng tạo đã nằm sẵn trong template của skill.
- Tên nút chỉnh model và effort trên claude.ai có thể đổi. **Kiểm tra trên đúng tài khoản thi trước ngày thi.**
- **Quy tắc 60 giây:** một lượt chạy quá 60 giây thì bấm dừng và dán đúng prompt đó sang ChatGPT Plus.
- **Chỉ dùng 1 chatbot chính đã tập.** Đổi chatbot giữa chừng làm định dạng đầu ra thay đổi và gây chậm.
- Prompt ở mục 6 dùng được cho mọi chatbot.

### 2.4. Kết quả kiểm thử với Sonnet (7/10/2026)

Chạy 2 đề thử bằng model **Sonnet** (tác tử đọc nguyên `SKILL.md` này rồi nhận lệnh như trong phòng thi):

| | Đề 1: bình giữ nhiệt, BTC không yêu cầu gì | Đề 2: bình lọc dầu, BTC yêu cầu "carousel Facebook, không video, khách hàng bắt buộc là sinh viên KTX, bắt buộc câu 'Sống xanh từ căn bếp nhỏ'" |
|---|---|---|
| BẮT ĐẦU | ~34 giây (kể cả đọc file skill + 3 ảnh) | ~39 giây |
| BRIEF chuẩn hóa | Đúng mặc định: video + poster, 9:16, ≤20s | **Đúng**: `["carousel"]`, 4:5, Facebook, giữ đúng khách hàng và câu bắt buộc |
| CHỐT | ~39 giây | ~39 giây |
| JSON phần H | Hợp lệ (có kèm khối ```json, script vẫn đọc được); dùng đúng `blur` cho cảnh nỗi đau, `say` cho "ba lẻ tư" | Hợp lệ; câu bắt buộc đặt ở slide CTA và CTA tiểu phẩm |
| Tự soát của script | OK, không cảnh báo | OK, không cảnh báo |
| Dựng | Video 16,2 giây trong 30 giây | 5 slide carousel trong 2 giây |

**Lỗi phát hiện và đã sửa:** tiêu đề dài bị xuống 2 dòng và đè lên ảnh sản phẩm (lỗi bố cục của script, không phải của Sonnet). Đã thêm tự co chữ.

**Giới hạn của bài thử:** tác tử thử chạy model Sonnet hiện hành ở mức effort mặc định, không chỉnh được xuống "thấp", và phải tự đọc file skill (chậm hơn so với Project đã nạp sẵn). Trên claude.ai với effort thấp, mỗi lượt nhiều khả năng nhanh hơn hoặc bằng con số trên. Định dạng đầu ra không phụ thuộc effort vì skill đã quy định sẵn từng mục. **Đội vẫn phải bấm giờ trên tài khoản của mình** (mục 14, buổi 2).

**Kiểm thử lại sau khi chuyển sang Flow (7/10/2026, Sonnet, đề bình giữ nhiệt):** `CHỐT` mất ~31 giây, trả đủ A–H; phần C đúng C0–C2, Bước 1 tự ghi "BỎ QUA" vì ảnh ổn, 3 prompt lặp nguyên văn cùng câu bối cảnh, mỗi đoạn 1 hành động, không chữ, không mặt người; phần H có `background`, script tự soát OK. `BẮT ĐẦU` mất ~81 giây vì tác tử thử phải tự đọc 2 file dài: trên Project đã nạp sẵn sẽ nhanh hơn, **vẫn phải bấm giờ trên tài khoản đội**.

**Kiểm thử luồng 3 câu hỏi (7/10/2026, Sonnet, đề bình giữ nhiệt, BTC bắt buộc khách hàng KTX + câu "Ấm áp suốt ngày dài" + cấm nhắc giá):** tin đầu `BẮT ĐẦU` → Claude gửi đúng nguyên khối 3 câu hỏi; GÓI THI đủ 0–H, tiểu phẩm **khớp nguyên văn 16/16 câu thoại** (kiểm bằng máy), JSON hợp lệ; mất ~134 giây (gồm xem 3 ảnh và ghi file). Các chỗ Sonnet thấy mơ hồ đã sửa thành luật rõ: câu bắt buộc (mục 6.0), điều cấm chạm câu thoại nguyên văn, khách hàng do BTC chỉ định, nền ảnh khung đầu (FLOW-VEO-3.1.md mục 3.0), ngân sách 55 tiếng.

**Ghi chú cho đội khi dùng Sonnet effort thấp:** trả lời đủ 3 câu trong 1 tin nhắn, chép **nguyên văn** yêu cầu và lưu ý của BTC; nếu JSON thiếu khóa thì gõ `SỬA: trả lại JSON đầy đủ theo phần H`. Lỗi chính tả hay từ cấm trong JSON đã có bước tự soát của script bắt lại.

---

## 3. Cân bằng thời gian giữa lên ý tưởng và tạo video

### 3.1. Tỷ lệ khi dùng Flow: 20 / 47 / 8 / 25

| Pha | Thời gian | Tỷ lệ | Việc |
|---|---|---|---|
| **Ý tưởng (Claude)** | 0:00–2:00 | 20% | Gửi 3 thông tin → Claude trả GÓI THI (BRIEF, fact sheet, khách hàng, kịch bản, hướng dẫn Flow + 3 prompt, tiểu phẩm đã điền, JSON). Đội soát, cần thì `ĐỔI` 1 lần. **Chốt cứng tại 2:00** |
| **Sản xuất (Flow)** | 2:00–6:45 | 47% | Đoạn gốc từ ảnh → Extend 1 → Extend 2 → tải clip → `tao-video.bat`. Operator chủ yếu **chờ**; trong lúc chờ: dựng bản nháp từ ảnh, thu giọng. Mốc bỏ **4:30**, mốc chốt **6:15** |
| **Kiểm và lưu** | 6:45–7:30 | 8% | Soát clip ở giây 0/7/14/21, checklist 60 giây, lưu 2 nơi |
| **Tập diễn** | 7:30–10:00 | 25% | Cả đội tập trọn 2 phút 2 lần. **Người không ngồi máy đã tập tiểu phẩm từ 2:30** trong lúc Flow chạy |

Nếu bỏ Flow (`FLOW BỎ` hoặc `CHỐT ẢNH`), quay về tỷ lệ cũ 22 / 28 / 15 / 35: video từ ảnh xong lúc ~4:45, tập từ 6:30.

**Nguyên lý:** 10 phút chỉ đủ để **thực thi một quy trình đã tập thuộc**, không đủ để sáng tạo từ đầu. Phần sáng tạo (hook, khung, CTA, tiểu phẩm, bố cục video) đã được làm sẵn trước ngày thi. Trong phòng thi, con người chỉ **chọn**, **đưa dữ liệu** (ảnh, giọng) và **bấm theo hướng dẫn**; Flow tạo hình, script hoàn thiện. Thời gian tiết kiệm được dồn cho **tập tiểu phẩm**, phần ăn điểm trực tiếp trên sân khấu.

### 3.2. Bảy luật giữ nhịp

1. **Chatbot chỉ chạy 1 lượt chính** (GÓI THI, sau 3 câu trả lời), **tối đa 1 lượt `ĐỔI`/`CHỐT`** và **1 lượt SỬA**. Sau 2:00 không tạo lại kịch bản để "tìm ý hay hơn".
2. **Con người quyết định, AI tăng tốc.** Claude đề xuất sẵn khách hàng, lợi ích, CTA trong GÓI THI; đội đồng ý hoặc gõ `ĐỔI`/`CHỐT` trước 2:00.
3. **Có bản nháp an toàn sớm:** bấm Tạo đoạn gốc trong Flow xong (khoảng 2:30) thì chạy `tao-video.bat` ngay: chưa có clip nên script tự dựng từ ảnh, có sẵn 1 file MP4 để nộp nếu Flow hỏng.
4. **Sửa chữ thì sửa thẳng trong `video.json`** rồi chạy lại (30–60 giây). Không quay lại chatbot cho lỗi chính tả.
5. **Chữ trên video do script vẽ bằng font tiếng Việt.** Không để AI tạo ảnh vẽ chữ tiếng Việt.
6. **Flow có mốc bỏ cứng:** 4:30 chưa có đoạn gốc dùng được thì `FLOW BỎ`; 6:15 chưa xong Extend 2 thì tải phần đã có. Không chờ thêm, không tạo lại lần thứ hai. Sửa ảnh bằng Nano Banana (trong Flow) chỉ khi ảnh BTC quá xấu.
7. **Người không ngồi máy không bao giờ ngồi chờ.** Họ soát fact sheet, tập tiểu phẩm và lời Presenter song song.

---

## 4. Công cụ tạo video

### 4.0. Cách mặc định: Claude viết → Flow tạo clip → `scripts/make_video.py` tự hoàn thiện

Con người chỉ đưa **dữ liệu** (ảnh sản phẩm BTC đưa, giọng đọc tự thu) và **bấm Flow theo phần C** của GÓI THI. Flow tạo clip ~22 giây từ ảnh thật (gốc 8 giây + 2 lần Extend, xem `FLOW-VEO-3.1.md`). Chatbot viết chữ dưới dạng JSON (phần H). Script ghép tất cả, không cần thao tác trên timeline.

**Script tự làm những gì:**

- Dựng khung 9:16, 1080×1920, 30 khung hình/giây, MP4 (H.264 + AAC).
- Mỗi cảnh: nền là chính ảnh sản phẩm làm mờ, ảnh thật đặt giữa dạng thẻ bo góc có bóng đổ, phóng to chậm 8%. Hoặc ảnh tràn khung nếu JSON ghi `"fit": "cover"`.
- Vẽ chữ bằng font tiếng Việt: tiêu đề ≤7 từ ở trên, phụ đề (chính là lời đọc) ở dưới, nhãn "#QuảngCáo · Có sử dụng AI" suốt video, end card có nút CTA. Mọi chữ nằm trong vùng an toàn của TikTok.
- **Tự căn thời lượng theo giọng đọc:** nếu thu 1 file cho cả 5 câu, script tự tìm chỗ ngắt nghỉ giữa các câu để chia cảnh; nếu thu 5 file thì mỗi file là 1 cảnh. Script tự cắt khoảng lặng đầu/cuối.
- **Tự giữ ≤20 giây:** lời đọc dài hơn thì tự tăng tốc giọng tối đa 1,35 lần; dài quá mức đó thì báo lỗi để rút lời.
- Trộn nhạc nền (nếu có) ở âm lượng thấp, làm mờ cuối.
- Xuất thêm `poster.png` (khung CTA, làm poster dự phòng) và `storyboard.png` (5 khung hình, in ra làm phao).
- **Theo BRIEF (mục 6.0):** 4 tỉ lệ khung `9:16`, `4:5`, `1:1`, `16:9`; đầu ra `video`, `poster`, `carousel` (mỗi cảnh 1 ảnh PNG); độ dài tối đa tùy chỉnh; cảnh `blur` cho nỗi đau; `say` cho câu đọc khác chữ hiển thị; không có ảnh thì tự làm thẻ chữ tên sản phẩm. Chỉ xuất poster/carousel (không có `video`) thì xong trong khoảng 1–2 giây.
- Chưa có giọng: script tự thử giọng máy theo thứ tự **Gemini TTS** (chỉ khi đã đặt `GEMINI_API_KEY`) → **edge-tts**. Không được thì vẫn ra video có nhạc và phụ đề, kèm cảnh báo.
- **Nền clip Flow liên tục:** `"background": {"video": "veo.mp4", ...}` trong `video.json` → cả video chạy trên 1 clip Flow dài (gốc + Extend), tự tăng tốc tối đa 1,3 lần để vừa giọng đọc/`max_seconds`, cảnh `fit: blur` làm mờ chính clip, tiếng Flow trộn nhỏ dưới giọng đọc. Không thấy `veo.mp4` thì lấy **clip mới nhất trong `anh/`** (tải từ Flow về không cần đổi tên); `anh/` chưa có clip nào thì **tự dựng từ ảnh** bằng chính file JSON đó. `tao-video-anh.bat` (hoặc `--anh`) luôn dựng từ ảnh.
- **Clip lẻ:** cảnh có `"image"` trỏ tới file `.mp4/.mov/.webm` trong `anh/` sẽ chạy clip tràn khung (lặp lại nếu clip ngắn hơn cảnh), chữ đè lên.
- **Tự soát trước khi dựng** (dòng `KIỂM TRA TỰ ĐỘNG`): từ cấm, tiêu đề quá 7 từ, lời đọc quá dài so với `max_seconds`, thiếu nhãn #QuảngCáo, thiếu cảnh CTA. Chỉ cảnh báo, không chặn.
- Tiêu đề và nút CTA tự thu nhỏ chữ (tối đa còn 70%) cho vừa 1 dòng, không đè lên ảnh sản phẩm.

**Thư mục thi** (đặt trên Desktop, đã có mẫu ở `scripts/mau-thi/`):

```
thi/
  video.json   <- dán phần H của GÓI THI (dán cả khối ```json cũng được)
  anh/         <- 1.jpg, 2.jpg, 3.jpg... đúng thứ tự đã gửi chatbot + clip tải từ Flow (tên gì cũng được)
  giong/       <- 1 file giọng cho cả 5 câu (nghỉ ~0,5 giây giữa các câu) HOẶC 5 file 1.m4a ... 5.m4a
  nhac/        <- (tùy chọn) 1 bài nhạc miễn phí bản quyền
```

**Chạy:** kéo thả thư mục `thi` vào `scripts/tao-video.bat` (Windows), hoặc `python make_video.py <thư mục thi>`. Video tự mở khi xong. Kết quả ở `thi/out/`.

**Đã chạy thử trong quá trình viết skill:** cả 3 chế độ (1 file giọng, 5 file giọng, không giọng) đều ra MP4 1080×1920 trong khoảng 30 giây; lời đọc dài 24,8 giây tự được tăng tốc còn 19,9 giây. Chế độ giọng máy (edge-tts) chưa thử được vì môi trường thử chặn mạng, **phải thử trên laptop thi**.

**Cài đặt 1 lần trên laptop thi:** Python 3.10+ (tick "Add to PATH"), rồi `pip install pillow imageio-ffmpeg edge-tts`. Tải font Be Vietnam Pro (Google Fonts) vào `scripts/fonts/`. Không có font này thì script dùng Segoe UI/Arial, vẫn đủ dấu tiếng Việt.

**Hỏi BTC trước:** có được mang và chạy script, template soạn sẵn trên máy không. Nếu không được, dùng đường thủ công CapCut (mục 4.4).

### 4.1. Bộ công cụ theo tầng

| Tầng | Công cụ | Vai trò | Ghi chú tháng 10/2026 |
|---|---|---|---|
| **A. Tạo hình (đường chính)** | **Flow + Veo 3.1 Fast** (gói Google AI Pro) | Clip ~22 giây từ ảnh thật: gốc 8 giây + 2 lần Extend, theo phần C của GÓI THI | ~60–80 credit/video trên 1.000 credit/tháng. Mốc bỏ 4:30. Xem `FLOW-VEO-3.1.md` |
| **A. Hoàn thiện (tự động)** | **`make_video.py`** (Python + ffmpeg, miễn phí, chạy offline) | Ghép giọng, phụ đề, tiêu đề, nhãn, CTA lên clip Flow; không có clip thì dựng từ ảnh (mục 4.0) | 30–60 giây, chạy lại bao nhiêu lần cũng được, không hạn mức |
| A. Dự phòng thủ công | **CapCut desktop, bản Free** | Dựng tay trên timeline khi không chạy được script | **Chỉ dùng tài nguyên không có biểu tượng Pro**. Xem mục 4.3 và 4.4 |
| **B. Chỉnh ảnh (tùy chọn)** | **Nano Banana trong Flow** (không tốn credit Veo), ChatGPT Images 2.0 | Đổi nền **trên ảnh thật** khi ảnh BTC quá xấu (Bước 1 của phần C) | ~1 phút. Dùng ảnh đã sửa làm khung đầu cho Flow; lưu thêm vào `anh/` nếu muốn dùng cho bản từ ảnh |
| **Giọng đọc** | **Thành viên tự thu** → giọng máy do script tự gọi: edge-tts (miễn phí), hoặc Gemini TTS nếu đã đặt `GEMINI_API_KEY` → TTS của Clipchamp/CapCut | Lời đọc tiếng Việt | Tự thu giọng là cách "thật" nhất, hợp trend |
| **Dự phòng đầu ra** | `poster.png` do script xuất; **Canva Pro** | Poster/carousel | Canva Pro có xóa nền và template Pro, dựng sẵn template Mini School trước ngày thi |
| Viết chữ | Claude Pro (Project/Skill), dự phòng ChatGPT Plus | Fact sheet, kịch bản, hướng dẫn Flow, JSON | Không phải nút thắt thời gian. Không dùng app Gemini |
| Nhạc, font | YouTube Audio Library, thư viện nhạc miễn phí của CapCut; font Be Vietnam Pro (Google Fonts) | Âm thanh, chữ | Đều miễn phí |

### 4.2. Không dùng trong 10 phút

| Công cụ | Lý do |
|---|---|
| **Sora** | **Đã đóng**: bản web/app đóng ngày 26/4/2026, API ngừng ngày 24/9/2026 |
| Kling 3.0 (free) | Hàng đợi "30+ phút không hiếm". Cứ 10 lần thì khoảng 2 lần chữ trên nhãn bị méo |
| Hailuo 2.3 (free) | Bị ưu tiên thấp nhất, 30–50% lỗi với prompt phức tạp |
| HeyGen (free) | 3 video/tháng, có watermark, xử lý chậm (có người kể phải chờ tới 2 giờ) |
| InVideo AI (free) | Render 20–30 phút |
| Runway / Pika / Luma (free) | Hết credit hoặc chỉ có ở gói trả phí |
| Avatar AI hoặc deepfake người thật | Ngược trend chân thực, bắt buộc gắn nhãn, dễ vi phạm luật |
| Các công cụ AI tạo video trong CapCut (AI video, Script to video, tạo quảng cáo từ sản phẩm, avatar, nhân bản giọng) | Tính bằng credit. Bản Free có ít lượt và có watermark. Không cần cho quy trình này |
| Template, hiệu ứng, giọng đọc, nhạc **có biểu tượng Pro** trong CapCut | Dùng vào thì bị đòi trả phí hoặc dính watermark khi xuất |
| Magic Video của Canva (tự dựng video từ ảnh) | Danh sách ngôn ngữ hỗ trợ không có tiếng Việt, không khớp giọng đọc theo cảnh, khó kiểm soát độ dài ≤20 giây |
| Tự động hóa Canva qua chatbot (Autofill API) | Chỉ mở cho Canva Enterprise, gói Pro không dùng được |
| Photoroom, PixVerse, ElevenLabs | Không cần nữa vì Flow (Nano Banana, Veo) và ChatGPT Plus đã làm được. Bớt tài khoản thì bớt rủi ro đăng nhập |
| Mua CapCut Pro | Không cần. Quy trình ở mục 4.4 chỉ dùng tính năng miễn phí |

### 4.3. CapCut có phải "edit bằng AI" không, và có mất phí không?

**Dựng video trong CapCut chủ yếu là làm tay trên timeline**: kéo ảnh, cắt thời lượng, gõ chữ, thêm nhạc, thêm hiệu ứng zoom. Phần AI chỉ là vài công cụ đi kèm:

| Tính năng AI trong CapCut | Miễn phí? | Có dùng trong quy trình này? |
|---|---|---|
| **Chuyển văn bản thành giọng nói (TTS)** | **Miễn phí**. Một số giọng có biểu tượng Pro thì phải trả phí | **Có**, chỉ chọn giọng tiếng Việt không có biểu tượng Pro |
| Phụ đề tự động | Miễn phí nhưng **có giới hạn lượt dùng** (các nguồn 2026 nói khác nhau, một nguồn ghi tối đa 10 phút/video, CapCut không công bố rõ) | **Không bắt buộc**. Phụ đề làm bằng chính chữ đã gõ để tạo giọng (mục 4.4, bước 3) |
| Template, hiệu ứng, chuyển cảnh | Nhiều cái miễn phí, cái có biểu tượng Pro thì trả phí | Chỉ dùng loại miễn phí, hoặc tự dựng bằng khung hình chính (keyframe) |
| AI tạo video, Script to video, avatar, nhân bản giọng, tạo quảng cáo từ sản phẩm | Tính credit, bản Free ít lượt và có watermark | **Không dùng** |
| Xuất video | Bản Free xuất được 1080p. Phần lớn nguồn 2026 nói video tự dựng bằng tài nguyên miễn phí không bị watermark, nhưng một nguồn Việt Nam ghi bản Free có watermark mặc định. Dùng tài nguyên Pro thì chắc chắn bị đòi trả phí hoặc dính watermark. 4K chỉ có ở Pro | Xuất 1080p là đủ. **Phải xuất thử để biết chắc** |

Gói Pro năm 2026 khoảng 220–290 nghìn đồng/tháng ở Việt Nam ($19.99/tháng theo giá quốc tế). Quy trình này **không cần Pro**. Phải xuất thử 1 video trước ngày thi trên đúng máy và tài khoản thi để chắc chắn không có watermark.

### 4.4. Đường dự phòng thủ công: dựng CapCut desktop (bản Free), từng bước

Chỉ dùng khi không chạy được script (BTC cấm, máy lỗi). Vẫn tập 1–2 lần để không lúng túng.

Tên menu dưới đây theo giao diện tiếng Việt phổ biến. Bản cập nhật có thể đổi tên hoặc vị trí, nên **tập trên đúng phiên bản sẽ dùng khi thi**.

**A. Làm trước ngày thi: dự án mẫu "MAU_9x16"** (làm 1 lần, mỗi kịch bản PAS/BAB/3 lý do làm 1 bản)

1. Tạo dự án mới, chỉnh **tỷ lệ khung 9:16** ở góc khung xem trước.
2. Track ảnh: đặt 5 ảnh mẫu, thời lượng đúng theo mốc giây của kịch bản ở mục 7 (ví dụ 3s, 4s, 7s, 3s, 3s).
3. Track chữ phụ đề: 5 khối chữ ở khoảng giữa phía dưới (trên vùng 380px cuối), font Be Vietnam Pro đậm, chữ trắng có nền đen mờ hoặc viền đen.
4. Track chữ tiêu đề (≤7 từ) ở phía trên, tránh 120px trên cùng và 10% mép phải.
5. Nhãn cố định "#QuảngCáo · Có sử dụng AI": chữ nhỏ, chạy suốt video.
6. End card 3 giây cuối: khối màu tương phản cho CTA, chừa chỗ ảnh sản phẩm.
7. Track nhạc: 1 bài miễn phí (không có biểu tượng Pro), âm lượng thấp (khoảng 15–20%) để không lấn giọng đọc.
8. Hiệu ứng zoom chậm cho mỗi ảnh: đặt **khung hình chính** đầu clip ở tỷ lệ 100% và cuối clip ở 108–110%, hoặc dùng hoạt ảnh "phóng to" loại miễn phí.
9. Thử xuất 1 lần, kiểm tra không có watermark. Lưu dự án, chép thư mục dự án sang USB.

**B. Trong phòng thi (3:30–7:00), chỉ thay nội dung**

1. **Nhân bản** dự án mẫu đúng khung đã chốt. Không sửa trực tiếp dự án gốc.
2. **Thay ảnh:** nhập ảnh thật, ảnh đã sửa bằng Nano Banana trong Flow, hoặc clip Flow, bấm chuột phải vào từng ảnh mẫu, chọn **Thay thế**. Thời lượng và hiệu ứng zoom giữ nguyên.
3. **Một lần gõ ra cả giọng lẫn phụ đề:** dán lời đọc của từng cảnh (mục B trong GÓI THI) vào 5 khối chữ phụ đề. Chọn cả 5 khối, vào thẻ **Chuyển văn bản thành giọng nói** ở bảng bên phải, chọn giọng tiếng Việt miễn phí đã thử trước, bấm tạo. CapCut tạo 5 đoạn audio khớp với 5 khối chữ, nên **không cần phụ đề tự động**.
4. **Sửa tiêu đề** ≤7 từ mỗi cảnh và chữ CTA ở end card.
5. **Căn thời lượng:** kéo đầu/cuối mỗi ảnh khớp với audio. Nếu tổng vượt 20 giây thì tăng tốc audio TTS lên 1,1–1,2 lần hoặc bớt chữ. **Nhìn đồng hồ timeline: tổng ≤20 giây.**
6. **Tự thu giọng (tùy chọn):** nếu đội muốn giọng thật, dùng nút thu âm của CapCut, đọc theo phụ đề và tắt tiếng track TTS.
7. **Soát:** phát lại toàn bộ, dừng hình ở từng cảnh để so logo và nhãn với sản phẩm thật. Nếu CapCut báo đang dùng tài nguyên Pro thì xóa tài nguyên đó.
8. **Xuất:** 1080p, 30 khung hình/giây, MP4. Lưu ra Desktop, chép sang USB và Drive.

### 4.5. Thang hạ cấp đầu ra

Quyết định ở mốc 5:00 và 7:30:

**Video tự động (script, giọng thật) → video tự động (giọng máy hoặc chỉ nhạc) → video CapCut thủ công → `poster.png` hoặc poster Canva Pro → `storyboard.png` in giấy kèm kịch bản.**

Ở bậc nào cũng phải đủ 4 tiêu chí và phải dùng ít nhất 1 công cụ AI.

### 4.6. Claude Design: kết quả làm thử và cách dùng

**Claude Design** là không gian thiết kế của Anthropic Labs (ra mắt 17/4/2026, research preview): mô tả bằng lời để tạo poster, bài đăng mạng xã hội, slide, prototype; xuất sang Canva, PDF, PPTX, HTML. Đội có Claude Pro nên dùng được.

**Làm thử ngày 7/10/2026** với cùng 1 sản phẩm giả lập (bình lọc dầu OILCARE, thư mục `thu-nghiem/`), cùng kịch bản, đo thời gian thực:

| Bước | Script `make_video.py` | Canvas thiết kế của Claude (cùng loại ấn phẩm Claude Design làm) |
|---|---|---|
| Viết nội dung (GÓI THI) | Dùng chung: khoảng 40 giây trong môi trường thử | Dùng chung |
| Tạo ấn phẩm | **32 giây**: video 9:16 16,8 giây + poster + 5 slide carousel | **52 giây**: 2 artboard (poster TikTok 9:16, bài đăng Facebook 4:5) kể cả tải 2 ảnh lên |
| Đổi sang carousel 4:5 | **~1 giây** (đổi 2 khóa JSON, chạy lại) | Phải nhờ AI làm lại bố cục |
| Có video MP4 + giọng đọc khớp cảnh | **Có** | **Không** (chỉ ấn phẩm tĩnh; xuất MP4 cho hoạt ảnh chưa kiểm chứng) |
| Độ đẹp, kiểu chữ | Bố cục cố định, sạch, đồng nhất | **Đẹp và linh hoạt hơn** (font Be Vietnam Pro, phân cấp chữ, bố cục riêng cho từng khổ) |
| Kiểm soát chữ đúng nhãn | Cao: chữ lấy nguyên văn từ JSON | Trung bình: AI sinh bố cục và có thể diễn đạt lại, phải soát |

**Lưu ý khi đọc số liệu:** thời gian trên đo trong phiên làm việc của Claude Code bằng canvas thiết kế cùng loại, **chưa gồm thời gian người gõ prompt, tải ảnh bằng tay và chờ giao diện claude.ai**. Trên claude.ai thật, mỗi lượt Claude Design dùng model lớn và có thể mất vài phút. Ước lượng thực tế trong phòng thi: **3–6 phút cho 1 poster**, cộng thời gian soát và xuất. Đội phải bấm giờ lại trên tài khoản Pro của mình (mục 14, buổi 2).

**Kết luận và cách dùng:**

1. **Video vẫn làm bằng script.** Claude Design không thay được phần video có giọng đọc ≤20 giây.
2. **Trước ngày thi (nên làm):** dùng Claude Design dựng bộ nhận diện Mini School và 2 template poster (9:16 và 4:5), xuất sang Canva Pro. Lấy 2 mã màu đưa vào `brand_color`/`accent_color` mặc định.
3. **Trong phòng thi (tùy chọn, chạy song song):** ngay khi có GÓI THI (~1:30), mở tab Claude Design, tải ảnh 1, dán prompt mẫu dưới đây. Trong lúc nó chạy, operator làm tiếp script. Nếu đến 6:00 chưa có poster ưng ý thì bỏ, dùng `poster.png`.
4. **Bắt buộc dùng Claude Design khi** BTC chỉ yêu cầu ấn phẩm tĩnh (poster, banner) và muốn đánh giá thiết kế. Khi đó script vẫn chạy với `"outputs": ["poster", "carousel"]` làm bản an toàn.

**Prompt mẫu cho Claude Design** (dán sau khi có GÓI THI; thay phần trong ngoặc bằng phần A/F của GÓI THI):

```
Thiết kế 1 poster quảng cáo [9:16 1080x1920 | 4:5 1080x1350] tiếng Việt cho [tên sản phẩm], dùng ảnh đính kèm làm ảnh sản phẩm chính, không vẽ lại sản phẩm.
Khách hàng: [persona 1 dòng]. Câu gọi khách: "[hook]". Tiêu đề lợi ích ≤10 từ: "[lợi ích chính]".
Đúng 2 gạch đầu dòng, giữ NGUYÊN VĂN: "[thông số 1 từ nhãn]", "[thông số 2 từ nhãn]".
Nút CTA nổi bật: "[CTA]". Góc trên ghi nhỏ "#QuảngCáo · Hình ảnh có sử dụng AI".
Màu nền [brand_color], màu nhấn [accent_color], font Be Vietnam Pro. Không thêm số liệu, giá, đánh giá hay chữ nào khác.
Chữ quan trọng tránh 120px trên cùng và 380px dưới cùng (vùng giao diện TikTok che).
```

### 4.7. Flow (gói Google AI Pro) và công cụ video miễn phí: chọn gì trong 10 phút

| Công cụ | Dùng vào việc gì | Chi phí | Kết luận cho 10 phút |
|---|---|---|---|
| **Flow + Veo 3.1 Fast** (Frames to Video + Extend ×2) | **Đường chính**: clip gốc 8 giây từ ảnh thật + 2 lần Extend (+7 giây/lần) ≈ 22 giây, làm nền cho cả video. Xem **`FLOW-VEO-3.1.md`** | 20 credit/lần tạo, Extend cũng 20 credit → ~60–80 credit/video trên 1.000 credit/tháng của AI Pro | **Dùng**, có mốc bỏ 4:30 và mốc chốt 6:15 |
| **Nano Banana trong Flow** | Đổi nền ảnh thật khi ảnh BTC xấu, làm khung đầu cho Veo | Không tốn credit Veo | Dùng khi ảnh xấu, tối đa 1 lần |
| Veo 3.1 Quality | Chất lượng cao hơn | 100 credit/lần, chậm hơn | **Không dùng** trong 10 phút |
| **App Gemini thông thường** (Gem, Veo trong app, Nano Banana trong app) | — | — | **Không dùng**: không có Extend, hạn mức riêng, thêm 1 tab phải chuyển qua lại. Mọi việc tạo hình làm trong Flow |
| **Veo qua Gemini API** | Tự động hoàn toàn | Tốn phí riêng, không nằm trong AI Pro | **Không dùng** (đội đã chọn Flow) |
| **Clipchamp** (có sẵn trên Windows 11) | Dựng tay: ảnh/clip + TTS + phụ đề | Miễn phí: xuất 1080p **không watermark** | Dự phòng thủ công số 1 khi BTC cấm chạy script |
| **CapCut desktop Free** | Dựng tay (mục 4.4), thêm chữ lên clip Flow | Miễn phí nếu tránh tài nguyên Pro | Dự phòng thủ công số 2 |
| Google Vids | Tạo video từ prompt, giọng AI tiếng Việt | Miễn phí | Không cần nữa khi đã có Flow |
| Kling, Hailuo, HeyGen, InVideo, Runway, Pika, Luma (bản free) | — | — | **Không dùng**: hàng đợi lâu, watermark, hết credit (mục 4.2) |

**Chuỗi ưu tiên cuối cùng:**

1. **Claude → Flow (gốc + Extend ×2) → `tao-video.bat`** với giọng tự thu.
2. Flow lỗi, chậm hoặc hết credit: **video từ ảnh** bằng chính file JSON đó (`tao-video.bat` khi `anh/` chưa có clip, hoặc `tao-video-anh.bat`).
3. BTC không cho chạy script: tải clip Flow → **Clipchamp/CapCut** thêm chữ, nhãn, CTA, giọng theo phần A–B.
4. Mọi đường video hỏng: `poster.png`/carousel của script, hoặc poster Claude Design (mục 4.6).

## 5. Run-sheet 10 phút trên 1 máy tính

Đội chỉ có 1 laptop, nên "song song" nghĩa là **nhiều tab trên cùng máy** cộng với **việc không cần máy**. Hỏi BTC trước xem có được dùng điện thoại để chụp ảnh, quay hoặc phát hotspot không. Nếu không được, chụp bằng webcam hoặc dùng ảnh BTC cung cấp.

| Phút | Operator (ngồi máy) | Fact-checker | Strategist / Diễn viên | Presenter | Đầu ra |
|---|---|---|---|---|---|
| 0:00–0:30 | Chép ảnh BTC vào `thi/anh/` (đặt tên 1.jpg, 2.jpg…), gửi Claude **3 thông tin trong 1 tin nhắn**: ảnh theo đúng thứ tự + yêu cầu đầu ra + lưu ý content (chép nguyên văn lời BTC) | Đọc to nhãn, ghi tay FACT SHEET | Ghi nguyên văn yêu cầu và lưu ý của BTC cho Operator | Quan sát sản phẩm | — |
| 0:30–1:30 | Chờ GÓI THI (1–2 phút). **Phần C hiện ra ngay sau phần khách hàng: bấm Flow Bước 2 luôn**, không chờ hết gói. Đọc to BRIEF và khách hàng đã chọn | So fact sheet của Claude với nhãn thật | So khách hàng, lợi ích, CTA với thẻ WHO–WHEN–PAIN–WIN (mục 6.1) | — | GÓI THI |
| **1:30–2:00** | Cần thì gõ `ĐỔI` hoặc `CHỐT: ...` (1 lần). **CHỐT CỨNG 2:00** | Phủ quyết câu nào không có trên nhãn | Nhận tiểu phẩm đã điền (phần D), chép lên thẻ thoại | Nhận lời mở + lời nối (phần E) | Gói cuối |
| 2:00–2:30 | **Flow Bước 2** (phần C): Frames to Video, tải ảnh khung đầu, dán prompt gốc → Tạo | So từng câu kịch bản và phụ đề với fact sheet | Tập tiểu phẩm (nói nhỏ) | Tập lời mở + lời nối | Đoạn gốc đang tạo |
| 2:30–3:00 | Trong lúc chờ: dán phần H vào `thi/video.json`, kéo thả `thi` vào `tao-video.bat` → **bản nháp an toàn từ ảnh** | Soát chữ trong `video.json` (dấu, tên sản phẩm, con số) | Tập tiểu phẩm (nói nhỏ) | Tập bài nói | Bản nháp MP4 |
| 3:00–4:30 | Flow Bước 3 chọn bản đúng nhãn → **Bước 4 Extend 1**. Người đọc giọng (đề xuất: Người tư vấn) thu **1 file đọc 5 câu**, nghỉ ~0,5 giây giữa các câu, lưu vào `thi/giong/` | Dừng hình soát nhãn đoạn gốc | Tập tiểu phẩm | Tập bài nói | File giọng |
| **4:30** | **Mốc bỏ Flow:** chưa có đoạn gốc dùng được → `FLOW BỎ`, chạy lại `tao-video.bat` với giọng thật | Timekeeper hô | | | |
| 4:30–6:15 | **Bước 5 Extend 2** → **Bước 6** tải cả cảnh vào `thi/anh/` → `tao-video.bat` (giọng thật + clip Flow) → video tự mở. **6:15 là mốc chốt**: Extend 2 chưa xong thì tải phần đã có | | | | Video chính |
| 6:15–7:00 | Lỗi chữ: sửa thẳng trong `video.json` rồi chạy lại (30–60 giây) | **Bước 7 soát clip** (giây 0/7/14/21) + **checklist 60 giây** (mục 11.4) | | | Bản cuối |
| 7:00–7:30 | Chép `out/` sang USB + Drive, mở sẵn video ở chế độ toàn màn hình | — | | | File nộp |
| **7:30–10:00** | **Cả đội tập trọn 2 phút 2 lần** theo mục 9.1: lời mở → chiếu video → lời nối → tiểu phẩm. Timekeeper bấm giờ | | | | Màn diễn |

### 5.1. Phân vai theo số người

| Vai | 3 người | 4 người | 5 người |
|---|---|---|---|
| **Operator** (người duy nhất ngồi máy) | A | A | A |
| **Fact-checker** (có quyền **phủ quyết** mọi tuyên bố) | B | B | B |
| **Strategist** (persona, khung, duyệt kịch bản) | B | C | C |
| **Diễn viên 1** (đóng persona) | C | C | D |
| **Diễn viên 2** (bạn hoặc người qua đường, có thể là người dẫn) | A | B | E |
| **Presenter** (nói phần giải thích) | C | D | E |
| **Timekeeper** | B | B | C |

**Đội Mini School có 5 người: dùng bảng phân vai theo tên ở mục 1.4.** Tiểu phẩm cần 3 diễn viên (Chủ nhà, Bạn khách, Người tư vấn); Operator và Presenter ra đồng thanh ở câu kết.

Nguyên tắc: Operator vẫn có thể là diễn viên vì máy đã xong ở phút thứ 10. Presenter nên là người nói tự tin nhất. Diễn viên 1 nên **cùng độ tuổi hoặc vai trò với persona** để giám khảo nhận ra khách hàng mục tiêu ngay.

---

## 6. Chuẩn hóa đề bài và GÓI THI

### 6.0. Quy tắc chuẩn hóa đề bài (BRIEF): áp cho mọi đồ vật, mọi yêu cầu của BTC

Mục tiêu: dù BTC đưa đồ vật gì và yêu cầu gì, đội luôn chạy **cùng một quy trình**, chỉ thay vài giá trị. Chatbot làm việc này ở đầu GÓI THI, từ câu trả lời 2 (đầu ra) và 3 (lưu ý content).

**Bước 1. Phân loại đồ vật** (chọn 1, ghi vào BRIEF):

| Loại | Nhận biết | Cách xử lý |
|---|---|---|
| **A. Sản phẩm có nhãn** | Có bao bì, nhãn, thông số in sẵn | Quy trình chuẩn. Fact sheet đọc từ nhãn |
| **B. Đồ vật không nhãn** | Đồ gia dụng trần, mẫu thử, đồ thủ công | Fact sheet chỉ gồm **điều quan sát được** (màu, chất liệu nhìn thấy, kích thước đo được) và **lời BTC nói**. Không nêu con số không đo được. Lợi ích dựa trên công dụng hiển nhiên |
| **C. Dịch vụ, app, sản phẩm số** | BTC đưa ảnh màn hình, tờ giới thiệu | Ảnh màn hình làm ảnh cảnh. Lợi ích = tính năng thấy trên màn hình. CTA kiểu "Tải app/Đăng ký dùng thử" |
| **D. Đồ vật gắn với dự án ECOllect** | Can 30L, dầu ăn, phễu/bình lọc, cân, mã QR… | Như A hoặc B. Câu cầu nối ECOllect (mục 1.4) được dùng mạnh hơn, nhưng **quảng cáo vẫn cho đồ vật được giao**, không quảng cáo ECOllect |
| **E. Ngành nhạy cảm** | Thực phẩm bảo vệ sức khỏe, mỹ phẩm, thực phẩm, thuốc, đồ cho trẻ em | Thêm luật mục 11.2: khuyến cáo bắt buộc, không "chữa/trị/khỏi", không dùng hình bác sĩ |

**Bước 2. Đọc yêu cầu BTC thành các trường BRIEF.** Trường nào BTC không nói thì dùng **mặc định**:

| Trường | Mặc định | Ví dụ BTC yêu cầu khác → giá trị |
|---|---|---|
| Đầu ra (`outputs`) | `["video", "poster"]` (poster luôn xuất làm **dự phòng**; chỉ nộp đúng thứ BTC yêu cầu) | "làm poster" → `["poster", "carousel"]`; "bài đăng nhiều ảnh" → `["carousel"]`; "video + poster" → giữ mặc định |
| Tỉ lệ (`ratio`) | `9:16` (TikTok/Reels) | Facebook/Instagram feed → `4:5`; Zalo/ô vuông → `1:1`; YouTube/màn hình ngang → `16:9` |
| Độ dài (`max_seconds`) | `20` | "video 30 giây" → `30` và 6–7 cảnh; "15 giây" → `15` và 4 cảnh (biến thể mục 7.4) |
| Số cảnh | 5 | Lời đọc ≈ 2,75 tiếng/giây: **số tiếng tối đa = max_seconds × 2,75** (20 giây → 55 tiếng); mỗi cảnh 3–4 giây |
| Kênh | TikTok | Theo khách hàng (mục 6.1, câu 5) nếu BTC không chỉ định |
| Khách hàng | Claude chọn (mục 6.1) | BTC chỉ định → dùng đúng, không đổi; khi đó phương án DỰ PHÒNG chỉ đổi lợi ích chính và CTA |
| Thông điệp/CTA bắt buộc | Không | **Luật câu bắt buộc:** (a) câu là lời kêu gọi hành động (bình luận, nhắn, đăng ký…) → dùng làm CTA: `cta` + lời đọc cảnh CTA của video + [CALL TO ACTION] của tiểu phẩm. (b) câu khác (khẩu hiệu, thông điệp) → `title` cảnh CTA (≤7 từ thì để nguyên, dài hơn thì để ở `caption`) + câu đầu lời đọc cảnh CTA + câu cuối lời nối của Presenter. **Không** chèn vào câu thoại khác của tiểu phẩm |
| Ngôn ngữ | Tiếng Việt | Tiếng Anh → mọi chữ trên video và lời đọc bằng tiếng Anh; nhãn "#Ad · AI-assisted" |
| Thông tin bắt buộc (logo, slogan, hotline) | Không | Đưa vào `title` cảnh CTA hoặc `cta` |
| Điều cấm thêm | Không | Thêm vào bước tự soát (phần G). Câu thoại nguyên văn của tiểu phẩm chạm vào điều cấm → Claude giữ nguyên, ghi cảnh báo ở phần G để đội tự quyết (vd "cấm nhắc giá": câu "mới thấy nó đáng tiền" là nhận xét, không phải giá, nên giữ) |

**Bước 3. Thứ tự ưu tiên khi mâu thuẫn:** **Luật** (mục 11) > **yêu cầu BTC** > **mặc định của skill** > lời khuyên về trend. Ví dụ: BTC muốn video 60 giây thì làm 60 giây dù skill mặc định 20; BTC muốn dùng chữ "tốt nhất" mà không có tài liệu chứng minh thì vẫn không dùng, và nói lý do khi thuyết trình.

**Bước 4. Xử lý các tình huống ảnh** (ghi vào `image`/`fit` của JSON):

| Tình huống | Xử lý |
|---|---|
| Chỉ có 1 ảnh | Dùng lại ảnh đó cho mọi cảnh, đổi `fit`: cảnh 1 và 5 `card`, cảnh nỗi đau `blur`, cảnh bằng chứng `card` |
| Không có ảnh | Để trống `anh/`, điền `product_name`: script tự làm thẻ chữ trên nền màu thương hiệu. Báo BTC/giám khảo là chưa có ảnh |
| Ảnh xấu, nền lộn xộn | Mặc định `card` (nền tự làm mờ) là đủ. Chỉ khi quá xấu mới chỉnh bằng Nano Banana trong Flow (mục 8.1, Bước 1 của phần C) |
| Có ảnh bối cảnh đẹp | `cover` cho cảnh đó |
| Cảnh nói về nỗi đau, cách làm cũ | `blur`: **không chiếu sản phẩm** khi đang nói về vấn đề, tiêu đề to giữa khung |
| Con số đọc khác cách viết ("304", "1,2 lít") | `caption` viết số, `say` viết cách đọc ("ba lẻ tư", "một phẩy hai lít") |

**Bước 5. Kiểm tra BRIEF:** đội đọc to bảng BRIEF trong 10 giây. Sai trường nào thì gõ `SỬA: BRIEF <trường> = <giá trị>` (ví dụ `SỬA: BRIEF ratio = 4:5`).

### 6.1. Thẻ WHO–WHEN–PAIN–WIN (đội điền tay trong 1 phút)

```
WHO  (ai):        ____ tuổi, ____ (sinh viên ở trọ / dân văn phòng / mẹ bỉm / người tập gym…)
                  Gợi ý: nhìn bao bì, giá, dung tích, hướng dẫn dùng
WHEN (lúc nào):   Khi ______________________ (sáng vội đi học, sau giờ tập, trời nồm…)
PAIN (vấn đề):    Không có sản phẩm thì ______________________
WIN  (lợi ích chính, CHỈ 1): ______________________
Cầu nối:          "[thông số trên nhãn], nghĩa là bạn [lợi ích], để [kết quả]."
CTA (chỉ 1):      ______________________
Khung:            ☐ PAS   ☐ BAB   ☐ FAB/3 lý do
```

**5 câu hỏi để chọn khách hàng:**

1. Ai dùng sản phẩm **thường xuyên nhất**?
2. Ai **khổ nhất** khi không có nó?
3. Ai **có thể quyết định mua ngay** (có tiền, có kênh mua)?
4. Ai đội **hiểu rõ nhất**? Sinh viên và người đi làm trẻ là lợi thế tự nhiên.
5. Họ dùng kênh nào? Gen Z dùng TikTok/Instagram. Phụ huynh và người trung niên dùng Facebook/Zalo.

Chọn **hẹp** thắng chọn **rộng**: "sinh viên ở trọ" mạnh hơn "giới trẻ", "mẹ bỉm có con 1–3 tuổi" mạnh hơn "phụ nữ".

**Chọn khung trong 30 giây:**

- Sản phẩm giải quyết một vấn đề rõ (ô gấp, sạc dự phòng, kem chống nắng) → **PAS**.
- Sản phẩm tạo thay đổi nhìn thấy được (làm đẹp, dọn dẹp) → **BAB**.
- Sản phẩm nhiều thông số (đồ công nghệ, đồ gia dụng) → **FAB / "3 lý do"**.

**Biến tính năng thành lợi ích:** hỏi "Thì sao?" 2 lần. Ví dụ: "Pin 10.000mAh" → thì sao? → "sạc điện thoại được nhiều lần" (chỉ nói con số nếu tính được từ nhãn) → thì sao? → "cả ngày học không lo sập nguồn".

### 6.2. Luồng trong phòng thi: 3 câu hỏi → 1 GÓI THI

1. Người dùng gõ `BẮT ĐẦU` (hoặc bất kỳ) → Claude gửi khối 3 câu hỏi (mục 0.3). Tin đầu đã có ảnh/mô tả thì bỏ qua bước này.
2. Người dùng trả lời 3 câu trong 1 tin nhắn → Claude trả **GÓI THI** (mục 6.3) trong 1 lượt.
3. Đội soát; cần thì `ĐỔI` hoặc `CHỐT: ...` (1 lần, trước 2:00) → Claude trả lại **cả GÓI THI** theo lựa chọn mới.

**Dùng chatbot khác chưa nạp skill** (ví dụ ChatGPT khi Claude hết lượt): dán khối dưới đây kèm ảnh, rồi dán tiếp mục 6.3, mục 9.2 và file `FLOW-VEO-3.1.md`:

```
Bạn là trợ lý quảng cáo của đội Mini School (thi PTIT YES Vòng 2). Làm đúng GÓI THI theo hướng dẫn tôi dán bên dưới.
1. Vật dụng BTC đưa: <ảnh đính kèm / mô tả>
2. Yêu cầu đầu ra: <nguyên văn hoặc "không">
3. Lưu ý content: <nguyên văn hoặc "không">
Chỉ dùng thông tin trên ảnh nhãn và lời BTC. Trả lời NGẮN, đúng thứ tự, không giải thích, không hỏi lại.
```

### 6.3. GÓI THI: định dạng bắt buộc (1 lượt trả lời)

```
GÓI THI. Chỉ dùng ảnh nhãn và lời BTC. Trả lời NGẮN, không giải thích, không hỏi lại. IN THEO THỨ TỰ: 0, 1, 2, C, A, B, D, E, F, G, H (phần C ngay sau phần 2 để Operator bấm Flow sớm). Phần C và H theo file FLOW-VEO-3.1.md, phần D theo mục 9.2.

0. BRIEF CHUẨN HÓA (mục 6.0): loại đồ vật A–E · đầu ra · tỉ lệ · độ dài · số cảnh · kênh · khách hàng/CTA/câu bắt buộc · điều cấm thêm · ngôn ngữ · ngành nhạy cảm. Dòng cuối: "Yêu cầu BTC: <nguyên văn câu 2> | Lưu ý: <nguyên văn câu 3>".
   ẢNH: Ảnh 1, Ảnh 2… theo thứ tự gửi, mỗi ảnh 1 dòng (chụp gì, thấy rõ sản phẩm/nhãn không).

1. FACT SHEET (nguyên văn, đánh số F1, F2…): tên, thương hiệu, nhà sản xuất/xuất xứ · dung tích/khối lượng, thông số · công dụng/hướng dẫn in trên nhãn · chứng nhận, cảnh báo, giá (chỉ khi có in) · ngành nhạy cảm? Lời BTC nói thêm ghi "(BTC nói)". Không suy đoán; chữ không đọc rõ ghi [không rõ].

2. KHÁCH HÀNG ĐÃ CHỌN (BTC chỉ định thì dùng đúng):
   "[Tên giả], [tuổi/nghề], khi [tình huống], muốn [động lực], để [kết quả]" · nỗi đau cụ thể · cách làm cũ và hậu quả · lợi ích chính "[thông số Fx], nghĩa là bạn [lợi ích]" · khung (PAS/BAB/3 lý do) · CTA · kênh · 1 dòng lý do chọn.
   DỰ PHÒNG (1 dòng, đội gõ ĐỔI để dùng): khách hàng khác + lợi ích + CTA (khách hàng do BTC chỉ định thì giữ khách hàng, đổi lợi ích + CTA).

A. KỊCH BẢN VIDEO theo BRIEF (mặc định 9:16, 18–20 giây, không vượt max_seconds)
Bảng: Giây | Hình (đoạn Flow nào / ảnh nào) | Lời đọc | Chữ trên màn hình (≤7 từ).
Theo khung (mục 7). Giây 0–3 phải có sản phẩm thật + gọi tên khách hàng hoặc nỗi đau. Giọng tự nhiên kiểu review thật (UGC). Cảnh cuối có CTA nói + chữ và dòng "#QuảngCáo · Có sử dụng AI".

B. LỜI ĐỌC: chia đúng theo số cảnh (mặc định 5 đoạn), TỔNG ≤ max_seconds × 2,75 tiếng (20 giây → ≤55 tiếng; tính số theo cách đọc), có dấu câu để ngắt nghỉ.

C. GÓI FLOW (FLOW-VEO-3.1.md mục 3): C0 dòng tóm tắt (có 3 keyword), C1 kế hoạch 3 đoạn, C2 hướng dẫn bấm Flow Bước 0–7 kèm prompt tiếng Anh dán sẵn theo công thức 6 dòng (keyword từ bảng 3.1 + bối cảnh khớp nền ảnh + 1 hành động/máy quay/mood + PRODUCT LOCK + âm thanh + luật chữ/người). Bước 1 sửa ảnh ghi "BỎ QUA" nếu ảnh rõ nhãn (nền trơn vẫn là ảnh ổn). CHỐT ẢNH hoặc BRIEF không có video: ghi "Không dùng Flow".

D. TIỂU PHẨM MINI SCHOOL (mục 9.2): trước tiên bảng 13 chỗ trống (Mã | Điền | Lấy từ Fx/khách hàng/BTC), rồi KỊCH BẢN DIỄN: từng câu thoại theo vai (Chủ nhà, Bạn khách, Người tư vấn, Presenter, Cả đội), giữ NGUYÊN VĂN mọi chữ của kịch bản gốc, chỉ thay chỗ trống; chỉ dẫn sân khấu in nghiêng trong ngoặc. Cuối: dòng ĐẠO CỤ (sản phẩm thật + đồ vật của cách làm cũ) và dòng "Ước tính: ~… giây".

E. LỜI PRESENTER (mục 9.1): lời mở 5 giây + lời nối 10 giây, điền sẵn câu.

F. BẢNG ĐỐI CHIẾU: mọi tuyên bố trong A, B, D, E → dòng Fx tương ứng. Tuyên bố nào không có Fx thì sửa hoặc XÓA.

G. TỰ SOÁT: có/không dùng từ cấm (nhất, số 1, duy nhất, tốt nhất, 100%, chữa, trị, khỏi, No.1, best) và điều cấm thêm của BTC; có/không so sánh với thương hiệu khác; có/không cần dòng khuyến cáo bắt buộc (thực phẩm bảo vệ sức khỏe); câu bắt buộc của BTC đã có đủ chưa.

H. VIDEO.JSON cho script hoàn thiện tự động: 1 khối ```json duy nhất, đúng khóa sau, không thêm khóa khác. Các giá trị ratio, max_seconds, outputs, số cảnh lấy từ BRIEF. Có dùng Flow thì giữ khóa "background"; CHỐT ẢNH / FLOW BỎ thì xóa khóa đó:
{"brand_color": "#RRGGBB lấy từ màu chủ đạo của bao bì", "accent_color": "#RRGGBB màu tương phản cho tiêu đề và nút CTA",
 "label": "#QuảngCáo · Có sử dụng AI", "ratio": "9:16", "max_seconds": 20, "outputs": ["video", "poster"],
 "product_name": "tên sản phẩm (dùng khi không có ảnh)",
 "background": {"video": "veo.mp4", "fit": "speed", "audio": "mix", "audio_volume": 0.25},
 "scenes": [ đúng số cảnh theo kịch bản A:
   {"image": <số thứ tự ảnh đã gửi, 1 = ảnh đầu tiên; cảnh 1 phải là ảnh thấy rõ sản phẩm>,
    "fit": "card" (mặc định) | "cover" (ảnh bối cảnh đẹp) | "blur" (cảnh nói về nỗi đau/cách làm cũ: không chiếu sản phẩm; với clip Flow thì làm mờ clip),
    "title": "chữ trên màn hình ≤7 từ",
    "caption": "phụ đề hiện trên màn hình, trùng ý đoạn tương ứng ở phần B",
    "say": "(chỉ khi cách đọc khác cách viết, vd số) câu đọc nguyên văn"},
   ...,
   {"type": "cta", "image": <ảnh sản phẩm rõ nhất>, "title": "lợi ích chính ≤5 từ", "cta": "CTA ≤6 từ", "caption": "lời đọc CTA"} ]}
"fit": "speed" trong "background" nghĩa là tự tăng tốc clip cho vừa max_seconds (giữ nguyên, không đổi).
```

### 6.4. Lệnh phụ

- `ĐỔI`: dùng khách hàng DỰ PHÒNG, trả lại cả GÓI THI. `CHỐT: khách hàng = …; lợi ích chính = …; CTA = …; khung = …`: trả lại cả GÓI THI theo lựa chọn của đội (dùng tối đa 1 lần, trước 2:00).
- `SỬA: <vấn đề>`: Claude chỉ sửa đúng phần được nêu, giữ nguyên các phần khác, trả về phần đã sửa.
- `CỨU: rút 15s`: rút kịch bản về biến thể 15 giây (mục 7.4).
- `CỨU: poster`: trả lại JSON với `"outputs": ["poster", "carousel"]` (script ra poster trong 1–2 giây), kèm nội dung poster cho Claude Design/Canva (mục 4.6, 8.3).
- `FLOW`: chỉ trả lại GÓI FLOW (phần C). `FLOW SỬA: <đoạn lỗi>`: prompt mới cho đúng đoạn đó. `FLOW BỎ`: trả lại phần H không có `background`. `CHỐT ẢNH`: GÓI THI không dùng Flow. Chi tiết ở `FLOW-VEO-3.1.md` (lệnh cũ `CHỐT VEO`, `VEO…` hiểu như trên).
- `SỬA: BRIEF <trường> = <giá trị>` (vd `SỬA: BRIEF ratio = 4:5`): cập nhật BRIEF và trả lại cả khối JSON.
- `CỨU: hết mạng`: Claude không dùng được, chuyển sang kịch bản điền tay ở mục 7 và kho CTA ở mục 7.6.

---

## 7. Bộ kịch bản video ≤20 giây

### 7.1. Luật chung cho mọi kịch bản

- **Tổng lời đọc ≤55 tiếng** cho 20 giây (khoảng 2,8 tiếng/giây, chừa chỗ ngắt nghỉ). Đây là ước lượng [Suy luận], **bấm giờ TTS thật khi luyện tập** để chỉnh.
- Mỗi cảnh ≤20 tiếng lời. Chữ trên màn hình ≤7 từ mỗi cảnh. Phụ đề 3–7 từ mỗi dòng.
- **Sản phẩm thật xuất hiện ngay từ giây 0.** Không mở đầu bằng logo hay lời chào.
- Đặt chữ trong vùng an toàn của khung 1080×1920: tránh khoảng 120px trên cùng, khoảng 380px dưới cùng và 10% mép phải.
- Font đủ dấu tiếng Việt: Be Vietnam Pro, Roboto hoặc Montserrat. Chữ đậm, có khối nền phía sau để giữ tương phản.
- Nhạc nhịp nhanh (TikTok ghi nhận nhạc trên 120 BPM thường có tỷ lệ xem cao hơn), chỉ dùng nhạc trong thư viện thương mại hoặc nhạc miễn phí bản quyền.

### 7.2. Ba kịch bản mẫu (điền vào chỗ trống)

**Kịch bản 1: PAS (Vấn đề → Khuấy động → Giải pháp).** Mặc định, dùng cho sản phẩm giải quyết một vấn đề rõ.

| Giây | Đoạn | Hình | Lời đọc | Chữ trên màn hình |
|---|---|---|---|---|
| 0–3 | HOOK | Ảnh thật sản phẩm, zoom nhanh | "[WHO] ơi, có hay [PAIN] không?" | "[PAIN]?" |
| 3–7 | VẤN ĐỀ | Ảnh bối cảnh persona (AI đổi nền) | "[Tình huống WHEN], mệt thật sự." | 1 từ khóa nỗi đau |
| 7–14 | GIẢI PHÁP | Sản phẩm trong bối cảnh, cận cảnh | "Có [SP]: [thông số], nghĩa là bạn [WIN]." | "[WIN]" |
| 14–17 | BẰNG CHỨNG | Cận nhãn thật | "Ghi rõ trên nhãn: [sự thật Fx]." | "[con số/sự thật]" |
| 17–20 | CTA | End card: sản phẩm + nút | "[CTA]!" | "[CTA]" + "#QuảngCáo · Có sử dụng AI" |

**Kịch bản 2: BAB (Trước → Sau → Cầu nối).** Dùng cho sản phẩm tạo thay đổi nhìn thấy được.

| Giây | Đoạn | Hình | Lời đọc | Chữ trên màn hình |
|---|---|---|---|---|
| 0–3 | HOOK "kết quả trước" | Ảnh "sau" kèm sản phẩm | "Đây là [kết quả] của mình sau khi có [SP]." | "Sau [SP]" |
| 3–7 | TRƯỚC | Ảnh "trước" (bối cảnh lộn xộn hoặc khó chịu) | "Trước đây: [PAIN]." | "Trước" |
| 7–14 | CẦU NỐI | Sản phẩm đang được dùng | "Bí quyết: [thông số], nghĩa là [WIN]." | "[WIN]" |
| 14–17 | BẰNG CHỨNG | Cận nhãn | "[Sự thật Fx] in ngay trên bao bì." | "[sự thật]" |
| 17–20 | CTA | End card | "[CTA]!" | "[CTA]" + nhãn QC/AI |

**Kịch bản 3: "3 lý do" (FAB).** Dùng cho sản phẩm nhiều thông số.

| Giây | Đoạn | Hình | Lời đọc | Chữ trên màn hình |
|---|---|---|---|---|
| 0–3 | HOOK | Sản phẩm + số "3" | "3 lý do [WHO] nên có [SP]." | "3 lý do" |
| 3–8 | LÝ DO 1 (lợi ích chính) | Cận tính năng 1 | "Một: [F1], nên [WIN]." | "[WIN]" |
| 8–12 | LÝ DO 2 | Cận tính năng 2 | "Hai: [F2], nên [lợi ích 2]." | "[lợi ích 2]" |
| 12–16 | LÝ DO 3 | Cận nhãn | "Ba: [F3]." | "[sự thật]" |
| 16–20 | CTA | End card | "[CTA]!" | "[CTA]" + nhãn QC/AI |

Lưu ý với "3 lý do": lý do 1 **luôn là lợi ích chính**. Lý do 2 và 3 chỉ đóng vai trò bằng chứng phụ. Như vậy video vẫn giữ đúng 1 thông điệp.

### 7.3. Lớp "review thật"

Áp lên cả 3 kịch bản:

- Nói ngôi thứ nhất ("mình"), nói thẳng với người xem ("bạn").
- Có thể thêm 1 câu "phù hợp với ai / không dành cho ai" để tăng độ tin cậy mà không cần bịa nhược điểm.
- Nếu được, một thành viên tự thu giọng thay cho TTS.

### 7.4. Biến thể 15 giây (dùng lệnh `CỨU: rút 15s`)

Hook 0–2 → Vấn đề 2–5 → Sản phẩm + lợi ích 5–12 → CTA 12–15. Lời đọc ≤40 tiếng.

### 7.5. Kho hook

- Câu hỏi nỗi đau: "Bạn có hay quên mang ô?"
- Phủ định gây tò mò: "Đừng mua [loại SP] nếu chưa xem cái này."
- Kết quả trước: "Đây là bàn học của mình sau 30 giây."
- Gọi tên khách: "Sinh viên ở trọ nhất định phải xem."
- Phá bức tường thứ 4 (nói thẳng với người xem): theo TikTok, cứ 3 quảng cáo có tỷ lệ xem cao nhất thì có 1 cái dùng cách này.

### 7.6. Kho CTA tiếng Việt

Một CTA tốt cần: cụ thể, ngôi thứ nhất, ít ma sát, có lý do để làm ngay. Nên kết hợp với kênh chat hoặc bình luận vì người Việt thích hỏi trước khi mua.

- "Bình luận 'MUỐN', tụi mình gửi link ngay!"
- "Bấm giỏ hàng, giữ 1 [SP] cho mình!"
- "Nhắn '[TỪ KHÓA]' để nhận tư vấn trong 1 phút"
- "Nhắn Zalo để được tư vấn miễn phí"
- "Lưu video lại để mua khi cần!"
- "Tag ngay đứa bạn cần cái này"
- "Ghé cửa hàng gần nhất để thử ngay!"
- **Chỉ dùng khi BTC có thông tin thật:** "Freeship nội thành", "Ưu đãi chỉ hôm nay", "Chỉ còn [số] suất".

| CTA yếu | CTA mạnh | Vì sao |
|---|---|---|
| "Liên hệ ngay" | "Nhắn 'BÌNH', nhận bảng màu trong 1 phút" | Có hành động cụ thể, phần thưởng và thời gian |
| "Mua ngay!!!" | "Giữ 1 bình cho mình!" | Ngôi thứ nhất |
| "Sản phẩm tốt nhất, mua ngay" | "Xem nhãn thật, rồi quyết định" | Bỏ từ "nhất" vi phạm luật |

### 7.7. Ví dụ đã điền (sản phẩm giả định, chỉ để minh họa)

Giả sử nhãn ghi: "Bình giữ nhiệt 500ml, thép không gỉ 304, giữ nóng 12 giờ". **Trong phòng thi, mọi con số phải lấy từ nhãn thật.**
Persona: Linh, 20 tuổi, sinh viên ở trọ, học từ 8h đến 17h, tiếc tiền mua đồ uống mỗi ngày. Khung PAS. CTA: "Bình luận 'NÓNG' để nhận link".

| Giây | Hình | Lời đọc | Chữ |
|---|---|---|---|
| 0–3 | Bình thật trên bàn học, zoom | "Sinh viên ơi, trà sáng nguội ngắt lúc mười giờ?" | "Trà nguội lúc 10h?" |
| 3–7 | Nền giảng đường (AI đổi nền) | "Cả buổi học mất hứng luôn." | "Mất hứng" |
| 7–14 | Cận bình, tay mở nắp | "Bình này giữ nóng mười hai giờ, chiều tan học vẫn ấm." | "Ấm đến chiều" |
| 14–17 | Cận nhãn | "Ghi rõ trên nhãn: thép không gỉ ba lẻ tư." | "Inox 304 · 500ml" |
| 17–20 | End card | "Bình luận 'NÓNG' để nhận link!" | "Bình luận 'NÓNG'" + "#QuảngCáo · Có sử dụng AI" |

Tổng lời đọc khoảng 44 tiếng, dưới giới hạn 55.

---

## 8. Prompt cho công cụ ảnh, video và poster

### 8.1. Chỉnh ảnh thật (Nano Banana trong Flow / ChatGPT Images; đính kèm ảnh sản phẩm)

```
Use the attached product photo. Keep the product, logo, colors, shape and label text exactly unchanged.
Only replace the background with: [persona context, e.g. a tidy student dorm desk in soft morning light].
Natural realistic lighting, product in sharp focus, empty space at the top for text.
No text, no letters, no captions, no extra objects on the product. Vertical 9:16.
```

### 8.2. Prompt Flow rút gọn (chỉ dùng khi chatbot không đọc được `FLOW-VEO-3.1.md`)

Công thức (theo tài liệu "150+ Google Flow Keywords"): **ảnh sản phẩm + 1 keyword + bối cảnh/ánh sáng/máy quay/mood + câu khóa sản phẩm**. Đoạn gốc dùng Frames to Video (ảnh thật làm khung đầu), rồi 2 lần Extend. Cùng 1 câu `[SET]` (khớp nền ảnh) ở cả 3 prompt. Keyword mặc định: UGC problem solution → POV product demo → hero campaign shot.

```
LOCK = "PRODUCT LOCK: the first frame is the single source of truth for the product. Preserve the exact product design, packaging, logo, shape, color and label text. Do not redesign, replace, duplicate or add features to the product. No readable text except what is printed on the product. Hands only, no faces, no dialogue, no voice-over, no music."
1) UGC problem solution of the exact product from the first frame, vertical 9:16, 8 seconds. [SET]. [ONE ACTION]; product completely still, label facing camera. Camera: slow push-in. Mood: warm everyday realism. + LOCK
2) Continue seamlessly: POV product demo of the same exact product. [SET]. [ONE ACTION showing the main benefit, hands only]. Camera: smooth tracking shot. + LOCK
3) Continue seamlessly: hero campaign shot of the same exact product. [SET]. Hands leave the frame; clean centered hero shot, label facing camera, empty space above and below. Do not generate a new version of the product for the final frame. + LOCK
```

**Kiểm tra bắt buộc:** dừng video ở vài khung hình, so logo và chữ trên nhãn với ảnh gốc. Không có thiết lập nào giữ nhãn nguyên vẹn suốt chuyển động. Méo một chút cũng phải bỏ clip, vì tiêu chí "thông tin chính xác" quan trọng hơn hiệu ứng. Đoạn gốc méo thì `FLOW BỎ`: video từ ảnh thật vẫn đủ 4 tiêu chí.

### 8.3. Poster / carousel dự phòng (Canva)

Template điền vào chỗ trống:

```
[GỌI TÊN KHÁCH / NỖI ĐAU]   "Sinh viên ở trọ, pin cạn giữa buổi?"
[TIÊU ĐỀ LỢI ÍCH ≤7 TỪ]     "Cả ngày học, không lo sập nguồn"
[ẢNH SẢN PHẨM THẬT TRONG BỐI CẢNH KHÁCH HÀNG] (chiếm 40–60% khung)
• [Tính năng → lợi ích 1]
• [Tính năng → lợi ích 2]
• [Bằng chứng / thông số in trên nhãn]
[NÚT CTA, màu tương phản]    "Nhắn 'PIN', nhận tư vấn trong 1 phút"
[Logo/kênh]  [Khuyến cáo bắt buộc nếu là TPBVSK]  "Hình ảnh có sử dụng AI · #QuảngCáo"
```

- Phân cấp thị giác theo thứ tự: ảnh → tiêu đề → gạch đầu dòng → CTA → logo. Tối đa 3 màu, lấy màu từ bao bì. Tổng chữ khoảng 20–30 từ.
- Kích thước: 9:16 (1080×1920) cho TikTok/Reels, 4:5 (1080×1350) cho Facebook/Instagram, 1:1 hoặc 4:5 cho Zalo.
- Carousel: mỗi cảnh của kịch bản thành 1 slide (2–35 ảnh, có nhạc).
- Tiêu đề chấm theo **4U** (Hữu ích, Cấp bách, Độc đáo, Siêu cụ thể), mỗi chữ U thang 1–4, chọn tiêu đề đạt ít nhất 3 chữ U.
- Thử thu nhỏ poster bằng màn hình điện thoại: tiêu đề vẫn đọc được là đạt.

---

## 9. Hai phút trình bày có tiểu phẩm

### 9.1. Dòng thời gian 2:00

Kịch bản tiểu phẩm của đội được giữ **nguyên văn** (mục 9.2), dài khoảng 75–85 giây khi diễn nhanh. Vì vậy video chiếu **trước**, tiểu phẩm diễn liền một mạch và kết bằng slogan:

| Thời gian | Phần | Ai | Nội dung |
|---|---|---|---|
| 0:00–0:03 | **Lời mở** | Presenter | "Mời ban giám khảo xem quảng cáo [TÊN SẢN PHẨM] của Mini School." |
| 0:03–0:23 | **Chiếu video (≤20 giây)** | Operator bấm phát | Cả đội đứng sẵn vị trí tiểu phẩm, quay về màn chiếu. **Không ai nói đè** |
| 0:23–0:33 | **Lời nối: AI và kiểm chứng** | Presenter (giơ fact sheet) | "AI đọc nhãn, viết kịch bản và tạo chuyển động từ ảnh thật; con người chọn khách hàng và đối chiếu từng câu với nhãn. Video có nhãn #QuảngCáo, có sử dụng AI. Còn đây là câu chuyện của khách hàng ấy." |
| 0:33–1:55 | **Tiểu phẩm Mini School** (nguyên văn, đã điền) | Chủ nhà, Bạn khách, Người tư vấn, rồi cả đội | Mục 9.2. Kết bằng cả đội đồng thanh slogan |
| 1:55–2:00 | **Cảm ơn** | Cả đội cúi chào | "Xin cảm ơn ban giám khảo." |

- Tiểu phẩm đã tự nói đủ 4 tiêu chí: khách hàng ([PHÂN KHÚC KHÁCH HÀNG], [TÌNH HUỐNG CỤ THỂ]), lợi ích ([LỢI ÍCH CỤ THỂ 1] = lợi ích chính của video), CTA ([CALL TO ACTION] = CTA của video), thông tin chính xác (lời nối + bảng đối chiếu). Kênh đăng và cách đo hiệu quả để dành cho Q&A (mục 9.3).
- **Quá giờ khi tập:** nói nhanh hơn ở phần thoại đầu trước; vẫn quá thì rút lời nối còn 1 câu "AI viết nháp, con người kiểm chứng từng câu với nhãn". **Không bao giờ bỏ hẳn phần kiểm chứng**, vì phần này ăn điểm tiêu chí 4. Chỉ đội (không phải Claude) được quyết định cắt câu thoại.
- **BTC cho thời gian khác 2 phút:** giữ thứ tự, kéo dài/rút lời nối của Presenter.
- Presenter (Phạm Tài Thu) nói lời mở, lời nối, rồi vào vị trí tiểu phẩm để cuối cùng nói "Vì chúng tôi là Mini School!". Câu bắt buộc không phải CTA của BTC là câu cuối của lời nối.

### 9.2. Tiểu phẩm chính thức của Mini School (nguyên văn, Claude điền chỗ trống)

**Kịch bản gốc của đội (giữ nguyên từng chữ, Claude chỉ thay 13 chỗ trống):**

> Một người bạn đến chơi nhà, vừa bước vào đã nhìn thấy chủ nhà đang loay hoay sử dụng [TÊN SẢN PHẨM]. Bạn khách tò mò hỏi: "Ơ, nhà ông dùng cái này à? Có thật sự cần thiết không?" Chủ nhà đáp: "Tôi cũng nghĩ là không cần, nhưng từ lúc gặp [PAIN POINT CỤ THỂ] mới thấy có những thứ tưởng không quan trọng lại ảnh hưởng đến việc sử dụng hàng ngày." Người bạn cười: "Thế trước đây ông xử lý kiểu gì?" Chủ nhà chỉ vào cách làm cũ và nói: "Thì tôi vẫn [CÁCH LÀM CŨ], nhưng vừa mất thời gian, vừa [BẤT TIỆN/HẬU QUẢ]." Đúng lúc đó, một thành viên khác trong nhóm bước vào, nhìn sản phẩm rồi hỏi: "Thế ông đã dùng đúng cách chưa?" Chủ nhà: "Dùng thì dùng rồi, nhưng tôi chọn vì thấy nó tiện thôi." Người này lập tức cầm [TÊN SẢN PHẨM] lên và nói: "Nếu chỉ biết nó tiện thì chưa đủ. Cái đáng nói là nó được thiết kế để giải quyết đúng [PAIN POINT]." Sau đó nhân vật trực tiếp thao tác với sản phẩm và vừa làm vừa giải thích: "Đây là [TÍNH NĂNG/CƠ CHẾ CHÍNH]. Nó giúp [LỢI ÍCH CỤ THỂ 1], đồng thời [LỢI ÍCH CỤ THỂ 2]. Vì vậy, với những người [PHÂN KHÚC KHÁCH HÀNG], đây mới là điểm đáng cân nhắc." Người bạn lúc đầu còn nghi ngờ, trực tiếp thử sản phẩm và bất ngờ: "Ơ, thế này thì khác hẳn cách tôi đang làm." Chủ nhà cười: "Tôi cũng từng nghĩ mua về cho có, đến lúc dùng đúng nhu cầu mới thấy nó đáng tiền." Nhân vật tư vấn tiếp lời, hướng thẳng vào camera: "Nhưng [TÊN SẢN PHẨM] không phải dành cho tất cả mọi người. Nếu bạn không gặp [PAIN POINT], bạn có thể chưa cần đến nó. Còn nếu bạn đang [TÌNH HUỐNG CỤ THỂ] và muốn [NHU CẦU/KẾT QUẢ], thì đây là sản phẩm bạn nên tìm hiểu." Người bạn lập tức hỏi: "Thế mua ở đâu?" Nhân vật chỉ vào sản phẩm: "[CALL TO ACTION – liên hệ/đăng ký trải nghiệm/tìm hiểu sản phẩm]." Chủ nhà nhìn cả nhóm rồi hỏi: "Khoan, sao tự nhiên mọi người vào nhà tôi rồi tư vấn như chuyên gia thế?" Cả nhóm nhìn nhau vài giây, rồi một người quay thẳng về camera: "Vì chúng tôi là Mini School!" Cả nhóm đồng thanh: "Mini School – [SLOGAN]."

**Vai cố định** (mục 1.4): **Chủ nhà** = Doãn Thanh Phương · **Bạn khách** (người bạn) = Thái Thùy Trang · **Người tư vấn** (thành viên khác bước vào) = Trần Mai Trang · **Người quay về camera nói "Vì chúng tôi là Mini School!"** = Phạm Tài Thu · Phạm Gia Khánh (Operator) bước lên ở câu đồng thanh. "Quay về camera" trên sân khấu nghĩa là **nhìn thẳng xuống giám khảo**.

**Luật điền 13 chỗ trống** (Claude bắt buộc theo; mỗi chỗ phải **đọc trơn trong đúng câu của nó**):

| Mã | Câu chứa nó | Điền gì | Lấy từ | Giới hạn |
|---|---|---|---|---|
| [TÊN SẢN PHẨM] | "…loay hoay sử dụng ___", "cầm ___ lên", "Nhưng ___ không phải dành cho tất cả" | Tên gọi ngắn khi nói: loại sản phẩm + tên/thương hiệu nếu đọc được ("bình lọc dầu OILCARE"). Không có tên → loại sản phẩm + "này" | F1 | ≤6 tiếng |
| [PAIN POINT CỤ THỂ] | "từ lúc gặp ___ mới thấy…" | Một cảnh đời thường **có thời điểm hoặc địa điểm** của khách hàng đã chọn ("cảnh dầu thừa sau ca chiên trưa không có chỗ để") | Khách hàng: nỗi đau | ≤12 tiếng |
| [CÁCH LÀM CŨ] | "Thì tôi vẫn ___" | Động từ + đồ vật **có thể làm đạo cụ** trên sân khấu ("đổ dầu thừa ra chậu hở") | Khách hàng: cách làm cũ | ≤8 tiếng |
| [BẤT TIỆN/HẬU QUẢ] | "vừa mất thời gian, vừa ___" | Hậu quả thật, nhìn thấy được. Không dọa sức khỏe, không chê thương hiệu khác | Khách hàng: hậu quả | ≤8 tiếng |
| [PAIN POINT] | "giải quyết đúng ___", "Nếu bạn không gặp ___" | Bản rút gọn của [PAIN POINT CỤ THỂ], đọc được sau cả "đúng" và "không gặp" ("chuyện cất dầu thừa") | Như trên | ≤6 tiếng |
| [TÍNH NĂNG/CƠ CHẾ CHÍNH] | "Đây là ___." | Thông số/tính năng **in trên nhãn**, giữ nguyên ý, viết theo cách đọc ("lưới lọc inox ba lẻ tư hai lớp"). Đồ vật không nhãn (loại B): điều nhìn thấy được | Fx | ≤12 tiếng |
| [LỢI ÍCH CỤ THỂ 1] | "Nó giúp ___" | **Lợi ích chính của video**, cùng ý với tiêu đề cảnh CTA | Fx (cột F) | ≤8 tiếng |
| [LỢI ÍCH CỤ THỂ 2] | "đồng thời ___." | Lợi ích từ **một Fx khác**. Nhãn chỉ có 1 thông số → lợi ích hiển nhiên nhìn thấy được trên sản phẩm. Không bịa | Fx khác | ≤8 tiếng |
| [PHÂN KHÚC KHÁCH HÀNG] | "với những người ___" | Khách hàng đã chọn (BTC chỉ định thì dùng nguyên văn), bắt đầu bằng danh từ/động từ chỉ người ("chiên rán mỗi ngày") | Khách hàng | ≤8 tiếng |
| [TÌNH HUỐNG CỤ THỂ] | "Còn nếu bạn đang ___" | Thời điểm/tình huống của khách hàng (WHEN), khác chữ với [PHÂN KHÚC] | Khách hàng: khi… | ≤8 tiếng |
| [NHU CẦU/KẾT QUẢ] | "và muốn ___" | Kết quả khách hàng muốn (WIN), trùng ý [LỢI ÍCH CỤ THỂ 1] | Khách hàng: để… | ≤8 tiếng |
| [CALL TO ACTION] | "[CALL TO ACTION]." | **Nguyên văn lời đọc CTA của video** (cảnh cuối phần B). BTC có CTA bắt buộc thì dùng nguyên văn của BTC | Phần B, câu 3 | ≤14 tiếng |
| [SLOGAN] | "Mini School – ___." | **Cố định:** "Hiểu đúng nhu cầu, nói đúng sự thật" | Mục 1.4 | Không đổi |

**Luật "đúng thực tế dự án"** (đội Mini School, dự án ECOllect, mục 1.4):

- Khách hàng và kênh CTA theo kinh nghiệm ECOllect: khách trung niên, chủ quán, người nội trợ → CTA "Nhắn Zalo '[TỪ KHÓA]'"; sinh viên, Gen Z → "Bình luận '[TỪ KHÓA]'" trên TikTok.
- Đồ vật gắn với bếp, dầu ăn, thu gom, phân loại (loại D) → ưu tiên khách hàng là **chủ quán ăn nhỏ/người nội trợ**, tình huống dùng gắn với việc gom dầu đã qua sử dụng gọn gàng (đúng bối cảnh ECOllect). Vẫn chỉ quảng cáo **đồ vật BTC đưa**, không nhắc tên ECOllect trong tiểu phẩm.
- "Mini School" và slogan giữ nguyên. Câu bắt buộc của BTC không phải CTA thì đưa vào lời nối của Presenter (mục 9.1), không chèn thêm câu vào kịch bản.
- Xưng hô "ông/tôi" và bối cảnh "nhà" giữ như kịch bản gốc; chỉ đội được đổi khi tập.

**Luật nội dung:**

- Mọi chỗ trống phải truy được về Fx hoặc phần khách hàng đã chọn; ghi nguồn vào cột "Lấy từ" của bảng ở phần D và vào bảng đối chiếu phần F.
- Câu "nó được thiết kế để giải quyết đúng [PAIN POINT]" chỉ đúng khi [TÍNH NĂNG/CƠ CHẾ CHÍNH] trực tiếp xử lý [PAIN POINT]: chọn [PAIN POINT] theo tính năng, không chọn nỗi đau mà nhãn không chứng minh được.
- Câu "mới thấy nó đáng tiền" giữ nguyên, **không thêm giá** nếu BTC không cho giá.
- Không bịa công dụng, giá, lời khen của "khách hàng thật". Không đóng giả người nổi tiếng hay bác sĩ.
- Đạo cụ: chính sản phẩm thật (cho "loay hoay sử dụng", "cầm lên", "thao tác", "thử"), đồ vật của [CÁCH LÀM CŨ], điện thoại (nếu CTA là nhắn tin/bình luận).
- **Video lỗi:** bỏ chiếu video, Presenter nói lời nối, tiểu phẩm diễn như cũ (câu thoại của Người tư vấn đã nói đủ tính năng và lợi ích).

**Ví dụ đã điền** (sản phẩm giả lập OILCARE trong `scripts/mau-thi/`; khách hàng: chủ quán cơm nhỏ, CTA Zalo):

| Mã | Điền |
|---|---|
| [TÊN SẢN PHẨM] | bình lọc dầu OILCARE |
| [PAIN POINT CỤ THỂ] | cảnh dầu thừa sau ca chiên trưa không có chỗ để |
| [CÁCH LÀM CŨ] | đổ dầu thừa ra chậu hở |
| [BẤT TIỆN/HẬU QUẢ] | dễ đổ, lại bám bụi |
| [PAIN POINT] | chuyện cất dầu thừa |
| [TÍNH NĂNG/CƠ CHẾ CHÍNH] | lưới lọc inox ba lẻ tư hai lớp, có nắp đậy kín |
| [LỢI ÍCH CỤ THỂ 1] | giữ cặn lại khi rót dầu |
| [LỢI ÍCH CỤ THỂ 2] | cất dầu gọn trong bình một phẩy hai lít |
| [PHÂN KHÚC KHÁCH HÀNG] | chiên rán mỗi ngày ở quán nhỏ |
| [TÌNH HUỐNG CỤ THỂ] | dọn bếp sau mỗi ca chiên |
| [NHU CẦU/KẾT QUẢ] | dầu thừa được cất gọn, kín |
| [CALL TO ACTION] | Nhắn Zalo chữ LỌC để được tư vấn ngay! |
| [SLOGAN] | Hiểu đúng nhu cầu, nói đúng sự thật |

Đoạn diễn mẫu (cách trình bày ở phần D):

> *(Chủ nhà đang loay hoay sử dụng bình lọc dầu OILCARE, chậu dầu hở để cạnh. Bạn khách bước vào.)*
> **Bạn khách:** Ơ, nhà ông dùng cái này à? Có thật sự cần thiết không?
> **Chủ nhà:** Tôi cũng nghĩ là không cần, nhưng từ lúc gặp cảnh dầu thừa sau ca chiên trưa không có chỗ để mới thấy có những thứ tưởng không quan trọng lại ảnh hưởng đến việc sử dụng hàng ngày.
> **Bạn khách** *(cười)*: Thế trước đây ông xử lý kiểu gì?
> **Chủ nhà** *(chỉ vào chậu hở)*: Thì tôi vẫn đổ dầu thừa ra chậu hở, nhưng vừa mất thời gian, vừa dễ đổ, lại bám bụi.
> *(…tiếp tục đúng thứ tự kịch bản gốc đến câu đồng thanh…)*
> **Cả đội:** Mini School – Hiểu đúng nhu cầu, nói đúng sự thật.

### 9.3. Q&A: trả lời 1 câu thẳng, sau đó đưa 1 bằng chứng

| Câu hỏi | Hướng trả lời |
|---|---|
| Sao chọn khách hàng này? | Chỉ vào manh mối trên bao bì (dung tích, giá, hướng dẫn dùng) và 5 câu hỏi chọn khách: tần suất dùng, mức độ khổ, khả năng mua |
| Sao chọn lợi ích này? | Gắn trực tiếp với nỗi đau của persona và có thông số trên nhãn chứng minh |
| Thông tin lấy ở đâu? | Giơ fact sheet và bảng đối chiếu "tuyên bố → dòng nhãn" |
| AI làm gì, người làm gì? | AI đọc nhãn, viết nháp, đổi nền. Người chọn insight, kiểm chứng, gõ chữ, duyệt từng khung hình |
| Có rủi ro pháp lý không? | Không dùng từ tuyệt đối hóa, không so sánh, có #QuảngCáo và nhãn AI |
| Ảnh AI có làm sai sản phẩm không? | Dùng ảnh thật, AI chỉ đổi nền. Đã soát từng khung hình |
| Đo hiệu quả thế nào? | Tỷ lệ xem 3 giây và xem hết, CTR, số bình luận theo từ khóa CTA. So với benchmark CTR quảng cáo TikTok khoảng 0,84% (số liệu toàn cầu, không riêng VN) |
| Triển khai thật thế nào? | Đăng organic trước, video nào thắng thì boost bằng Spark Ads. Làm 3–5 biến thể để thử hook |
| Sao không đu trend nhạc hot? | Trend nhạc mất nhiệt nhanh và phải dùng nhạc được phép cho doanh nghiệp. Xu hướng 2026 là nội dung chân thực |
| Sao chọn TikTok? | GMV TikTok Shop VN tăng 66%, doanh thu từ tìm kiếm tăng 55%. Facebook có khoảng 79 triệu người dùng, Zalo 78,3 triệu, TikTok 76,1 triệu người dùng trưởng thành |

---

## 10. Số liệu để trích khi thuyết trình

| Số liệu | Nguồn |
|---|---|
| 95% người tiêu dùng VN nói nội dung chân thực ảnh hưởng trực tiếp đến quyết định mua | TikTok Shop Summit VN 2026 |
| Hơn 63% video có CTR cao nhất đưa thông điệp hoặc sản phẩm ra trong 3 giây đầu | TikTok for Business |
| Thẻ CTA ở phần kết giúp tăng 45% khả năng nhớ và 19% mức độ yêu thích | Blog "Creative Codes" của TikTok For Business |
| 83% người tiêu dùng từng khám phá sản phẩm mới trên TikTok | Hootsuite, 10/2026 |
| 49% người Việt không mua hàng từ người bán không có đánh giá | Ori Marketing Agency / Milieu 2025 |

Nói rõ đây là **benchmark** hoặc **số liệu khảo sát**, không hứa hẹn kết quả cụ thể với giám khảo.

---

## 11. Luật và kiểm chứng: biến điểm yếu của AI thành điểm cộng

### 11.1. Danh sách từ cấm (dán sẵn vào file note)

**Không dùng:** nhất, số 1, số một, duy nhất, tốt nhất, đỉnh nhất, No.1, best, 100%, chữa, trị, khỏi, "tốt hơn hãng X".

**Không bịa:** giá, khuyến mãi, số lượng đã bán, đánh giá hay bình luận của khách thật, chứng nhận.

**Cách thay thế:**

- Thay tuyệt đối hóa bằng thông số cụ thể: "tốt nhất" → "thép không gỉ 304, nắp chống tràn" (nếu nhãn ghi).
- Thay lời hứa bằng mô tả trải nghiệm: "giảm mụn hoàn toàn" → "kết cấu gel mỏng nhẹ" (nếu nhãn ghi).

### 11.2. Khung pháp lý tóm tắt

| Văn bản | Nội dung cần nhớ |
|---|---|
| Luật Quảng cáo 2012, Điều 8 | Khoản 9: cấm quảng cáo sai hoặc gây nhầm lẫn về chất lượng, giá, công dụng, xuất xứ. Khoản 10: cấm so sánh khi không có tài liệu chứng minh. Khoản 11: cấm "nhất/duy nhất/tốt nhất/số một" khi không có tài liệu hợp pháp chứng minh |
| Luật 75/2025/QH15 sửa đổi Luật Quảng cáo (hiệu lực 01/01/2026) | Nội dung phải trung thực, chính xác. Quảng cáo trên mạng phải có dấu hiệu nhận diện (ví dụ #QuảngCáo), xuất hiện trước và trong khi quảng cáo. Người chuyển tải quảng cáo không được quảng cáo sản phẩm mình chưa rõ nguồn gốc, chất lượng |
| Thông tư 12/2026/TT-BVHTTDL (hiệu lực 05/7/2026) | "Từ ngữ tương tự" gồm cả tiếng nước ngoài ("No.1", "best"). Khi dùng "nhất" phải ghi tên, số hiệu và thời gian của tài liệu chứng minh ngay trên quảng cáo |
| Nghị định 87/2026/NĐ-CP (hiệu lực 15/5/2026) | Phạt cá nhân: dùng "nhất" không chứng minh 10–20 triệu, so sánh không chứng minh 40–60 triệu, quảng cáo sai 80–100 triệu. Tổ chức bị phạt gấp đôi (tối đa 200 triệu). Số liệu lấy từ bản tóm tắt, chưa đối chiếu toàn văn |
| Luật Trí tuệ nhân tạo 134/2025/QH15 | Âm thanh, hình ảnh, video do AI tạo phải có dấu hiệu nhận biết. Đến tháng 10/2026 luật đã có hiệu lực (theo đa số nguồn, nghĩa vụ gắn nhãn áp dụng từ 3/2026; các nguồn lệch nhau về ngày cụ thể) |
| Chính sách TikTok | Gắn nhãn AIGC cho người, cảnh hoặc ảnh sản phẩm AI trông như thật. Cấm deepfake người nổi tiếng. Trong Ads Manager phải bật "This ad contains AI-generated content" |
| Thực phẩm bảo vệ sức khỏe (Nghị định 15/2018) | Bắt buộc có dòng "Thực phẩm này không phải là thuốc và không có tác dụng thay thế thuốc chữa bệnh", chữ rõ, màu tương phản. Không dùng hình ảnh bác sĩ, dược sĩ, nhân viên y tế |

**Câu nói an toàn khi giám khảo hỏi:** "Luật Trí tuệ nhân tạo có hiệu lực từ đầu năm 2026, nghĩa vụ gắn nhãn áp dụng từ tháng 3/2026 theo đa số nguồn." Chưa có nguồn nào khẳng định bài thi sinh viên có bị coi là "hoạt động quảng cáo" theo luật hay không. Đội coi việc gắn nhãn là **thực hành tốt** và là điểm cộng.

### 11.3. Ba rủi ro AI và cách chặn

1. **AI bịa thông tin.** Chặn bằng quy trình 2 bước (Bước 1 trích nhãn, Bước 2 viết chỉ từ fact sheet) cộng với bảng đối chiếu F.
2. **AI làm méo bao bì, logo, chữ.** Dùng ảnh thật, AI chỉ đổi nền, hoặc ghép PNG sản phẩm. Dừng hình để soát từng khung.
3. **AI làm sai dấu tiếng Việt.** Tạo ảnh không có chữ, sau đó gõ chữ tay trong CapCut hoặc Canva. Một thử nghiệm cho thấy 5/11 ảnh Canva AI bị lỗi dấu.

### 11.4. Checklist 60 giây của fact-checker (đọc to từng dòng)

- [ ] Tên sản phẩm và thương hiệu đúng chính tả, đúng dấu
- [ ] Dung tích, khối lượng, thông số khớp nhãn
- [ ] Mọi tuyên bố trong video **và trong tiểu phẩm** đều có dòng Fx tương ứng
- [ ] **Không** có từ cấm, **không** có giá, khuyến mãi hay số liệu tự bịa
- [ ] **Không** so sánh với thương hiệu khác, **không** giả bình luận khách thật, **không** dùng mặt hay giọng người nổi tiếng
- [ ] Persona xuất hiện ở hook. **Đúng 1** lợi ích chính
- [ ] CTA vừa nói vừa hiện chữ, nằm trong vùng an toàn
- [ ] Logo, màu, hình bao bì trong mọi khung hình giống ảnh thật (dừng hình để soát)
- [ ] Có "#QuảngCáo" và "Có sử dụng AI" trên màn hình. Có dòng khuyến cáo nếu là thực phẩm bảo vệ sức khỏe
- [ ] Video có âm thanh và phụ đề, đúng 9:16, **dài ≤20 giây**, nhạc được phép dùng
- [ ] Nhìn 3 giây có biết **sản phẩm là gì** và **dành cho ai** không?

---

## 12. Sự cố và cách xử lý

| Sự cố | Dấu hiệu | Xử lý ngay |
|---|---|---|
| Mạng chập chờn | Trang tải hơn 20 giây | Chuyển hotspot SIM khác nhà mạng (nếu BTC cho phép). Script dựng video chạy offline, chỉ chatbot và giọng máy cần mạng |
| Script báo `[LỖI]` | Dòng `[LỖI]` trong cửa sổ | Đọc dòng lỗi: thiếu `video.json`/ảnh, JSON sai, lời đọc quá dài. Lỗi JSON: dán lại phần H hoặc gõ `SỬA: trả lại JSON hợp lệ`. Vẫn không được: đường CapCut thủ công (mục 4.4) |
| Script chia cảnh lệch so với giọng | Phụ đề đổi trước/sau lời nói | Thu lại thành 5 file 1.m4a…5.m4a (mỗi câu 1 file), chạy lại |
| Claude hết quota hoặc chậm | Báo giới hạn, hoặc chạy quá 60 giây | Dán đúng prompt sang ChatGPT Plus (Project đã nạp skill + `FLOW-VEO-3.1.md`). Cuối cùng là kịch bản điền tay ở mục 7 và prompt Flow rút gọn ở mục 8.2 |
| Clip Flow méo nhãn hoặc sai | Logo, chữ khác ảnh thật | Chọn bản còn lại; đoạn gốc vẫn sai thì `FLOW BỎ` (video từ ảnh); Extend sai thì bỏ đoạn đó, dùng phần đã có |
| Flow đứng ở hàng đợi | Quá mốc 4:30 (gốc) hoặc 6:15 (Extend 2) | Bỏ theo lịch: `FLOW BỎ` hoặc tải phần đã có. Không chờ thêm |
| Flow từ chối tạo | Báo vi phạm chính sách | `FLOW SỬA: bị chặn` (bỏ người, chỉ để tay) |
| Hết credit Flow | Báo không đủ credit | `FLOW BỎ`, đi video từ ảnh |
| Không thu được giọng | Mic lỗi, phòng ồn | Để trống `giong/`: script tự gọi giọng máy (edge-tts, hoặc Gemini TTS nếu đã đặt `GEMINI_API_KEY`). Không có mạng: video vẫn ra với tiếng Flow/nhạc và phụ đề |
| Không xuất được video bằng bất cứ cách nào | — | Nộp bản nháp an toàn từ ảnh đã dựng lúc ~2:45, hoặc `poster.png` |
| Watermark | Logo CapCut hoặc dấu Veo trên clip Flow | Đã xuất thử trước ngày thi. Nếu CapCut báo dùng tài nguyên Pro thì xóa tài nguyên đó rồi xuất lại. Không mua Pro. Dấu Veo của Flow thì giữ nguyên, không che (khớp nhãn "Có sử dụng AI") |
| Bị đăng xuất hoặc đòi OTP | Yêu cầu xác minh | Đăng nhập trước ngày thi, cầm sẵn điện thoại nhận OTP |
| Máy chiếu không phát được | Không có tiếng hoặc hình | File MP4 có trên máy, USB và Drive. Diễn tiếp tiểu phẩm, Presenter nói: "Trong lúc chờ, đây là khung hình chính…" và giơ storyboard in sẵn |

Giám khảo đánh giá cao sự điềm tĩnh. **Tiểu phẩm là "phao cứu sinh"**: video lỗi thì diễn viên vẫn có thể diễn lại nội dung quảng cáo bằng lời trong 20 giây.

---

## 13. Chuẩn bị trước ngày thi

**Hỏi BTC:**

- Sản phẩm được phát dạng vật thật hay chỉ có ảnh/thông tin?
- Có được mang và chạy script, template soạn sẵn trên laptop không? (quyết định dùng đường tự động mục 4.0 hay đường CapCut thủ công mục 4.4)
- Có được dùng Flow (công cụ AI tạo video trên web) không? Mạng phòng thi có vào được labs.google không?
- Có được dùng điện thoại (chụp ảnh, quay, hotspot) không?
- Định dạng và cách nộp bài?
- Có được mang template và prompt soạn sẵn không?
- Máy chiếu có loa không? Tiểu phẩm có được dùng đạo cụ không?

**Laptop thi:**

- [ ] Cài Python 3.10+ (tick "Add to PATH"), chạy `pip install pillow imageio-ffmpeg edge-tts`, chép thư mục `scripts/` ra Desktop, chạy thử `tao-video.bat` với `mau-thi/`
- [ ] Tạo sẵn thư mục `thi/` rỗng (anh/, giong/, nhac/) trên Desktop, bỏ 1 bài nhạc vào `nhac/`. Thử đường thu âm: ghi âm trên laptop rồi lưu vào `giong/`
- [ ] Đăng nhập sẵn Claude Pro, ChatGPT Plus, **Flow (tài khoản Google AI Pro)**, Canva Pro, CapCut desktop và Clipchamp (dự phòng)
- [ ] **Flow:** làm đúng mục 4 của `FLOW-VEO-3.1.md`: tạo project "PTIT YES – THI", đặt Veo 3.1 Fast + 9:16, tập trọn gốc + 2 Extend với ảnh `mau-thi/`, bấm giờ từng bước, ghi tên nút thật lên bản in. Ngày thi còn **≥200 credit**
- [ ] Xóa trống `giong/` của `mau-thi/` rồi chạy thử để nghe giọng máy (edge-tts; Gemini TTS nếu đặt `GEMINI_API_KEY`)
- [ ] Thử 1 lần Clipchamp hoặc CapCut: thêm chữ + giọng lên 1 clip Flow (đường khi BTC cấm script), ghi lại thời gian
- [ ] Dùng Claude Design dựng bộ nhận diện Mini School + 2 template poster (9:16, 4:5), xuất sang Canva Pro (mục 4.6)
- [ ] Tạo Project "PTIT YES Vòng 2" trên Claude và ChatGPT, dán file skill này vào phần hướng dẫn, tải `FLOW-VEO-3.1.md` lên phần Kiến thức. Gõ thử `BẮT ĐẦU`, trả lời 3 câu với 1 sản phẩm, kiểm tra có đủ phần C (hướng dẫn Flow)
- [ ] (Dự phòng) Dựng dự án CapCut mẫu "MAU_9x16" (mục 4.4, phần A), chọn sẵn 1 giọng TTS tiếng Việt miễn phí
- [ ] Không tạo video Flow trong ngày thi trước giờ thi (giữ credit)
- [ ] Tải font Be Vietnam Pro vào `scripts/fonts/`. Tắt cập nhật tự động của hệ điều hành

**Thư mục offline (trên desktop và USB):**

- [ ] Thư mục `scripts/` (make_video.py, tao-video.bat, tao-video-anh.bat, fonts/, mau-thi/) và bản in `FLOW-VEO-3.1.md` mục 3 (Bước 0–7)
- [ ] Template Canva Pro cho poster 1080×1920 và 1080×1350 theo màu Mini School
- [ ] File `prompts.txt` chứa mục 6, mục 8, kho CTA và danh sách từ cấm
- [ ] 3–5 bản nhạc miễn phí bản quyền, nhịp nhanh
- [ ] Bản in: run-sheet, checklist 60 giây, dòng thời gian 2 phút, bảng Q&A, kịch bản tiểu phẩm Mini School nguyên văn có 13 chỗ trống và bảng luật điền (mục 9.2)

**Phần cứng:** 2 SIM data khác nhà mạng, sạc dự phòng, sạc laptop, chuột, tai nghe để nghe TTS.

---

## 14. Kế hoạch luyện tập

| Buổi | Mục tiêu | Cách làm |
|---|---|---|
| 1 | Làm quen công cụ | Mỗi người tự chạy trọn 1 vòng: 3 câu → GÓI THI → Flow → dán JSON → thu giọng → `tao-video.bat`. Ghi thời gian từng bước. **Bấm giờ để biết đọc 55 tiếng mất bao lâu** |
| 2 | Chốt vai, template, model | Chạy 2 vòng 15 phút. So sánh Sonnet 5.5 và Opus 5.5 (effort thấp) về tốc độ và độ chính xác khi đọc nhãn. **Bấm giờ 1 poster bằng Claude Design trên claude.ai.** Chốt 1 model chính |
| 3 | Đạt 10 phút | 3 vòng 10 phút liên tiếp: 1 sản phẩm có vấn đề rõ (PAS), 1 sản phẩm có thay đổi thấy được (BAB), 1 sản phẩm nhiều thông số (3 lý do) |
| 3b | Luyện BRIEF | 5 phút mỗi lượt: 1 người đóng BTC, rút ngẫu nhiên 1 đồ vật (loại A–E) và 1 yêu cầu (poster 4:5, video 30 giây, tiếng Anh, CTA bắt buộc…). Đội chạy 3 câu → GÓI THI → kiểm bảng BRIEF → CHỐT → script. Đạt khi ra đúng định dạng BTC yêu cầu ở lần chạy đầu |
| 4 | Sự cố giả lập | Vòng 10 phút có "tắt mạng" ở phút 4, "Claude hết quota" hoặc "script lỗi" (tập đường CapCut thủ công). Tập hạ cấp đầu ra |
| 5 | Tiểu phẩm + thuyết trình | Mỗi vòng xong thì diễn trọn 2:00 và trả lời Q&A. Đội khác đóng vai giám khảo, chấm theo 4 tiêu chí. Dùng ChatGPT Plus (suy nghĩ sâu) để phân tích video và gợi ý sửa. **Bấm giờ tiểu phẩm: 2 phần cộng lại ≤60 giây** |
| 6 (hôm trước) | Tổng duyệt | 1 vòng trọn vẹn trên **đúng laptop và đúng mạng** sẽ dùng. Kiểm tra lại toàn bộ checklist |

Sản phẩm luyện tập nên đa dạng ngành hàng: đồ gia dụng, đồ điện tử, mẹ và bé, thời trang, làm đẹp. **Tập kỹ mỹ phẩm và thực phẩm**, vì đây là hai nhóm bị luật siết tuyên bố công dụng chặt nhất. Ví dụ đồ có sẵn trong nhà: bình nước, kem đánh răng, sạc dự phòng, mì gói, ô.

---

## 15. Các quyết định khi gộp 2 báo cáo

| Điểm mâu thuẫn | Báo cáo "Trend TikTok" | Báo cáo "Cẩm nang" | Quyết định trong skill |
|---|---|---|---|
| Định dạng mặc định | Video 9:16, 15–20 giây | Poster 4:5 Canva (video chỉ làm khi đã luyện thạo) | **Video 9:16, ≤20 giây** (yêu cầu của đội). Poster/carousel làm dự phòng |
| Độ dài video | 15–20 giây | 10–15 giây | **15–20 giây, giới hạn cứng 20 giây**. Có biến thể 15 giây |
| Số người | 4–5 | 3 | Bảng phân vai cho 3, 4 và 5 người |
| Chốt ý tưởng | Phút 2:00 | Phút 2:30 | **Phút 2:00** (1 lượt GÓI THI + tối đa 1 lượt ĐỔI), để Flow bắt đầu sớm |
| Số lượt gọi AI | 3–5 prompt riêng | 1 prompt copy | **1 lượt chính** (3 câu hỏi → GÓI THI) để giảm số lần chờ |
| Công cụ trả phí | Gợi ý mua CapCut Pro, dùng Photoroom, Canva xóa nền | — | **Chỉ dùng công cụ miễn phí**, cộng các gói đội đã có (Claude Pro, ChatGPT Plus, Google AI Pro cho Flow, Canva Pro) |
| Tiểu phẩm | — | — | **Kịch bản nguyên văn của Mini School** (mục 9.2), Claude chỉ điền 13 chỗ trống theo bảng luật |
| Thuyết trình | Khung 2 phút, không có tiểu phẩm | Cấu trúc 5 nhịp | **Video chiếu trước, lời nối 10 giây, rồi tiểu phẩm liền mạch** (mục 9.1) |
| Cách dựng video | CapCut làm tay | Canva hoặc CapCut làm tay | **Claude viết → Flow tạo clip (gốc + Extend ×2) → script tự hoàn thiện**; video từ ảnh và CapCut chỉ là dự phòng. Không dùng app Gemini thông thường |

---

## 16. Nguồn chính

Kiểm tra lại các nguồn này trong tuần thi.

- TikTok Next 2026: https://ads.tiktok.com/business/library/TikTok_Next_2026_Trend_Report.pdf
- TikTok Creative Best Practices: https://ads.tiktok.com/help/article/creative-best-practices
- 9 creative tips (TikTok for Business): https://ads.tiktok.com/business/en-US/blog/9-creative-tips-to-drive-auction-ad-performance
- TikTok Shop Summit VN 2026: https://newsroom.tiktok.com/tiktok-shop-summit-vietnam-2026?lang=vi-VN
- CafeBiz (22/9/2026): https://cafebiz.vn/bao-cao-moi-nhat-cua-tiktok-khang-dinh-ky-nguyen-chi-tieu-boc-dong-cua-gen-z-dang-khep-lai-trong-nam-2026-176260921164134856.chn
- Google ABCD: https://www.thinkwithgoogle.com/_qs/documents/8472/ABCD_Complete_V7b_HR_1.pdf
- CapCut, video quảng cáo từ ảnh sản phẩm: https://www.capcut.com/resource/create-ai-video-ads-from-product-images
- CapCut, giọng AI tiếng Việt: https://www.capcut.com/vi-vn/resource/create-vietnamese-ai-voice-for-video-dubbing
- Veo 3.1: https://www.usefastlane.ai/models/veo-3-1 · Giá: https://costgoat.com/pricing/google-veo
- Keyword và công thức prompt Flow: tài liệu "150+ Google Flow Keywords for Product Videos" (Mike Like Design, https://linkbio.co/mikelikedesign), đội cung cấp
- Flow: credit https://support.google.com/flow/answer/16526234 · Veo 3.1 trong Flow (Extend, Frames/Ingredients to Video có âm thanh) https://blog.google/innovation-and-ai/products/veo-updates-flow/ · Nano Banana trong Flow https://www.androidauthority.com/google-flow-nano-banana-redesign-3644398 · Video dọc 9:16 https://techcrunch.com/2026/01/13/googles-update-for-veo-3-1-lets-users-create-vertical-videos-through-reference-images
- Sora đóng cửa: https://kaopiz.com/en/articles/sora-shutdown-guide/
- Kling 3.0: https://www.atlascloud.ai/blog/tips/kling-3.0-review-features-pricing-ai-alternatives
- Giữ nguyên sản phẩm trong video AI: https://www.sume.com/blog/keep-product-exact-in-ai-video · https://primores.org/wiki/marketing/ai-product-video-fidelity/
- Nano Banana Pro và chữ Việt: https://vietnamnet.vn/nano-banana-pro-gay-soc-voi-kha-nang-tao-anh-voi-chu-tieng-viet-cuc-chuan-2465113.html
- ChatGPT Images 2.0 và chữ Việt: https://vnexpress.net/chatgpt-cai-thien-tao-chu-viet-tieng-viet-trong-anh-5065463.html
- Luật Quảng cáo hợp nhất: https://luatvietnam.vn/thuong-mai/van-ban-hop-nhat-88-vbhn-vpqh-nam-2025-do-van-phong-quoc-hoi-ban-hanh-hop-nhat-luat-quang-cao-409764-d5.html
- Thông tư 12/2026: https://sovhttdl.thainguyen.gov.vn/tuyen-truyen-pho-bien-giao-duc-phap-luat-chuyen-nganh/tu-ngay-05-7-2026-quang-cao-co-su-dung-cac-tu-ngu-nhat-duy-nhat-tot-nhat-so-mot-phai-co-tai-lieu-hop-phap-chung-minh-274366
- Nghị định 87/2026 (mức phạt): https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/ho-tro-phap-luat/chinh-sach-moi/109893/muc-phat-vi-pham-hanh-vi-cam-trong-hoat-dong-quang-cao-tu-15-05-2026
- Luật 75/2025: https://huynhnamlawfirm.vn/luat-quang-cao-sua-doi-2025-5-diem-moi-doanh-nghiep-va-kols-nhat-dinh-phai-biet/
- Luật Trí tuệ nhân tạo, gắn nhãn: https://media.chinhphu.vn/noi-dung-do-ai-tao-ra-phai-co-dau-hieu-nhan-biet-102260227152118678.htm
- Chính sách AIGC của TikTok: https://www.cinerads.com/blog/tiktok-ai-content-policy
- Kịch bản TikTok tiếng Việt: https://tcc-agency.com/cach-viet-kich-ban-tiktok/
- CTA (HubSpot): https://blog.hubspot.com/marketing/personalized-calls-to-action-convert-better-data
- Benchmark TikTok: https://www.webfx.com/blog/social-media/tiktok-benchmarks/
- Người dùng mạng xã hội VN 2026: https://www.eliteasia.co/top-digital-and-social-media-trends-in-vietnam-in-2026/
- CapCut Free và Pro 2026: https://bigvu.tv/blog/capcut-online-desktop-editor-review/ · https://vidpros.com/capcut-pro-vs-free/ · https://videowizardtools.com/export-capcut-without-pro/ · https://cellphones.com.vn/sforum/capcut-pro
- CapCut TTS miễn phí: https://www.capcut.com/vi-vn/tools/text-to-speech
- Canva xóa nền chỉ có ở Pro: https://www.cutout.pro/remove-background/background-remover-canva
- Các gói Claude 2026 (model, Project, hạn mức): https://penchan.co/en/ai/claude/claude-free-guide/ · https://freeacademy.ai/blog/claude-free-vs-pro-vs-max-comparison-2026
- Claude Design: https://www.tweaktown.com/news/111097/anthropic-launches-claude-design-and-its-trying-to-work-with-canva-not-compete-with-it/index.html · https://www.digitalapplied.com/blog/claude-design-anthropic-labs-ai-native-design-tool

**Lưu ý:** PTIT YES không công bố rubric chi tiết. Phần "giám khảo đánh giá cao" là suy luận từ 4 tiêu chí của đề bài. Các con số trong mục 2 (≤45 giây, quy tắc 60 giây), mục 7 (≤55 tiếng) và bảng tỷ lệ thời gian ở mục 3 là khuyến nghị cần **kiểm chứng bằng bấm giờ khi luyện tập**.
