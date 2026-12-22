# ViMemeRec: Đề xuất meme trả lời theo ngữ cảnh hội thoại tiếng Việt

Báo cáo cuối kỳ môn Khoa học dữ liệu. Giảng viên: TS. Trần Tiến Công

- Họ và tên: [ĐIỀN]
- Mã sinh viên: [ĐIỀN]
- Lớp: [ĐIỀN]
- Ngày nộp: [ĐIỀN]

> Đây là khung để duyệt, chưa phải bản nộp. Các dòng "Nguồn" và "Trạng thái" sẽ được bỏ khi viết thành văn.

## Thông điệp chính

Dự án xây hệ thống chọn 20 meme để trả lời một context hội thoại, từ thư viện 7.034 meme. Hệ thống cộng ba nguồn điểm: một dual-encoder được train, độ phổ biến của meme và độ giống với các context từng dùng meme đó. Trên tập A, hệ thống hơn cách luôn gợi ý meme phổ biến nhất (Hit@20 là 0,0495 so với 0,0404); trên tập B thì chưa thấy khác biệt rõ (86/200 so với 85/200). Hạn chế lớn nhất là hệ thống gần như không gợi ý đúng được meme hiếm.

---

## 1. Introduction (Giới thiệu)

### 1.1 Bối cảnh
**Luận điểm:** Nghĩa của meme phụ thuộc vào hội thoại, nên chọn meme trả lời là bài toán gợi ý theo ngữ cảnh.
**Ý cần viết:**
- Trên mạng xã hội, meme là một cách trả lời để thể hiện cảm xúc, thái độ hoặc ý định.
- Cùng một ảnh có thể dùng để đồng tình, chế giễu, phản ứng hoặc đùa.
- Vì vậy chỉ nhìn ảnh là chưa đủ, cần đọc cả bài đăng gốc và bình luận cha.
**Nguồn:** Detail_Final_KHDL.pdf mục 1.1; KHDL_Final.pdf slide 5
**Trạng thái:** đủ dữ liệu

### 1.2 Phát biểu bài toán
**Luận điểm:** Với mỗi context, hệ thống trả về 20 meme khác nhau và được chấm bằng Recall@20.
**Ý cần viết:**
- Đầu vào: root post (bài đăng gốc), parent comment (bình luận cha), ảnh đi kèm. Không có nội dung câu trả lời.
- Đầu ra: 20 meme có điểm phù hợp cao nhất trong thư viện.
- Recall@20 là tỷ lệ context có meme đúng nằm trong 20 gợi ý. Mỗi context chỉ có một đáp án, nên chỉ số này bằng Hit@20.
- Vị trí trong 20 gợi ý không ảnh hưởng điểm.
**Nguồn:** Detail_Final_KHDL.pdf mục 4.2, 6.2, 6.3
**Trạng thái:** đủ dữ liệu

### 1.3 Thách thức
**Luận điểm:** Khó khăn chính đến từ dữ liệu, không chỉ từ mô hình.
**Ý cần viết:**
- Đuôi dài: 73% meme chỉ xuất hiện một lần, nên mô hình có rất ít ví dụ cho mỗi meme.
- Một context có thể hợp với nhiều meme, nhưng chỉ meme thực tế được tính là đúng.
- Nhiều context thiếu chữ: 71/200 query của tập B không có chữ ở bình luận cha.
- Độ phổ biến là mốc so sánh rất mạnh ở tập B.
**Nguồn:** KET_QUA_NGHIEM_THU.md mục 2
**Trạng thái:** đủ dữ liệu

### 1.4 Bài liên quan
**Luận điểm:** Nghiên cứu trước cũng thấy khó vượt được cách luôn chọn meme phổ biến nhất.
**Ý cần viết:**
- Memes-as-Replies (Kohita và Yoshioka, Findings of EMNLP 2026): không mô hình nào vượt ổn định mốc "meme prior", tức luôn chọn meme phổ biến nhất. Thông tin ảnh không cải thiện ổn định.
- Reply with Sticker (arXiv 2403.05427): chọn sticker trả lời trong hội thoại, dùng nhãn ý định và mô tả sticker theo thuộc tính.
- Liên hệ: dự án lấy popularity làm mốc bắt buộc và thử thêm mô tả meme (mục 5.3).
**Nguồn:** tong_hop/main.tex, mục "Bài toán liên quan"
**Trạng thái:** đủ dữ liệu; ghi chú trong main.tex chủ yếu dựa trên abstract, kết luận và hình của hai bài

