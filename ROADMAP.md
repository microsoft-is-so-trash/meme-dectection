# ROADMAP – ViMemeRec (Context-Aware Meme Reply Recommendation)

> **Guideline chính cho Claude.** Đầu mỗi phiên: đọc file này, tìm bước đầu tiên còn `[ ]`, làm bước đó, tick `[x]` và ghi một dòng vào mục 10 (Nhật ký).
> Nguồn gốc mọi quy định: `Detail_Final_KHDL.pdf` (gọi tắt **Đề**), `KHDL_Final.pdf` (**Slide**), `Hướng dẫn verify nhãn.pdf` (**HD**), `summary_log.md` (**Log**), `quy_trinh_gan_nhan_va_buoc0.md` (**QT**).
> Cập nhật: 02/12/2026.

---

## 0. Quy tắc làm việc cho Claude

1. **Không làm thay người dùng ở Meme Lab.** Claude không đăng nhập, không nhập mật khẩu, không bấm "Xác nhận". Claude chỉ đọc dữ liệu, gợi ý nhãn, hoặc lưu nháp (`confirm: false`) khi người dùng yêu cầu. (QT §3, §6)
2. **Không bịa số liệu.** Report chỉ ghi kết quả đã thực sự chạy. Mô hình nộp ngày thi phải đúng là mô hình mô tả trong report. (Log)
3. **Mọi file code mở đầu bằng 2–3 dòng chú thích:** file làm gì, input/output là gì, vì sao chọn cách này. Mục đích là để người dùng tự giải thích được khi vấn đáp. (Log, khối 7; Slide 26)
4. **Không dùng hidden ground truth** hay thông tin đánh giá chưa công bố. (Đề §5.3)
5. **Không đổi tên file ảnh meme**, cũng không sửa hay thêm ảnh vào thư viện. (Đề §5.3, §5.4)
6. **Nêu rõ nguồn model và dữ liệu** (tên, link, phần nào đóng băng, phần nào train) trong code và report. (Đề §4.3)
7. **Repo có hook tự commit và push** mỗi lần Write/Edit (`.claude/hooks/auto-commit.sh`). Vì vậy không ghi file chứa secret hay dữ liệu cá nhân vào repo. Dữ liệu thật đặt trong `data/` và phải được thêm vào `.gitignore` trước khi copy vào.
8. Code phải chạy được trên **Kaggle 2×T4** (fp16, không bf16) và có **đường lùi chạy CPU**. (Log)

---

## 1. Tổng quan đề bài (tóm tắt để tra nhanh)

| Mục | Quy định | Nguồn |
|---|---|---|
| Điểm | S = 0,3·Annotation + 0,4·Hidden + 0,3·Oral | Đề §2.3 |
| Annotation | 200 cặp ViMemeShift. Mỗi cặp có 5 bước: Giả thuyết ảnh → Context A → Context B → Meme shift (hệ thống tự suy) → Giải thích | Đề §3, HD |
| Nhãn occurrence | `is_meme`, `target`, `stance`, `function`, `context_requirement`, confidence 1–3, evidence ≥ 15 ký tự, referent_note, other_note (bắt buộc khi chọn `other`), context_note | Đề §3.3 |
| Shift | Hệ thống tự suy: same / different / unclear. any_shift = yes nếu có ít nhất 1 chiều different. Nếu một occurrence bị skip thì cả cặp là skip | Đề §3.4 |
| Dữ liệu GĐ2 | occurrence_id, meme_id (SHA-256), meme_image, reply_text, parent_text/image, root_text/image, thread_depth, ocr_text | Đề §4.1 |
| Test ẩn | 100 context mới (root, parent, ảnh, metadata). Đáp án chắc chắn nằm trong thư viện | Đề §5.1, §6.1 |
| Metric | Recall@20 = Hit@20, lấy trung bình trên 100 context | Đề §6.3 |
| Submission | `submission.zip` chứa `submission.csv`, header `context_id,rank,meme_filename`, đúng 2.000 dòng, rank liên tục 1–20, 20 ảnh khác nhau (kể cả cùng SHA-256 nhưng khác tên), giữ nguyên tên file và đuôi file | Đề §5.4 |
| Ngày thi T | Nộp trên AI Challenge **trong 1 tiếng**, sau đó vấn đáp. Report bản mềm nộp lên QLĐT trước T−7. Bản cứng mang theo ngày thi | Đề §5.5, §7 |
| Report | 6 phần: Introduction · Dataset Understanding · Proposed Method · Experimental Setup · Results and Analysis · Conclusion | Đề §8 |
| Vấn đáp | Hiểu bài toán và dataset · Kiến trúc · Training và ranking · Baseline, kết quả, error analysis · Giải thích code và lựa chọn thiết kế | Slide 26 |