### 1.5 Đóng góp của dự án
**Luận điểm:** Dự án đóng góp một hệ thống chạy được và một cách đánh giá cẩn thận.
**Ý cần viết:**
- Hệ thống gộp điểm từ encoder đa phương thức đóng băng, dual-encoder nhỏ được train và lịch sử sử dụng meme.
- Quy trình đánh giá có lọc rò rỉ, chia fold theo bài gốc và khoảng tin cậy.
- Phân tích phần đóng góp của từng nguồn điểm, gồm cả những cải tiến không có tác dụng.
**Nguồn:** tổng hợp từ phần 3, 4, 5
**Trạng thái:** đủ dữ liệu

---

## 2. Dataset Understanding (Hiểu dữ liệu)

### 2.1 Cấu trúc dữ liệu
**Luận điểm:** Tập A dùng để train và tra cứu, tập B dùng để đánh giá.
**Ý cần viết:**
- Mỗi mẫu gồm root post, parent comment, ảnh, meme được dùng và các nhãn gán tay.
- Một lượt dùng (occurrence) là một lần meme xuất hiện trong một context.
- Dữ liệu thực nhận không có `ocr_text`, `thread_depth` và `thread_id`, khác với bảng trường dự kiến trong đề.
**Bảng/hình:** Bảng 1.

Bảng 1. Quy mô hai tập dữ liệu

| Mục | Tập A | Tập B |
|---|---|---|
| Vai trò | Train và tra cứu | 200 query để đánh giá |
| Số dòng nhãn | 27.146 | 200 |
| Số lượt dùng sau khi gộp | 11.077 | 200 |
| Số meme khác nhau | 7.034 | 127, đều có trong A |
| Số ảnh | 11.205 | 321 |

**Nguồn:** BAO_CAO_CONTEXT_AB.md mục 1 và 3; BAO_CAO_TIEN_DO.md mục 11, 12
**Trạng thái:** đủ dữ liệu

### 2.2 Quan sát từ gán nhãn ViMemeShift
**Luận điểm:** Khi đổi context, vai trò của cùng một meme thường thay đổi, nên cần mô hình hoá context.
**Ý cần viết:**
- Mỗi cặp gồm hai context dùng cùng một ảnh. Mỗi bên được gán nhãn riêng về đối tượng (target), thái độ (stance) và chức năng (function).
- 104/200 cặp có ít nhất một chiều thay đổi [CẦN XÁC NHẬN].
- Đối tượng thay đổi nhiều nhất, thái độ ít nhất [CẦN XÁC NHẬN].
- Trong 200 query B, chức năng lệch mạnh: humor 128, reaction 49, mockery 14, các loại khác 9.
- [CẦN BỔ SUNG: 2-3 ví dụ do người gán nhãn tự kể lại, không chép nguyên văn bài đăng]
**Bảng/hình:** Bảng 2.

Bảng 2. Thay đổi giữa hai context trong 200 cặp [CẦN XÁC NHẬN]

| Chiều | Giống | Khác | Chưa rõ |
|---|---|---|---|
| Target | 122 | 78 | 0 |
| Stance | 180 | 19 | 1 |
| Function | 157 | 43 | 0 |
| Có ít nhất một thay đổi | 95 (không) | 104 (có) | 1 |

**Nguồn:** annotation_task143_kiem_tra_cuoi.xlsx (bản chụp trước khi xác nhận nhãn); BAO_CAO_CONTEXT_AB.md mục 4
**Trạng thái:** cần xuất lại nhãn cuối cùng

### 2.3 Phân bố đuôi dài
**Luận điểm:** Phần lớn meme quá hiếm để học riêng từng meme.
**Ý cần viết:**
- 73% meme chỉ có một lượt dùng. Meme phổ biến nhất có 72 lượt.
- Khi chia fold trên A, 55,2% lượt đánh giá có meme đúng chưa từng xuất hiện trong phần train.
- Hệ quả: mọi phương pháp dựa vào lịch sử sử dụng đều bị giới hạn trên A.
**Bảng/hình:** [HÌNH 1: số meme theo số lượt dùng, thang log]
**Nguồn:** KET_QUA_NGHIEM_THU.md mục 2; outputs/context_ab/exp_dual/final_eval.md
**Trạng thái:** đủ số, thiếu hình

### 2.4 Tập A và tập B khác phân bố
**Luận điểm:** B nghiêng mạnh về meme phổ biến, nên phải báo cáo kết quả trên cả hai tập.
**Ý cần viết:**
- Popularity đạt 0,425 trên B nhưng chỉ 0,040 trên A.
- 88/200 query B (44%) có meme đúng xuất hiện từ 12 lần trở lên trong train. Trên A, tỷ lệ này là 3,8%.
- Đề không cho biết 100 context ẩn giống tập nào, nên không thể kết luận chỉ từ B.
**Nguồn:** outputs/context_ab/exp_dual/final_eval.md; BAO_CAO_TIEN_DO.md mục 14
**Trạng thái:** đủ dữ liệu

### 2.5 Chuẩn bị dữ liệu và lọc rò rỉ
**Luận điểm:** Nếu không lọc, mô hình có thể tra lại đúng bài đã thấy và điểm sẽ cao giả.
**Ý cần viết:**
- Gộp các dòng do nhiều người gán cho cùng một lượt dùng: 27.146 dòng còn 11.077 lượt.
- Nhận diện meme bằng SHA-256, tức mã băm của nội dung file ảnh.
- 140/200 context của B trùng y hệt một context trong A.
- Bỏ 999 lượt của A có cùng bài gốc với một query B. Còn 10.078 lượt thuộc 3.090 bài gốc.
- Bằng chứng cần lọc: với encoder Qwen, kNN trên B giảm từ 0,135 xuống 0,090 khi chuyển từ lọc context trùng sang lọc cả bài gốc.
**Nguồn:** BAO_CAO_TIEN_DO.md mục 12-15; KET_QUA_NGHIEM_THU.md mục 4; src/adapters/context_ab.py
**Trạng thái:** đủ dữ liệu

---

## 3. Proposed Method (Phương pháp đề xuất)

### 3.1 Tổng quan pipeline
**Luận điểm:** Hệ thống đổi context và meme thành vector, tính ba nguồn điểm, cộng lại rồi lấy 20 meme cao nhất.
**Ý cần viết:**
- Bước 1: encoder đóng băng đọc context và ảnh meme, tạo vector 2.048 chiều.
- Bước 2: tính điểm dual-encoder, popularity và centroid cho cả 7.034 meme.
- Bước 3: chuẩn hoá, cộng có trọng số, lấy top 20.
- Vector của meme được tính trước. Ngày thi chỉ cần encode 100 context.
**Bảng/hình:** [HÌNH 2: sơ đồ pipeline, từ context và thư viện meme tới top 20]
**Nguồn:** KET_QUA_NGHIEM_THU.md mục 3; src/ab_experiment.py
**Trạng thái:** đủ nội dung, thiếu hình

### 3.2 Biểu diễn context và meme
**Luận điểm:** Một encoder đa phương thức đưa chữ và ảnh vào cùng một không gian vector.
**Ý cần viết:**
- Context: chữ của root và parent, bỏ parent nếu trùng root. Dùng tối đa 2 ảnh, ảnh root trước.
- Meme: chỉ dùng ảnh. Thêm chữ trên meme không giúp gì (mục 5.3).
- Không đưa nội dung câu trả lời vào context, vì context ẩn không có thông tin này.
- Mỗi phía có một câu hướng dẫn tiếng Anh riêng cho encoder.
**Nguồn:** src/inputs.py; configs/context_ab.yaml
**Trạng thái:** đủ dữ liệu

### 3.3 Dual-encoder và hàm mất mát
**Luận điểm:** Chỉ train một phần hiệu chỉnh nhỏ, để giảm nguy cơ học thuộc khi dữ liệu ít.
**Ý cần viết:**
- Dual-encoder có hai nhánh, một cho context và một cho meme. Điểm phù hợp là cosine giữa hai vector.
- Mỗi nhánh thêm một adapter hạng 256. Tổng cộng khoảng 2,1 triệu tham số được train.
- Adapter khởi tạo để ban đầu không làm thay đổi vector, nên mô hình xuất phát đúng từ mức zero-shot.
- Loss InfoNCE hai chiều: kéo context lại gần meme đúng và đẩy xa meme khác trong batch cùng 64 meme ngẫu nhiên.
- Meme trùng SHA-256 với đáp án không bị tính là mẫu sai.

```
f(x) = normalize(x + B * A * x)          A: 2048 -> 256, B: 256 -> 2048, B khởi tạo bằng 0
dual(c, m) = cosine(f_context(c), f_meme(m))
loss = trung bình của CE(context -> meme) và CE(meme -> context), logit = dual / temperature
```

**Nguồn:** src/dual_encoder.py
**Trạng thái:** đủ dữ liệu