---

## 2. Điểm cần người dùng chốt (tài liệu chưa khớp nhau)

- [ ] **Mã đợt gán nhãn:** Log ghi `#143`, QT ghi `task=132`, HD ghi `task=3`. Cần xác định đợt đang dùng.
- [ ] **Hạn gán nhãn:** Đề và Slide ghi 27/11. Log và QT ghi **19:06 ngày 11/12** (có vẻ đã gia hạn). Roadmap này dùng 11/12.
- [ ] **Hạn report:** T−7 = 14/12, nhưng lịch trong Log ghi "nộp 13/12". Roadmap này đặt mục tiêu 13/12 để có 1 ngày dự phòng.
- [ ] **Hỏi thầy:** (1) ngày cấp data GĐ2; (2) report nộp 14/12 có được ghi kết quả sơ bộ không, hay hạn được lùi lại. (Log)
- [ ] Một số file mà QT nhắc tới không có trong repo: `src/eda.py`, `tools/build_label_excel.py`, `outputs/ViMemeShift_200_nhan_nhap.xlsx`. Cần đẩy lên hoặc để Claude viết lại.
- [ ] Đã đổi mật khẩu Meme Lab chưa? (QT §6)
- [ ] Chốt bảng quy ước nhãn ở QT §4 (parent_author, góp meme theo lời rủ là neutral/humor, …).

---

## 3. Giai đoạn 1 – Annotation & Verification (30%) · 02/12 → 11/12 19:06

### Quy tắc gán nhãn (rút từ Đề §3.3 và HD)
- Đọc theo thứ tự: **ảnh meme → comment cha → bài gốc**. Gán A và B **độc lập**, không dùng context bên kia để suy nhãn.
- **target:** phân biệt người đăng bài (`post_author`) với nội dung của bài (`entity_in_context`). Chỉ dùng `parent_author` khi parent khác root. Phải ghi referent_note bằng 1 câu.
- **stance** là quan hệ với target, không phải cảm xúc bề mặt ("cười", "sốc" không tự động thành một stance nào). Stance phải khớp với target đã chọn.
- **function:** chọn 1 chức năng nổi bật nhất. reaction được ưu tiên hơn humor nếu bỏ yếu tố gây cười đi mà phản ứng vẫn là chính. Có đối tượng bị hạ thấp thì là mockery. Ảnh có chữ không tự động là information. Chọn `other` thì bắt buộc mô tả.
- stance và function có thể khác nhau mà vẫn hợp lý, ví dụ neutral+humor hoặc oppose+information.
- **context_requirement:** chọn phần context tối thiểu. Chỉ dùng `parent_needed` khi có parent thật. Viết 1 câu giải thích vì sao cần phần đó.
- Chỉ dùng `unclear` khi dữ liệu đủ nhưng ý nghĩa chưa rõ. Dùng `skip` khi thiếu dữ liệu thiết yếu, kèm lý do.
- Thứ tự xác nhận: **candidates trước, occurrence sau**. Meme shift sai thì quay lại sửa bước 2/3, không sửa shift trực tiếp.
- Bước 5: viết 1–2 câu giải thích vì sao cùng meme mà A và B giống hoặc khác nhau (xem ví dụ "Gửi tạm cái thứ 3" trong HD).

### Các bước
> Claude làm giai đoạn này **bắt buộc theo [`HUONG_DAN_GIAI_DOAN_1.md`](HUONG_DAN_GIAI_DOAN_1.md)**: chỉ đọc và soạn nháp, không nhập mật khẩu, không xác nhận. Người dùng tự kiểm tra và tự xác nhận.