### 3.4 Popularity và centroid
**Luận điểm:** Lịch sử sử dụng bổ sung thông tin mà nội dung không cho biết.
**Ý cần viết:**
- Popularity là độ phổ biến của meme, giống nhau với mọi context.
- Centroid đo độ giống giữa context mới và trung bình các context từng dùng meme đó.
- Meme chưa có trong train nhận điểm centroid thấp nhất là -1.

```
pop(m) = log(1 + số lượt dùng m trong train)
centroid(c, m) = cosine(c, trung bình các context đã dùng m)
```

**Nguồn:** src/baselines.py
**Trạng thái:** đủ dữ liệu

### 3.5 Hàm xếp hạng
**Luận điểm:** Điểm cuối là tổng có trọng số của ba nguồn đã đưa về cùng thang đo.
**Ý cần viết:**
- z là chuẩn hoá theo từng context: trừ trung bình rồi chia độ lệch chuẩn trên toàn thư viện.
- Dual-encoder lấy trung bình điểm của 3 lần train với 3 seed khác nhau, để bớt phụ thuộc may rủi.
- Mỗi ảnh chỉ có một dòng điểm theo SHA-256, nên top 20 không bị trùng ảnh.
- Khi hoà điểm, thứ tự luôn cố định để chạy lại ra cùng kết quả.

```
score = z(dual) + 2*z(pop) + 2*z(centroid)
```

**Nguồn:** src/rank.py; src/baselines.py; src/ab_experiment.py; scripts/eval_final_model.py
**Trạng thái:** đủ dữ liệu

### 3.6 Nguồn mô hình
**Luận điểm:** Các mô hình pretrained đều có nguồn công khai và được giữ đóng băng.
**Bảng/hình:** Bảng 3.

Bảng 3. Các mô hình đã dùng

| Mô hình | Link | Giấy phép | Vai trò | Trạng thái |
|---|---|---|---|---|
| Qwen3-VL-Embedding-2B | huggingface.co/Qwen/Qwen3-VL-Embedding-2B | Apache-2.0 | Encoder chính | Đóng băng |
| Dual-encoder adapter | Mã nguồn dự án | - | Nguồn điểm dual | Tự train |
| Qwen3-VL-4B-Instruct | huggingface.co/Qwen/Qwen3-VL-4B-Instruct | Apache-2.0 | Đọc chữ và mô tả meme, chỉ thí nghiệm | Đóng băng |
| Qwen3-VL-Reranker-2B | huggingface.co/Qwen/Qwen3-VL-Reranker-2B | Apache-2.0 | Xếp lại ứng viên, chỉ thí nghiệm | Đóng băng |

**Nguồn:** configs/context_ab.yaml; scripts/describe_memes.py; src/qwen_reranker.py; BAO_CAO_TIEN_DO.md mục 16, 18
**Trạng thái:** đủ dữ liệu

---

## 4. Experimental Setup (Thiết lập thực nghiệm)

### 4.1 Chia dữ liệu
**Luận điểm:** Các lượt cùng bài gốc luôn nằm chung một fold, để phần đánh giá là hội thoại mới.
**Ý cần viết:**
- Trên A: cross-validation 5 fold, chia theo bài gốc.
- Dữ liệu không có mã thread, nên bài gốc được nhận diện bằng chữ và ảnh của root post.
- Trên B: train trên toàn bộ A đã lọc, rồi chấm 200 query.
**Nguồn:** src/ab_experiment.py; BAO_CAO_TIEN_DO.md mục 12, 15
**Trạng thái:** đủ dữ liệu

### 4.2 Metric và khoảng tin cậy
**Luận điểm:** Mỗi so sánh đều kèm khoảng tin cậy, vì chênh lệch nhỏ có thể chỉ do ngẫu nhiên.
**Ý cần viết:**
- Metric chính là Hit@20, so khớp bằng SHA-256. MRR@20 là metric phụ, cho biết đáp án đứng cao hay thấp.
- Trên A có hai cách tính. "Đều": mỗi lượt dùng tính như nhau. "Theo lượt gán": nhân với số người gán nhãn.
- Khoảng tin cậy (CI) 95% tính bằng bootstrap 10.000 lần, tức lấy mẫu lại nhiều lần. Trên A lấy mẫu theo bài gốc.
- So sánh hai mô hình bằng paired bootstrap trên cùng các context. Nếu CI chứa 0 thì ghi "chưa thấy khác biệt rõ".
**Nguồn:** src/metrics.py; KET_QUA_NGHIEM_THU.md mục 4
**Trạng thái:** đủ dữ liệu

### 4.3 Baseline
**Luận điểm:** Bốn baseline tách riêng sức của độ phổ biến, của encoder và của lịch sử sử dụng.
**Ý cần viết:**
- B1 Popularity: luôn gợi ý 20 meme được dùng nhiều nhất.
- B2 Zero-shot: cosine giữa vector context và vector meme, không train.
- B3 Centroid: như mục 3.4, dùng một mình.
- B4 kNN: 50 context train gần nhất bỏ phiếu cho meme của chúng.
**Nguồn:** src/baselines.py; configs/context_ab.yaml
**Trạng thái:** đủ dữ liệu

### 4.4 Tham số và cách chọn
**Luận điểm:** Tham số và trọng số được chọn trên A, không chọn trên B.
**Ý cần viết:**
- Khi đánh giá trên A, số epoch chọn bằng early stopping trên 15% bài gốc tách từ phần train. Epoch tốt nhất là 4-6.
- Trọng số gộp chọn bằng tìm lưới trên A, theo cách tính "theo lượt gán". kNN được thử nhưng nhận trọng số 0.
- Trọng số được chọn với dual-encoder 1 seed, sau đó giữ nguyên cho bản 3 seed.
- Khi so nhiều cấu hình, dùng chọn lồng nhau: chọn trên 4 fold, chấm trên fold còn lại, để tránh con số lạc quan.
**Bảng/hình:** Bảng 4.

Bảng 4. Tham số của dual-encoder

| Tham số | Giá trị |
|---|---|
| Hạng adapter | 256 |
| Learning rate | 0,001 |
| Weight decay | 0,0001 |
| Temperature ban đầu | 0,05, được học tiếp |
| Batch size | 512 |
| Meme ngẫu nhiên làm mẫu sai | 64 |
| Số epoch của bản cuối | 5 |
| Seed | 0, 1, 2 |

**Nguồn:** configs/context_ab.yaml; outputs/context_ab/train_context_ab/results.md; src/rank.py; src/dual_encoder.py
**Trạng thái:** đủ dữ liệu

### 4.5 Môi trường chạy
**Luận điểm:** Chỉ bước chạy mô hình Qwen cần GPU; phần còn lại chạy được trên CPU.
**Ý cần viết:**
- Encode bằng Kaggle T4, fp16, hết 2.014 giây cho toàn bộ dữ liệu.
- Chạy lại phần train và gộp điểm trên CPU từ vector đã lưu cho kết quả trùng với Kaggle; riêng kNN lệch 0,001 trên A.
- Kiểm tra encoder: ví dụ chữ khớp với công bố (0,8159 so với 0,8160). Ví dụ có ảnh lệch tới 0,037, chưa rõ nguyên nhân.
**Nguồn:** BAO_CAO_TIEN_DO.md mục 14, 15; KET_QUA_NGHIEM_THU.md mục 8
**Trạng thái:** đủ dữ liệu; [CẦN BỔ SUNG: phiên bản thư viện thực tế trên Kaggle]

---

## 5. Results and Analysis (Kết quả và phân tích)

### 5.1 So sánh với baseline
**Luận điểm:** Mô hình hơn popularity rõ trên A, nhưng chưa thấy khác biệt rõ trên B.
**Ý cần viết:**
- Trên A: 0,0495 so với 0,0404, chênh +0,0091 [+0,0064; +0,0122], tức tăng tương đối khoảng 23%.
- Trên B: 86/200 so với 85/200, chênh +0,005 [-0,010; +0,025]. Khoảng này chứa 0.
- Dùng một mình, không nguồn nào hơn popularity.
- Train giúp dual-encoder tăng so với zero-shot: 0,024 lên 0,031 trên A, 0,015 lên 0,045 trên B. [CẦN BỔ SUNG: CI của hai chênh lệch này]
- MRR@20 trên B là 0,155, thấp hơn popularity (0,160). Đáp án đúng đứng thấp hơn một chút, nhưng không ảnh hưởng Hit@20.
**Bảng/hình:** Bảng 5.

Bảng 5. Hit@20 của các phương pháp