- [ ] **1.1** Người dùng chốt quy ước (mục 2). Claude cập nhật bảng quy ước trong QT nếu có thay đổi.
- [ ] **1.2** Gán nhãn đủ 200 cặp trước 19:06 11/12. Số cặp mỗi ngày do người dùng quyết định, có thể làm hết trong 1 ngày. Mốc tham khảo ở mục 9 không bắt buộc.
- [ ] **1.3** Ưu tiên review các cặp tô vàng ("Chưa chắc chắn", 159 cặp) và các cặp đặc biệt: **1** (sửa bước 1, Luna nhầm chó thành ngựa), **79** (spam, nên skip), **131** (ảnh chụp lại bài gốc), **32B** (unclear). (QT)
- [ ] **1.4** Viết lại bằng lời của người dùng phần giải thích cặp 51–200 (hiện đang sinh theo mẫu). (QT §4)
- [ ] **1.5** Hằng ngày ghi lại quan sát cho mục *Dataset Understanding* của report vào `notes/annotation_observations.md`: meme đổi function theo context, Luna hay sai ở đâu, tỷ lệ khác Luna. (QT §7)
- [ ] **1.6** Ngày 11/12, trước 19:06: kiểm tra **200/200** cặp đã xác nhận đủ, không còn cặp nào thiếu trường hoặc evidence dưới 15 ký tự.

**Xong khi:** 200/200 cặp đã xác nhận trước hạn. Vai trò của Claude: hỗ trợ đọc và gợi ý nhãn, không xác nhận thay.

---

## 4. Giai đoạn 2a – Dựng pipeline trên data giả · 03/12 → 11/12

Mục tiêu: khi có data thật chỉ cần đổi đường dẫn rồi chạy.

Cấu trúc thư mục dự kiến:
```
src/  data_io.py · metrics.py · validate_submission.py · baselines.py
      encode.py · train_contrastive.py · rank.py · predict.py · eda.py
scripts/  make_fake_data.py
notebooks/  01_encode_offline.ipynb · 02_train.ipynb · 03_exam_day.ipynb
data/ (gitignore)   outputs/ (gitignore cho .npy lớn)   report/
```

- [ ] **2.1** `scripts/make_fake_data.py`: sinh data giả đúng các trường ở Đề §4.1, gồm meme trùng SHA-256 khác tên, thread nhiều occurrence, long-tail popularity, và 100 test context giả.
- [ ] **2.2** `src/data_io.py`: loader tự dò tên cột, tính SHA-256 từ ảnh, ghép root+parent (bỏ phần lặp khi parent trùng root).
- [ ] **2.3** `src/metrics.py`: Recall@20 tính theo SHA-256, kèm **khoảng tin cậy bootstrap** (với 100 context, chênh vài % chưa chắc là thật). (Log)
- [ ] **2.4** `src/validate_submission.py`: kiểm tra header, đúng 2.000 dòng, đủ 100 context × rank 1..20, không trùng SHA-256 trong cùng context, tên file có trong thư viện, context_id khớp danh sách; đóng `submission.zip`. Viết test với các file sai cố ý.
- [ ] **2.5** `src/eda.py`: thống kê long-tail, độ đầy đủ của trường, độ sâu thread, mô phỏng split theo thread. (QT §2)
- [ ] **2.6** `src/baselines.py`: **B1 popularity**, **B2 zero-shot** (embedding pretrained, chưa train), **B3 kNN context** (context mới giống context cũ nào thì vote cho meme của context đó). Đánh giá bằng **GroupKFold theo thread**. (Log)
- [ ] **2.7** `src/encode.py`: context tower và meme tower dùng **Qwen3-VL-Embedding-2B** (fp16). Meme description và OCR lấy từ **Qwen3-VL-4B-Instruct**, chạy 1 lần, lưu `meme_desc.json`. Cache lại `meme_emb.npy` và `ctx_emb.npy`. Có fallback model nhẹ (ví dụ `clip-ViT-B-32-multilingual-v1`) để chạy CPU. (Log)
- [ ] **2.8** `src/train_contrastive.py`: encoder đóng băng, train 2 projection head, InfoNCE với in-batch negatives, **mask các negative trùng SHA-256 với positive**, early stopping theo Recall@20 trên validation.
- [ ] **2.9** `src/rank.py` và `src/predict.py`: điểm = contrastive + w₁·popularity + w₂·kNN; tune w trên validation; khử trùng SHA-256; lấy top-20; ghi CSV rồi gọi `validate_submission`.
- [ ] **2.10** Chạy end-to-end trên data giả: tạo được `submission.zip` hợp lệ, đo thời gian chạy.
- [ ] **2.11** Dựng 3 notebook Kaggle theo quy trình trong Log: (1) encode offline, lưu thành Kaggle Dataset; (2) train chỉ từ file .npy; (3) ngày thi chỉ encode 100 context rồi rank.
- [ ] **2.12** Tạo sẵn **file dự phòng popularity top-20**, cách tạo không phụ thuộc GPU.