| Phương pháp | A, đều [CI 95%] | A, theo lượt gán | B [CI 95%] |
|---|---|---|---|
| B1 Popularity | 0,040 [0,035; 0,046] | 0,351 | 0,425 [0,355; 0,495] |
| B2 Zero-shot | 0,024 [0,020; 0,028] | 0,022 | 0,015 [0,000; 0,035] |
| B3 Centroid | 0,037 [0,033; 0,042] | 0,230 | 0,230 [0,175; 0,290] |
| B4 kNN | 0,024 [0,021; 0,029] | 0,068 | 0,090 [0,050; 0,130] |
| Dual-encoder, 1 seed | 0,031 [0,026; 0,037] | 0,046 | 0,045 [0,020; 0,075] |
| Gộp điểm, 1 seed | 0,049 [0,044; 0,055] | 0,370 | 0,430 [0,360; 0,500] |
| **Gộp điểm, 3 seed (mô hình cuối)** | **0,050 [0,044; 0,056]** | **0,373** | **0,430 [0,360; 0,495]** |

**Nguồn:** outputs/context_ab/train_context_ab/results.md; outputs/context_ab/exp_dual/final_eval.md
**Trạng thái:** đủ bảng, thiếu một CI

### 5.2 Ablation từng nguồn điểm
**Luận điểm:** Popularity là nền; dual-encoder tạo ra gần hết phần tăng thêm trên A.
**Ý cần viết:**
- Ablation là bỏ từng phần để xem phần đó đóng góp bao nhiêu. Các trọng số còn lại được giữ nguyên.
- Bỏ dual-encoder: A còn 0,0412, gần bằng popularity.
- Bỏ popularity: giảm mạnh nhất trên cả hai tập.
- Bỏ centroid: chỉ giảm 0,0008 trên A, B không đổi.
**Bảng/hình:** Bảng 6.

Bảng 6. Kết quả khi bỏ từng nguồn điểm

| Cấu hình | A | Chênh trên A [CI 95%] | B | Chênh trên B [CI 95%] |
|---|---|---|---|---|
| Đủ ba nguồn | 0,0495 | mốc | 0,430 | mốc |
| Bỏ dual-encoder | 0,0412 | -0,0083 [-0,0111; -0,0058] | 0,415 | -0,015 [-0,035; 0,000] |
| Bỏ centroid | 0,0487 | -0,0008 [-0,0015; -0,0002] | 0,430 | 0,000 [-0,015; +0,015] |
| Bỏ popularity | 0,0255 | -0,0240 [-0,0294; -0,0188] | 0,100 | -0,330 [-0,400; -0,260] |

**Nguồn:** outputs/context_ab/exp_dual/final_eval.md
**Trạng thái:** đủ dữ liệu

### 5.3 Các cải tiến đã thử
**Luận điểm:** Trong các hướng đã thử, chỉ trung bình 3 seed được giữ lại, vì ổn định chứ không vì điểm cao hơn rõ.
**Ý cần viết:**
- Thêm chữ và mô tả meme: chưa thấy khác biệt rõ. Có thể do mô tả quá chung: 89% câu mô tả tình huống có từ "hài hước".
- Dành 2 trong 20 chỗ cho dual-encoder: tăng rõ trên A nhưng B mất 1 query. Đây là đánh đổi nên không bật.
- Tham số: learning rate 0,003 và temperature 0,02 làm kết quả kém đi rõ. Các giá trị khác chưa thấy khác biệt rõ.
- Reranker là mô hình đọc cùng lúc context và từng meme để xếp lại 100 ứng viên. Hướng này không đạt điều kiện đặt trước: CI trên A phải nằm trên 0 và B không giảm.
- Trong 100 ứng viên, hạng trung vị của đáp án theo reranker là 36 (A) và 31 (B); theo mô hình hiện tại là 20 và 5.
**Bảng/hình:** Bảng 7.

Bảng 7. Các cải tiến đã thử

| Hướng | Mốc so sánh | Chênh trên A [CI 95%] | Chênh trên B [CI 95%] | Quyết định |
|---|---|---|---|---|
| Ảnh + chữ + mô tả meme | 1 seed | -0,0003 [-0,0022; +0,0017] | +0,005 [0,000; +0,015] | Không dùng |
| Dành 2 chỗ cho dual-encoder | 1 seed | +0,0048 [+0,0027; +0,0070] | -0,005 [-0,015; 0,000] | Không bật |
| Trung bình 3 seed | 1 seed | +0,0003 [-0,0009; +0,0015] | 0,000 [-0,015; +0,015] | Dùng |
| Dò tham số, chọn lồng nhau | 1 seed | -0,0002 [-0,0015; +0,0012] | +0,005 [0,000; +0,015] | Giữ bản gốc |
| Reranker, chọn lồng nhau | 3 seed | +0,0012 [-0,0003; +0,0027] | +0,010 [0,000; +0,025] | Không dùng |