**Xong khi:** pipeline chạy end-to-end trên data giả, validator pass, có số đo thời gian.

---

## 5. Giai đoạn 2b – Thực nghiệm trên data thật · khi có data (dự kiến 12–13/12)

- [ ] **3.1** Thêm `data/` vào `.gitignore`, rồi chạy `eda.py` và ghi các số liệu chính vào notes.
- [ ] **3.2** Chia train/val bằng GroupKFold theo thread, cố định seed.
- [ ] **3.3** Chạy B1, B2, B3 và ghi bảng kết quả (Recall@20 kèm CI).
- [ ] **3.4** Encode offline trên Kaggle và lưu dataset cache.
- [ ] **3.5** Train contrastive, sau đó tune trọng số gộp điểm.
- [ ] **3.6** **Ablation:** có và không có contrastive; có và không có ảnh; có và không có popularity; có và không có kNN; có và không có OCR/mô tả. (Log)
- [ ] **3.7** **Error analysis 5–10 ca:** đúng/sai điển hình, kèm nhãn target/stance/function từ annotation (ví dụ nhầm humor với mockery). (Log, Đề §3.6)
- [ ] **3.8** Tiêu chí: mô hình chính phải hơn B1 **rõ rệt, vượt CI bootstrap**. Nếu không thắng B2 thì vẫn ghi là kết quả hợp lệ và giải thích lý do. (Log)
- [ ] **3.9** Đóng băng phiên bản mô hình, lưu weights và config. Đây phải là mô hình dùng ngày thi.
- [ ] *(Tuỳ chọn, chỉ khi còn thời gian)* Reranker Qwen3-VL-Reranker-2B cho top-50; thử Embedding-8B.

Nếu data đến sau 13/12: chuyển phần thực nghiệm sang chiều 16/12 và 18/12. (Log)

---

## 6. Report (nộp QLĐT trước T−7 = 14/12, mục tiêu 13/12)

Viết trong `report/`. Phần nào không phụ thuộc data thì viết trước.

- [ ] **4.1** (6/12) Introduction và Related Work: bối cảnh, thách thức, Memes-as-Replies, Reply with Sticker.
- [ ] **4.2** (9/12) Proposed Method: kiến trúc two-tower, cách biểu diễn context/meme, hàm ranking, xử lý SHA-256. Experimental Setup: split, baseline, hyperparameters, giao thức đánh giá, **bảng nguồn model** (tên, link, đóng băng hay train).
- [ ] **4.3** (10/12) Dataset Understanding: cấu trúc ViMemeThreads, quan sát từ annotation, quy trình chuẩn bị data.
- [ ] **4.4** (12–13/12) Results and Analysis (baseline, ablation, error analysis) và Conclusion (hạn chế, hướng cải thiện).
- [ ] **4.5** Kiểm tra đủ 6 phần, ít nhất 3 baseline, có bảng ablation, có 5–10 ca lỗi. Xuất PDF, **nộp bản mềm**.
- [ ] **4.6** In bản cứng trước 21/12.

---

## 7. Ôn vấn đáp (song song, khoảng 10 giờ, xem chi tiết các khối trong Log)

- [ ] Khối 1: Bài toán và dataset · Khối 2: Recommender · Khối 3: Embedding · Khối 4: Contrastive (trọng tâm) · Khối 5: Đánh giá · Khối 6: Bài liên quan.
- [ ] Viết `notes/oral_qa.md`: trả lời 8 câu vấn đáp trong Log, dùng số liệu thật.
- [ ] 19/12: tự giải thích từng file code. 20/12: tập vấn đáp.