Dòng dò tham số dùng cách chọn theo lượt gán; dòng reranker dùng cách chọn theo trung bình đều.

**Nguồn:** outputs/context_ab/exp_meme_text/results.md; exp_slots/results.md; exp_dual/results.md; exp_rerank/results.md (cùng thư mục); BAO_CAO_TIEN_DO.md mục 16-18
**Trạng thái:** đủ dữ liệu

### 5.4 Kết quả theo độ phổ biến
**Luận điểm:** Mô hình trúng gần như chỉ nhờ meme phổ biến.
**Ý cần viết:**
- Trên B, 84/86 lần trúng là meme đã dùng từ 12 lần trở lên.
- Với meme dùng 0-5 lần, B trúng 0/98.
- Nhóm 0-2 lần chiếm 84% lượt của A nhưng gần như không trúng.
- Mô hình thiếu đa dạng: gợi ý cho 200 query B chỉ dùng 69 meme khác nhau.
**Bảng/hình:** Bảng 8 và [HÌNH 3: Hit@20 theo số lần meme xuất hiện trong train].

Bảng 8. Kết quả của mô hình cuối theo số lần meme đúng có trong train

| Số lần | Tỷ trọng ở A | Hit@20 trên A | Trúng trên B |
|---|---|---|---|
| 0 | 55,2% | 0,000 | 0/3 |
| 1-2 | 29,0% | 0,001 | 0/63 |
| 3-5 | 8,4% | 0,019 | 0/32 |
| 6-11 | 3,7% | 0,309 | 2/14 |
| Từ 12 | 3,8% | 0,963 | 84/88 |

**Nguồn:** outputs/context_ab/exp_dual/final_eval.md; BAO_CAO_NHANH_3_HUONG.md mục 6
**Trạng thái:** đủ số, thiếu hình

### 5.5 Phân tích lỗi
**Luận điểm:** Các ca cụ thể cho thấy khi nào context giúp ích và khi nào mô hình chỉ dựa vào độ phổ biến.
**Ý cần viết:**
- Chọn 3 ca đúng và 5 ca sai, gồm cả meme phổ biến và meme hiếm.
- Nên có một ca mà mô hình đúng còn popularity sai, và một ca ngược lại.
- Nên có một ca mà gợi ý vẫn hợp ngữ cảnh dù không trùng đáp án, để nói về giới hạn của metric.
- Ảnh hưởng của phần thiếu chữ và của nhãn chức năng: [CẦN BỔ SUNG: Hit@20 trên B theo từng nhóm]
**Bảng/hình:** Bảng 9.

Bảng 9. Các ca điển hình (tóm tắt bằng lời, không chép nguyên văn)

| Ca | Loại | Context tóm tắt | Meme đúng | Gợi ý của mô hình | Lý do |
|---|---|---|---|---|---|
| 1 | Đúng, meme phổ biến | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |
| 2 | Đúng, popularity sai | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |
| 3 | Đúng, meme dùng 6-11 lần | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |
| 4 | Sai, meme hiếm | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |
| 5 | Sai, popularity đúng | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |
| 6 | Sai, context thiếu chữ | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |
| 7 | Sai, gợi ý vẫn hợp lý | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |
| 8 | Sai, hiểu nhầm ý định | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] | [CẦN BỔ SUNG] |

**Nguồn:** sẽ lấy từ điểm đã lưu trong outputs/context_ab/exp_dual và dữ liệu trong data/
**Trạng thái:** chưa làm; điểm số và dữ liệu cần thiết đã có trên máy

---

## 6. Conclusion (Kết luận)

### 6.1 Tổng kết
**Luận điểm:** Học từ context có ích, nhưng mức tăng nhỏ và phụ thuộc phân bố dữ liệu.
**Ý cần viết:**
- Gộp ba nguồn điểm tăng Hit@20 trên A thêm 0,0091 so với popularity, và chỉ ngang popularity trên B.
- Phần được train tạo ra gần hết mức tăng trên A.
- Kết quả trên B phụ thuộc chủ yếu vào độ phổ biến.
**Nguồn:** phần 5
**Trạng thái:** đủ dữ liệu

### 6.2 Hạn chế
**Luận điểm:** Một số giới hạn ảnh hưởng trực tiếp tới độ tin cậy của kết luận.
**Ý cần viết:**
- B đã được chấm nhiều lần nên không còn là tập kiểm tra hoàn toàn mới.
- B chỉ có 200 query. Chênh một query là 0,005, không đủ để phân biệt các mô hình gần nhau.
- Mô hình gần như không gợi ý đúng được meme hiếm.
- Phần lớn cấu hình trong mục 5.3 chỉ chạy 1 seed.
- Chưa đo riêng phần đóng góp của ảnh và chữ trong context.
**Nguồn:** KET_QUA_NGHIEM_THU.md mục 8, 9
**Trạng thái:** đủ dữ liệu

### 6.3 Hướng phát triển
**Luận điểm:** Bước tiếp theo nên nhắm vào meme ít gặp, nơi mô hình còn yếu nhất.
**Ý cần viết:**
- Fine-tune encoder bằng LoRA, tức chỉ train một phần nhỏ tham số của encoder.
- Gom các bản gần trùng của cùng một meme khi train. Nhiều file khác SHA-256 có thể là cùng một ảnh; số đo ban đầu cần kiểm tra lại.
- Dùng nội dung câu trả lời, có ở 44% lượt dùng của A, làm tín hiệu phụ khi train.
- Dùng nhãn target, stance, function để giải thích vì sao một meme được gợi ý.
**Nguồn:** PROMPT_NGHIEN_CUU_HUONG_4.md (kế hoạch, chưa có kết quả); Detail_Final_KHDL.pdf mục 3.6
**Trạng thái:** đủ ý

---

# Phụ lục làm việc (không đưa vào báo cáo)

## Việc còn thiếu

| Việc | Phần | Bắt buộc theo đề? | Cách làm |
|---|---|---|---|
| Phân tích 8 ca đúng và sai | 5.5 | Có, đề yêu cầu error analysis; số 8 ca là tự chọn | Lấy từ điểm đã lưu, xem ảnh, viết lý do |
| Xác nhận thống kê ViMemeShift | 2.2 | Có, đề yêu cầu quan sát từ gán nhãn | Xuất lại nhãn cuối từ Meme Lab rồi đếm lại Bảng 2 |
| Ví dụ quan sát khi gán nhãn | 2.2 | Có | Người gán nhãn tự viết 2-3 ví dụ |
| Sơ đồ pipeline (Hình 2) | 3.1 | Không nêu rõ, nhưng rất nên có | Vẽ từ mục 3.1 |
| Biểu đồ (Hình 1 và 3) | 2.3, 5.4 | Không | Vẽ từ dữ liệu và Bảng 8 |
| CI của dual-encoder so với zero-shot | 5.1 | Không | Paired bootstrap trên điểm đã lưu, chạy CPU |
| Hit@20 trên B theo nhóm nhãn và nhóm thiếu chữ | 5.5 | Không | Tính trên điểm đã lưu, chạy CPU |
| Phiên bản thư viện trên Kaggle | 4.5 | Nên có, để tái lập | Xem log notebook |
| Ablation bỏ ảnh hoặc bỏ chữ của context | 5.2 | Không, đề ghi "nếu có" | Encode lại trên Kaggle; nếu không kịp thì giữ ở phần hạn chế |
| Nối `src/predict.py` với mô hình 3 seed | Ngoài báo cáo | Cần cho ngày thi | Sửa code và diễn tập |

## Chỗ lệch giữa các nguồn

| Nội dung | Các giá trị | Cách xử lý trong khung |
|---|---|---|
| kNN trên A | 0,024 (results.md) và 0,025 (BAO_CAO_TIEN_DO.md mục 15) | Dùng 0,024 theo file kết quả gốc |
| Gộp điểm 1 seed, A theo lượt gán | 0,370 (chọn trọng số lồng nhau) và 0,371 (trọng số cố định) | Bảng 5 dùng 0,370 |
| Gộp điểm 1 seed trên A | 0,0494 (lồng nhau) và 0,0492 (cố định) | Bảng 7 so với bản cố định 0,0492 |
| Tỷ trọng meme dùng từ 12 lần ở A | 3,8% (đếm trong phần train của fold) và khoảng 5% (BAO_CAO_TIEN_DO.md mục 14) | Dùng 3,8%, cùng cách đếm với Bảng 8 |
| Trạng thái reranker | "Đang chờ chạy" (KET_QUA_NGHIEM_THU.md) và đã có kết quả (BAO_CAO_TIEN_DO.md mục 18) | Dùng kết quả đã chạy |
| Nhãn function của B | humor 128 (gói dữ liệu B) và 129 (file Excel) | Dùng 128 theo gói dữ liệu chính thức |