---

## 8. Ngày thi T = 21/12

**Diễn tập ngày 20/12:** chạy notebook 03 trọn vẹn trong **dưới 30 phút**.

Checklist (Log, Đề §5.4):
- [ ] Đã có sẵn embedding của toàn thư viện; ngày thi chỉ encode 100 context.
- [ ] Validator pass: 2.000 dòng, header đúng, rank 1..20, không trùng SHA-256, tên file có trong thư viện, đúng context_id, đã đóng zip.
- [ ] Không file ảnh nào bị đổi tên.
- [ ] Đường lùi khi GPU/Kaggle lỗi: bản CPU, hoặc file popularity nộp tạm.
- [ ] Mang bản cứng report.
- [ ] Nộp trên AI Challenge **trong 1 tiếng**, sau đó vấn đáp.

---

## 9. Lịch tổng hợp

| Ngày | Gán nhãn (cộng dồn) | KHDL | Ghi chú |
|---|---|---|---|
| T4 2/12 | 22 | Khối 1–2 · bước 2.1 | |
| T5 3/12 | 44 | Khối 3 · 2.2–2.4 | |
| T6 4/12 | 66 | Khối 4 · 2.5–2.6 | |
| T7 5/12 | 90 | 2.7–2.10 | |
| CN 6/12 | 115 | Khối 5–6 · 4.1 · 2.11–2.12 | |
| T2 7/12 | 130 | nghỉ code | ôn TOEIC |
| T3 8/12 | 135 | nghỉ | **TOEIC** |
| T4 9/12 | 160 | 4.2 | |
| T5 10/12 | 185 | 4.3 | |
| T6 11/12 | **200 trước 19:06** | rà các cặp "Cần hỗ trợ" | |
| 12–13/12 | — | Giai đoạn 2b · 4.4–4.5 **nộp report** | |
| 14–15/12 | — | — | **TRR1 (15/12)** |
| 16/12 | — | 30 phút ôn vấn đáp | |
| 17/12 | — | — | **TTNT** |
| 18/12 | — | 30 phút ôn vấn đáp | |
| 19/12 | — | giải thích code | **MMT** |
| 20/12 | — | diễn tập thi 1 tiếng, tập vấn đáp | |
| **T2 21/12** | — | **Nộp bài và vấn đáp** | |

---

## 10. Nhật ký tiến độ (Claude ghi mỗi phiên)

| Ngày | Bước | Kết quả / ghi chú |
|---|---|---|
| 02/12 | — | Tạo ROADMAP.md từ 5 tài liệu |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 3–25 (23 cặp; bỏ qua 1, 2 vì đã có sửa/xác nhận của người dùng), 15 cặp có cờ ⚠️, 0 cặp xác nhận bởi Claude |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 26–50 (25 cặp), 21 cặp có cờ ⚠️ (confidence 1 hoặc nhạy cảm), 0 cặp xác nhận bởi Claude |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 51–75 (25 cặp), 23 cặp có cờ ⚠️ (confidence 1 hoặc nhạy cảm), 0 cặp xác nhận bởi Claude |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 76–100 (25 cặp), 18 cặp có cờ ⚠️ (confidence 1 hoặc nhạy cảm), 0 cặp xác nhận bởi Claude |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 101–125 (25 cặp), 21 cặp có cờ ⚠️ (confidence 1 hoặc nhạy cảm), 0 cặp xác nhận bởi Claude |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 126–150 (25 cặp), 21 cặp có cờ ⚠️ (confidence 1 hoặc nhạy cảm), 0 cặp xác nhận bởi Claude |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 151–175 (25 cặp), 22 cặp có cờ ⚠️ (confidence 1 hoặc nhạy cảm), 0 cặp xác nhận bởi Claude |
| 02/12 | 1.2 | Task 143: lưu nháp qua giao diện cặp 176–200 (25 cặp), 25 cặp có cờ ⚠️ (confidence 1 hoặc nhạy cảm), 0 cặp xác nhận bởi Claude. Tổng: nháp 200/200 (cặp 1–2 là nháp cũ của người dùng), xác nhận 0/200 |
