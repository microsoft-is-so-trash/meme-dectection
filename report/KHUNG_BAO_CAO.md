# ViMemeRec: Đề xuất meme trả lời theo ngữ cảnh hội thoại tiếng Việt

Báo cáo cuối kỳ môn Khoa học dữ liệu. Giảng viên: TS. Trần Tiến Công

- Họ và tên: [ĐIỀN]
- Mã sinh viên: [ĐIỀN]
- Lớp: [ĐIỀN]
- Ngày nộp: [ĐIỀN]

> Khung để duyệt. Mục không ghi "Trạng thái" là đã đủ dữ liệu.

## Thông điệp chính

Hệ thống chọn 20 meme từ thư viện 7.034 meme để trả lời một context hội thoại, bằng cách cộng ba nguồn điểm: dual-encoder được train, độ phổ biến và độ giống với các context từng dùng meme đó. Trên tập A, hệ thống hơn cách luôn gợi ý meme phổ biến nhất (Hit@20 0,0495 so với 0,0404); trên tập B chưa thấy khác biệt rõ (86/200 so với 85/200). Hạn chế lớn nhất là gần như không gợi ý đúng meme hiếm. Một phần mở rộng, dùng lại meme đã xuất hiện dưới cùng bài gốc, nâng Hit@20 trên A lên 0,0801, nhưng chỉ có ích khi bài gốc đã có trong A.

---

## 1. Introduction (Giới thiệu)

### 1.1 Bối cảnh
**Luận điểm:** Nghĩa của meme phụ thuộc vào hội thoại, nên cần gợi ý theo ngữ cảnh.
- Cùng một ảnh có thể để đồng tình, chế giễu, phản ứng hoặc đùa.
- Vì vậy cần đọc cả bài đăng gốc và bình luận cha, không chỉ nhìn ảnh.
**Nguồn:** Detail_Final_KHDL.pdf mục 1.1; KHDL_Final.pdf slide 5

### 1.2 Phát biểu bài toán
**Luận điểm:** Mỗi context cần 20 meme khác nhau, chấm bằng Recall@20.
- Đầu vào: root post (bài đăng gốc), parent comment (bình luận cha), ảnh đi kèm. Không có nội dung câu trả lời.
- Recall@20 là tỷ lệ context có meme đúng nằm trong 20 gợi ý, ở bất kỳ vị trí nào. Mỗi context có một đáp án, nên chỉ số này bằng Hit@20.
**Nguồn:** Detail_Final_KHDL.pdf mục 4.2, 6.2, 6.3

### 1.3 Thách thức
**Luận điểm:** Khó khăn chính đến từ dữ liệu.
- Đuôi dài: 73% meme chỉ xuất hiện một lần, nên có rất ít ví dụ để học.
- Một context có thể hợp nhiều meme, nhưng chỉ meme thực tế được tính đúng.
- Nhiều context thiếu chữ: 71/200 query B không có chữ ở bình luận cha.
**Nguồn:** KET_QUA_NGHIEM_THU.md mục 2

### 1.4 Bài liên quan
**Luận điểm:** Nghiên cứu trước cũng thấy khó vượt được cách luôn chọn meme phổ biến nhất.
- Memes-as-Replies (Kohita và Yoshioka, Findings of EMNLP 2026): không mô hình nào vượt ổn định mốc luôn chọn meme phổ biến nhất.
- Reply with Sticker (arXiv 2403.05427): chọn sticker trả lời nhờ nhãn ý định và mô tả sticker.
- Vì vậy dự án lấy popularity làm mốc và thử thêm mô tả meme (mục 5.3).
**Nguồn:** tong_hop/main.tex, mục "Bài toán liên quan"
**Trạng thái:** đủ ý; ghi chú chủ yếu từ abstract, kết luận và hình của hai bài

### 1.5 Đóng góp của dự án
**Luận điểm:** Dự án có hệ thống chạy được và cách đánh giá cẩn thận.
- Hệ thống gộp điểm từ dual-encoder nhỏ được train và lịch sử sử dụng meme.
- Quy trình đánh giá có lọc rò rỉ và khoảng tin cậy.
- Phân tích từng nguồn điểm và cả các cải tiến không có tác dụng.
- Một luật đơn giản tận dụng các meme đã dùng dưới cùng bài gốc (mục 3.7, 5.6).
**Nguồn:** phần 3, 4, 5

---

## 2. Dataset Understanding (Hiểu dữ liệu)

### 2.1 Cấu trúc dữ liệu
**Luận điểm:** Tập A dùng để train và tra cứu, tập B dùng để đánh giá.
- Mỗi mẫu là một lượt dùng (occurrence), tức một lần meme xuất hiện trong một context, kèm nhãn gán tay.
- Dữ liệu thực nhận không có `ocr_text`, `thread_depth` như đề dự kiến, cũng không có `thread_id`.

Bảng 1. Quy mô hai tập dữ liệu

| Mục | Tập A | Tập B |
|---|---|---|
| Vai trò | Train và tra cứu | 200 query để đánh giá |
| Số dòng nhãn | 27.146 | 200 |
| Số lượt dùng sau khi gộp | 11.077 | 200 |
| Số meme khác nhau | 7.034 | 127, đều có trong A |
| Số ảnh | 11.205 | 321 |

**Nguồn:** BAO_CAO_CONTEXT_AB.md mục 1 và 3; BAO_CAO_TIEN_DO.md mục 11, 12

### 2.2 Quan sát từ gán nhãn ViMemeShift
**Luận điểm:** Vai trò của cùng một meme thường đổi theo context.
- Mỗi cặp là hai context dùng cùng một ảnh, được gán nhãn riêng về đối tượng (target), thái độ (stance) và chức năng (function).
- 104/200 cặp có ít nhất một chiều thay đổi; đối tượng đổi nhiều nhất, thái độ ít nhất.
- Chức năng ở B lệch mạnh: humor 128, reaction 49, mockery 14, loại khác 9.
- Ba ví dụ: cặp 9, 94 và 115 (đã viết trong bao_cao.md).

Bảng 2. Thay đổi giữa hai context trong 200 cặp

| Chiều | Giống | Khác | Chưa rõ |
|---|---|---|---|
| Target | 122 | 78 | 0 |
| Stance | 174 | 19 | 7 |
| Function | 155 | 44 | 1 |
| Có ít nhất một thay đổi | 90 (không) | 104 (có) | 6 |

**Nguồn:** Meme Lab task 143, nhãn cuối, 200/200 cặp đã nộp (đọc ngày 23/12/2026); BAO_CAO_CONTEXT_AB.md mục 4
**Trạng thái:** đã đếm lại từ nhãn cuối, đã có ví dụ

### 2.3 Phân bố đuôi dài
**Luận điểm:** Phần lớn meme quá hiếm để học riêng từng meme.
- 73% meme chỉ có một lượt dùng. Meme phổ biến nhất có 72 lượt.
- Khi chia fold trên A, 55,2% lượt đánh giá có meme đúng chưa từng xuất hiện trong phần train.
- 31 meme dùng từ 12 lượt trở lên chỉ là 0,4% thư viện nhưng chiếm 6,7% lượt dùng.
- Phần lớn meme phổ biến nhất là sticker cảm xúc: khoảng 15 trong 25 meme dùng nhiều nhất, đếm bằng mắt [CẦN XÁC NHẬN]. Trong nhóm này có cả một ảnh quảng cáo bán dữ liệu.

![Hình 1. Phân bố số lượt dùng của meme trong tập A](figures/hinh_1_duoi_dai.png)

**Nguồn:** KET_QUA_NGHIEM_THU.md mục 2; outputs/context_ab/exp_dual/final_eval.md; scripts/report_figures.py

### 2.4 Tập A và tập B khác phân bố
**Luận điểm:** B nghiêng mạnh về meme phổ biến, nên phải báo cáo cả hai tập.
- Popularity đạt 0,425 trên B nhưng chỉ 0,040 trên A.
- 88/200 query B (44%) có meme đúng xuất hiện từ 12 lần trở lên trong train. Trên A là 3,8%.
- Đề không cho biết 100 context ẩn giống tập nào.
**Nguồn:** outputs/context_ab/exp_dual/final_eval.md; BAO_CAO_TIEN_DO.md mục 14

### 2.5 Chuẩn bị dữ liệu và lọc rò rỉ
**Luận điểm:** Nếu không lọc bài trùng, điểm sẽ cao giả.
- Gộp các dòng nhiều người gán cho cùng một lượt dùng.
- Nhận diện meme bằng SHA-256, tức mã băm của file ảnh.
- 140/200 context của B trùng y hệt một context trong A. Vì vậy bỏ 999 lượt của A có cùng bài gốc với một query B, còn 10.078 lượt thuộc 3.090 bài gốc.
- Khi chuyển từ lọc context trùng sang lọc cả bài gốc, kNN trên B giảm từ 0,135 xuống 0,090.
**Nguồn:** BAO_CAO_TIEN_DO.md mục 12-15; KET_QUA_NGHIEM_THU.md mục 4; src/adapters/context_ab.py

---

## 3. Proposed Method (Phương pháp đề xuất)

### 3.1 Tổng quan pipeline
**Luận điểm:** Hệ thống cộng ba nguồn điểm rồi lấy 20 meme cao nhất.
- Bước 1: encoder đóng băng đổi context và ảnh meme thành vector 2.048 chiều.
- Bước 2: tính ba nguồn điểm cho 7.034 meme, chuẩn hoá, cộng có trọng số, lấy top 20.
- Vector meme được tính trước; ngày thi chỉ cần encode 100 context.

![Hình 2. Pipeline của mô hình cuối](figures/hinh_2_pipeline.png)

**Nguồn:** KET_QUA_NGHIEM_THU.md mục 3; src/ab_experiment.py

### 3.2 Biểu diễn context và meme
**Luận điểm:** Một encoder đưa chữ và ảnh vào cùng một không gian vector.
- Context: chữ của root và parent, bỏ parent nếu trùng root. Dùng tối đa 2 ảnh, ảnh root trước.
- Meme: chỉ dùng ảnh (lý do ở mục 5.3).
- Không dùng nội dung câu trả lời, vì context ẩn không có.
**Nguồn:** src/inputs.py; configs/context_ab.yaml

### 3.3 Dual-encoder và hàm mất mát
**Luận điểm:** Chỉ train một phần hiệu chỉnh nhỏ, vì dữ liệu ít.
- Hai nhánh, cho context và cho meme, mỗi nhánh có một adapter hạng 256. Tổng cộng khoảng 2,1 triệu tham số được train.
- Ban đầu adapter không làm đổi vector, nên mô hình xuất phát đúng từ mức zero-shot.
- Loss InfoNCE hai chiều: kéo context gần meme đúng, đẩy xa meme khác trong batch và 64 meme ngẫu nhiên.
- Meme trùng SHA-256 với đáp án không tính là mẫu sai.

```
f(x) = normalize(x + B * A * x)          A: 2048 -> 256, B: 256 -> 2048, B khởi tạo bằng 0
dual(c, m) = cosine(f_context(c), f_meme(m))
loss = trung bình của CE(context -> meme) và CE(meme -> context), logit = dual / temperature
```

**Nguồn:** src/dual_encoder.py

### 3.4 Popularity và centroid
**Luận điểm:** Lịch sử sử dụng bổ sung cho nội dung.
- Popularity giống nhau với mọi context.
- Centroid so context mới với trung bình các context từng dùng meme. Meme chưa có trong train nhận điểm -1.

```
pop(m) = log(1 + số lượt dùng m trong train)
centroid(c, m) = cosine(c, trung bình các context đã dùng m)
```

**Nguồn:** src/baselines.py

### 3.5 Hàm xếp hạng
**Luận điểm:** Điểm cuối là tổng có trọng số của ba nguồn đã chuẩn hoá.
- z là chuẩn hoá theo từng context: trừ trung bình rồi chia độ lệch chuẩn.
- Điểm dual là trung bình của 3 lần train với 3 seed, để bớt phụ thuộc may rủi.
- Mỗi SHA-256 chỉ có một điểm, nên top 20 không trùng ảnh.

```
score = z(dual) + 2*z(pop) + 2*z(centroid)
```

**Nguồn:** src/rank.py; src/baselines.py; src/ab_experiment.py; scripts/eval_final_model.py

### 3.6 Nguồn mô hình
**Luận điểm:** Mọi mô hình pretrained đều công khai và được giữ đóng băng.

Bảng 3. Các mô hình đã dùng

| Mô hình | Link | Giấy phép | Vai trò | Trạng thái |
|---|---|---|---|---|
| Qwen3-VL-Embedding-2B | huggingface.co/Qwen/Qwen3-VL-Embedding-2B | Apache-2.0 | Encoder chính | Đóng băng |
| Dual-encoder adapter | Mã nguồn dự án | - | Nguồn điểm dual | Tự train |
| Qwen3-VL-4B-Instruct | huggingface.co/Qwen/Qwen3-VL-4B-Instruct | Apache-2.0 | Đọc chữ và mô tả meme, chỉ thí nghiệm | Đóng băng |
| Qwen3-VL-Reranker-2B | huggingface.co/Qwen/Qwen3-VL-Reranker-2B | Apache-2.0 | Xếp lại ứng viên, chỉ thí nghiệm | Đóng băng |

**Nguồn:** configs/context_ab.yaml; scripts/describe_memes.py; src/qwen_reranker.py; BAO_CAO_TIEN_DO.md mục 16, 18

### 3.7 Phần mở rộng: meme cùng bài gốc
**Luận điểm:** Dưới một bài đăng, nhiều người dùng lại cùng meme, kể cả meme rất hiếm.
- Nếu bài gốc của context mới đã có trong A, đưa tối đa 10 meme từng dùng dưới bài đó lên đầu, xếp theo số lượt dùng. Phần còn lại lấy từ mô hình cuối.
- Nhận diện bài gốc bằng chữ và SHA-256 của ảnh root.
- Lượt có context trùng y hệt bị loại, vì dùng nó là tra lại đáp án.
- Không có bài gốc trùng thì kết quả đúng bằng mô hình cuối. Không cần train thêm.
**Nguồn:** src/same_root.py; BAO_CAO_TIEN_DO.md mục 20
**Trạng thái:** [CẦN XÁC NHẬN: giảng viên có cho phép dùng luật này không]

---

## 4. Experimental Setup (Thiết lập thực nghiệm)

### 4.1 Chia dữ liệu
**Luận điểm:** Các lượt cùng bài gốc nằm chung một fold, để phần đánh giá là hội thoại mới.
- Trên A: cross-validation 5 fold. Bài gốc được nhận diện bằng chữ và ảnh của root post.
- Trên B: train toàn bộ A đã lọc, rồi chấm 200 query.
**Nguồn:** src/ab_experiment.py; BAO_CAO_TIEN_DO.md mục 12, 15

### 4.2 Metric và khoảng tin cậy
**Luận điểm:** So sánh cần khoảng tin cậy, vì chênh lệch nhỏ có thể do ngẫu nhiên.
- Metric chính là Hit@20, so khớp bằng SHA-256. MRR@20 là metric phụ, đo thứ hạng của đáp án.
- Trên A có hai cách tính: "đều" coi mọi lượt như nhau, "theo lượt gán" nhân với số người gán nhãn.
- Khoảng tin cậy (CI) 95% tính bằng bootstrap, tức lấy mẫu lại 10.000 lần; trên A lấy mẫu theo bài gốc.
- So sánh hai mô hình bằng paired bootstrap. CI chứa 0 nghĩa là chưa thấy khác biệt rõ.
**Nguồn:** src/metrics.py; KET_QUA_NGHIEM_THU.md mục 4

### 4.3 Baseline
**Luận điểm:** Bốn baseline tách riêng sức của độ phổ biến, encoder và lịch sử sử dụng.
- B1 Popularity: luôn gợi ý 20 meme được dùng nhiều nhất.
- B2 Zero-shot: cosine giữa vector context và meme, không train.
- B3 Centroid: như mục 3.4, dùng một mình.
- B4 kNN: 50 context gần nhất bỏ phiếu cho meme.
**Nguồn:** src/baselines.py; configs/context_ab.yaml

### 4.4 Tham số và cách chọn
**Luận điểm:** Tham số và trọng số chỉ chọn trên A.
- Số epoch chọn bằng early stopping trên 15% bài gốc tách từ phần train; tốt nhất là 4-6 ở 14/15 lượt train, còn 1 lượt dừng ngay ở epoch 0. Bản cuối train cố định 5 epoch.
- Trọng số gộp chọn bằng tìm lưới "theo lượt gán" với bản 1 seed, rồi giữ nguyên cho bản 3 seed. kNN nhận trọng số 0.
- Khi so nhiều cấu hình, dùng chọn lồng nhau (chọn trên 4 fold, chấm trên fold còn lại) để tránh số lạc quan.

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

### 4.5 Môi trường chạy
**Luận điểm:** Chỉ bước chạy Qwen cần GPU.
- Encode bằng Kaggle T4, fp16, hết 2.014 giây cho toàn bộ dữ liệu.
- Chạy lại trên CPU cho kết quả trùng Kaggle; riêng kNN lệch 0,001 trên A.
- Kiểm tra encoder: ví dụ chữ khớp công bố; ví dụ có ảnh lệch tới 0,037, chưa rõ nguyên nhân.
**Nguồn:** BAO_CAO_TIEN_DO.md mục 14, 15; KET_QUA_NGHIEM_THU.md mục 8
- Phiên bản: Python 3.13, PyTorch 2.11.0 (CUDA 13.0), Transformers 5.20.2, GPU Tesla T4.
**Nguồn bổ sung:** log trong vimemerec-01-encode.ipynb

---

## 5. Results and Analysis (Kết quả và phân tích)

### 5.1 So sánh với baseline
**Luận điểm:** Mô hình hơn popularity rõ trên A, nhưng chưa thấy khác biệt rõ trên B.
- Trên A: 0,0495 so với 0,0404, chênh +0,0091 [+0,0064; +0,0122], tức tăng tương đối khoảng 23%.
- Trên B: 86/200 so với 85/200, chênh +0,005 [-0,010; +0,025].
- Dùng một mình, không nguồn nào hơn popularity.
- Train giúp dual-encoder tăng so với zero-shot: 0,024 lên 0,031 trên A (chênh +0,0075 [+0,0034; +0,0119]), 0,015 lên 0,045 trên B (chênh +0,030 [+0,005; +0,060]). Cả hai khác biệt đều rõ.
- MRR@20 trên B là 0,155, thấp hơn popularity (0,160) một chút.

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
**Nguồn của CI:** outputs/context_ab/report/analysis.md

### 5.2 Ablation từng nguồn điểm
**Luận điểm:** Popularity là nền; dual-encoder tạo ra gần hết phần tăng thêm trên A.
- Ablation là bỏ từng phần để đo đóng góp; các trọng số còn lại giữ nguyên.
- Bỏ dual-encoder thì A còn 0,0412, gần bằng popularity.
- Bỏ popularity giảm mạnh nhất; bỏ centroid chỉ giảm 0,0008 trên A, B không đổi.

Bảng 6. Kết quả khi bỏ từng nguồn điểm

| Cấu hình | A | Chênh trên A [CI 95%] | B | Chênh trên B [CI 95%] |
|---|---|---|---|---|
| Đủ ba nguồn | 0,0495 | mốc | 0,430 | mốc |
| Bỏ dual-encoder | 0,0412 | -0,0083 [-0,0111; -0,0058] | 0,415 | -0,015 [-0,035; 0,000] |
| Bỏ centroid | 0,0487 | -0,0008 [-0,0015; -0,0002] | 0,430 | 0,000 [-0,015; +0,015] |
| Bỏ popularity | 0,0255 | -0,0240 [-0,0294; -0,0188] | 0,100 | -0,330 [-0,400; -0,260] |

**Nguồn:** outputs/context_ab/exp_dual/final_eval.md

### 5.3 Các cải tiến đã thử
**Luận điểm:** Trong các hướng chỉnh mô hình, chỉ trung bình 3 seed được giữ lại, vì ổn định chứ không vì điểm cao hơn rõ.
- Thêm chữ và mô tả meme: chưa thấy khác biệt rõ. Có thể do mô tả quá chung: 89% câu tình huống có từ "hài hước".
- Dành 2 trong 20 chỗ cho dual-encoder: tăng rõ trên A nhưng B mất 1 query, nên không bật.
- Tham số: learning rate 0,003 và temperature 0,02 làm kết quả kém đi rõ.
- Reranker đọc cùng lúc context và từng meme để xếp lại 100 ứng viên. Hướng này không đạt điều kiện đặt trước là CI trên A nằm trên 0.
- Hạng trung vị của đáp án theo reranker là 36 (A) và 31 (B); theo mô hình hiện tại là 20 và 5.
- Loss mới: coi các bản gần trùng của đáp án là mẫu đúng, và hiệu chỉnh theo độ phổ biến (logQ). Cả hai đều chưa thấy khác biệt rõ.
- Học vẹt có thật: từ epoch 5 lên 15, Hit@20 trên dữ liệu đã train tăng từ 0,098 lên 0,721, còn trên dữ liệu mới giảm từ 0,031 xuống 0,019 (dual-encoder dùng riêng, 4 fold, 1 seed).
- Dropout, weight decay, trung bình trọng số và giảm learning rate dần không hơn việc chỉ giảm từ 5 xuống 4 epoch. Mức hơn của 4 epoch rất nhỏ, nên bản cuối giữ 5 epoch.

Bảng 7. Các cải tiến đã thử

| Hướng | Mốc so sánh | Chênh trên A [CI 95%] | Chênh trên B [CI 95%] | Quyết định |
|---|---|---|---|---|
| Ảnh + chữ + mô tả meme | 1 seed | -0,0003 [-0,0022; +0,0017] | +0,005 [0,000; +0,015] | Không dùng |
| Dành 2 chỗ cho dual-encoder | 1 seed | +0,0048 [+0,0027; +0,0070] | -0,005 [-0,015; 0,000] | Không bật |
| Trung bình 3 seed | 1 seed | +0,0003 [-0,0009; +0,0015] | 0,000 [-0,015; +0,015] | Dùng |
| Dò tham số, chọn lồng nhau | 1 seed | -0,0002 [-0,0015; +0,0012] | +0,005 [0,000; +0,015] | Giữ bản gốc |
| Reranker, chọn lồng nhau | 3 seed | +0,0012 [-0,0003; +0,0027] | +0,010 [0,000; +0,025] | Không dùng |
| Bản gần trùng là mẫu đúng | 3 seed | +0,0002 [-0,0007; +0,0011] | không chấm | Không dùng |
| Hiệu chỉnh logQ | 3 seed | +0,0006 [-0,0010; +0,0023] | không chấm | Không dùng |
| 4 epoch thay vì 5, chọn lồng nhau | 3 seed, 5 epoch | +0,0017 [+0,0002; +0,0032] | không chấm | Giữ 5 epoch |
| Chống học vẹt, chọn lồng nhau trong 9 cấu hình | 3 seed, 5 epoch | +0,0009 [-0,0004; +0,0022] | không chấm | Không dùng |
| Fine-tune LoRA cho encoder | 3 seed | [CHỜ KẾT QUẢ] | không chấm | [CHỜ KẾT QUẢ] |

Dò tham số chọn theo lượt gán; các dòng chọn lồng nhau khác chọn theo trung bình đều. Mốc "3 seed" dùng early stopping (0,0495); mốc "3 seed, 5 epoch" train đủ 5 epoch như bản cuối (0,0502).

**Nguồn:** outputs/context_ab/exp_meme_text/results.md; exp_slots/results.md; exp_dual/results.md; exp_rerank/results.md (cùng thư mục); BAO_CAO_TIEN_DO.md mục 16-18, 21-23

### 5.4 Kết quả theo độ phổ biến
**Luận điểm:** Mô hình gần như chỉ trúng meme phổ biến.
- 84/86 lần trúng trên B là meme dùng từ 12 lần.
- Với meme dùng 0-5 lần, B trúng 0/98. Nhóm 0-2 lần chiếm 84% lượt của A nhưng gần như không trúng.
- Gợi ý cho 200 query B chỉ dùng 69 meme khác nhau. 10 meme có mặt ở ít nhất 90% query và chiếm một nửa số chỗ, nên danh sách gần như giống nhau với mọi context.

![Hình 3. Hit@20 của mô hình cuối theo số lần meme đúng có trong train](figures/hinh_3_do_pho_bien.png)

Bảng 8. Kết quả của mô hình cuối theo số lần meme đúng có trong train

| Số lần | Tỷ trọng ở A | Hit@20 trên A | Trúng trên B |
|---|---|---|---|
| 0 | 55,2% | 0,000 | 0/3 |
| 1-2 | 29,0% | 0,001 | 0/63 |
| 3-5 | 8,4% | 0,019 | 0/32 |
| 6-11 | 3,7% | 0,309 | 2/14 |
| Từ 12 | 3,8% | 0,963 | 84/88 |

**Nguồn:** outputs/context_ab/exp_dual/final_eval.md; BAO_CAO_NHANH_3_HUONG.md mục 6; outputs/context_ab/report/cases.npz

### 5.5 Phân tích lỗi
**Luận điểm:** Mô hình trúng khi đáp án là sticker phổ biến, và trượt khi câu trả lời là một câu đùa riêng cho context.
- Bảng 9 cho thấy điểm số đi theo độ phổ biến của đáp án: nhóm reaction trúng 65%, vì 69% đáp án là meme dùng từ 12 lần. Nhóm mockery trúng 0/14, vì không đáp án nào thuộc loại phổ biến.
- Query có chữ ở root trúng nhiều hơn query không có chữ (0,483 so với 0,357), nhưng CI chồng nhau và popularity cũng chênh tương tự. Chưa thể nói là nhờ chữ.

Bảng 9. Kết quả của mô hình cuối trên B theo nhóm

| Nhóm | Số query | Đáp án dùng từ 12 lần | Popularity trúng | Mô hình cuối trúng | Hit@20 [CI 95%] |
|---|---|---|---|---|---|
| humor | 128 | 39% | 49 | 51 | 0,398 [0,312; 0,484] |
| reaction | 49 | 69% | 33 | 32 | 0,653 [0,510; 0,776] |
| mockery | 14 | 0% | 0 | 0 | 0,000 |
| Chức năng khác | 9 | 44% | 3 | 3 | 0,333 [0,000; 0,667] |
| Root có chữ | 116 | 47% | 55 | 56 | 0,483 [0,388; 0,569] |
| Root không có chữ | 84 | 39% | 30 | 30 | 0,357 [0,250; 0,464] |

Bảng 10. Tám trường hợp điển hình (tóm tắt bằng lời). "Hạng" là hạng của đáp án trong 7.034 meme; trúng khi hạng không quá 20.

| Trường hợp | Loại | Context tóm tắt | Meme đúng | Hạng: mô hình / popularity / dual | Lý do (cần người làm báo cáo đọc lại) |
|---|---|---|---|---|---|
| 1 | Đúng, meme phổ biến | Tin gây cười về cuộc cãi nhau vì con bò trên lon nước là đực hay cái | Bảng sticker cười chảy nước mắt, dùng 44 lần | 1 / 2 / 4 | Đáp án vừa phổ biến vừa hợp không khí gây cười |
| 2 | Đúng, popularity sai | Hai ảnh soi gương, hỏi màu nào đẹp hơn | Bảng sticker mặt cười, dùng 11 lần | 14 / 27 / 31 | Điểm từ context kéo đáp án từ hạng 27 lên 14. Trên B chỉ có 2 trường hợp như vậy |
| 3 | Đúng nhờ khớp chủ đề | Ảnh quân sự với chữ nói đàm phán bế tắc, bài nhắc tới chiến tranh thế giới | Tượng Nữ thần Tự do và đoàn khí cầu chiến tranh, dùng 16 lần | 3 / 13 / 2 | Dual-encoder khớp được chủ đề chiến tranh giữa hai ảnh |
| 4 | Sai, meme hiếm | Ảnh chuột cầm súng, đòi đưa ảnh mập nhất trong máy | Ảnh chuột thách "vào đây mà ăn", dùng 1 lần | 1127 / 1695 / 60 | Dual-encoder xếp khá cao, nhưng popularity và centroid kéo xuống |
| 5 | Sai, popularity đúng | Trang truyện tranh căng thẳng, không có chữ kèm bài | Bảng sticker mèo xanh đổ mồ hôi, dùng 12 lần | 48 / 20 / 6890 | Dual-encoder xếp đáp án gần cuối, đẩy nó ra khỏi top 20. Trên B chỉ có 1 trường hợp như vậy |
| 6 | Sai, context thiếu chữ | Phi hành gia cầm bảng nói không thấy Chúa, chữ chỉ nằm trong ảnh | Người đội mũ thần tài đang nhảy, dùng 7 lần | 68 / 78 / 1568 | Câu đùa cần hiểu chữ trong ảnh và liên hệ "thần"; mô hình không nối được |
| 7 | Sai, gợi ý vẫn hợp lý | Tranh và ảnh núi khói có hình dễ liên tưởng, chú thích đùa | Biển "lưu ý" bị che chữ thành câu đùa, dùng 4 lần | 317 / 252 / 5034 | Các sticker cười được gợi ý vẫn hợp, nhưng chỉ meme thực tế được tính đúng |
| 8 | Sai, hiểu nhầm ý định | Bài hỏi chiều cao, bình luận cha trả lời một con số vô lý | Chó nhìn nghi ngờ, nhãn mockery, dùng 4 lần | 378 / 187 / 3234 | Người trả lời đang chế giễu, còn mô hình gợi ý các sticker cười chung chung |

- Tám trường hợp được chọn có chủ đích để minh hoạ từng loại, không phải mẫu ngẫu nhiên.
**Nguồn:** outputs/context_ab/report/analysis.md và cases.npz; scripts/report_analysis.py. Ảnh để đối chiếu: outputs/context_ab/report/ca_dien_hinh.png (không đưa lên git). Thứ tự query B từ 0: 75, 49, 98, 57, 73, 7, 80, 46.
**Trạng thái:** đủ dữ liệu, [CẦN XÁC NHẬN: cột lý do]

### 5.6 Phần mở rộng: meme cùng bài gốc
**Luận điểm:** Đây là cải tiến lớn nhất trên A, nhưng có điều kiện.
- Trên A: 0,0495 lên 0,0801, chênh +0,0306 [+0,0221; +0,0409]. Số chỗ tối đa là 10, chọn lồng nhau.
- Chỉ 54% lượt của A có ứng viên cùng bài gốc. Nhóm này tăng từ 0,0390 lên 0,0952; nhóm còn lại không đổi.
- Trên B: 88/200 so với 86/200, chênh +0,010 [0,000; +0,025]. Chưa thấy khác biệt rõ.
- Meme gặp 1-2 lần tăng từ 0,0007 lên 0,0408. Đổi lại, meme từ 12 lần giảm từ 0,9633 xuống 0,9501.
- Con số 0,0801 không phải dự đoán cho 100 context ẩn, vì chưa biết bài gốc của chúng có trong A không.

Bảng 11. Kết quả của luật cùng bài gốc

| Số chỗ tối đa | A | Chênh trên A [CI 95%] | B |
|---|---|---|---|
| 0 (mô hình cuối) | 0,0495 | mốc | 86/200 |
| 1 | 0,0643 | +0,0148 [+0,0105; +0,0195] | không chấm |
| 5 | 0,0763 | +0,0268 [+0,0193; +0,0357] | không chấm |
| **10** | **0,0801** | **+0,0306 [+0,0221; +0,0409]** | **88/200** |

**Nguồn:** outputs/context_ab/exp_same_root/a.md và b.md

---

## 6. Conclusion (Kết luận)

### 6.1 Tổng kết
**Luận điểm:** Học từ context có ích, nhưng mức tăng nhỏ.
- Gộp ba nguồn điểm tăng Hit@20 trên A thêm 0,0091 so với popularity; trên B chưa thấy khác biệt rõ.
- Phần được train tạo ra gần hết mức tăng đó.
- Dùng lại meme cùng bài gốc tăng thêm 0,0306 trên A, khi bài gốc đã từng xuất hiện.
**Nguồn:** phần 5

### 6.2 Hạn chế
**Luận điểm:** Có giới hạn ảnh hưởng tới độ tin cậy.
- B chỉ có 200 query và đã được chấm nhiều lần, nên không còn là tập kiểm tra hoàn toàn mới.
- Mô hình gần như không gợi ý đúng được meme hiếm, và gợi ý gần giống nhau cho mọi context.
- Luật cùng bài gốc phụ thuộc vào việc bài gốc có trong A. Các mức số chỗ được nêu sau khi đã xem một lượt đo thử trên A.
- Thí nghiệm về chữ trên meme, dành chỗ và dò tham số chỉ chạy 1 seed; chưa đo riêng đóng góp của ảnh và chữ trong context.
**Nguồn:** KET_QUA_NGHIEM_THU.md mục 8, 9

### 6.3 Hướng phát triển
**Luận điểm:** Nên nhắm vào meme ít gặp.
- Fine-tune encoder bằng LoRA, tức chỉ train thêm một số ít tham số. Đang thử nghiệm [CHỜ KẾT QUẢ].
- Tách sticker cảm xúc khỏi meme có nội dung riêng, vì hai loại cần cách gợi ý khác nhau.
- Dùng nội dung câu trả lời (có ở 44% lượt của A) làm tín hiệu phụ khi train.
- Dùng nhãn target, stance, function để giải thích gợi ý.
**Nguồn:** KE_HOACH_HUONG_4.md; BAO_CAO_TIEN_DO.md mục 21

---

# Phụ lục làm việc (không đưa vào báo cáo)

## Việc còn thiếu

| Việc | Phần | Bắt buộc theo đề? | Cách làm |
|---|---|---|---|
| Thông tin cá nhân | Đầu báo cáo | Có | Người làm báo cáo tự điền |
| Xác nhận thống kê ViMemeShift | 2.2 | Đã xong 23/12/2026 | Bảng 2 đã đếm lại từ nhãn cuối trên Meme Lab |
| Ví dụ quan sát khi gán nhãn | 2.2 | Có | Người gán nhãn tự viết 2-3 ví dụ |
| Đọc lại lý do của 8 trường hợp | 5.5 | Có, sẽ bị hỏi khi vấn đáp | Mở ca_dien_hinh.png, sửa cột lý do theo ý mình |
| Đếm lại số sticker trong 25 meme phổ biến nhất | 2.3 | Không | Xem bằng mắt |
| Xác nhận luật cùng bài gốc được phép | 3.7, 5.6 | Cần trước khi nộp bài thi | Hỏi giảng viên |
| Kết quả LoRA | 5.3, 6.3 | Không | Chấm lora_out.zip bằng scripts/exp_lora.py; không kịp thì bỏ dòng này khỏi Bảng 7 |
| Ablation bỏ ảnh hoặc bỏ chữ của context | 5.2 | Không, đề ghi "nếu có" | Encode lại trên Kaggle; nếu không kịp thì giữ ở phần hạn chế |

## Chỗ lệch giữa các nguồn

| Nội dung | Các giá trị | Cách xử lý trong khung |
|---|---|---|
| kNN trên A | 0,024 (results.md) và 0,025 (BAO_CAO_TIEN_DO.md mục 15) | Dùng 0,024 theo file kết quả gốc |
| Gộp điểm 1 seed, A theo lượt gán | 0,370 (chọn trọng số lồng nhau) và 0,371 (trọng số cố định) | Bảng 5 dùng 0,370 |
| Gộp điểm 1 seed trên A | 0,0494 (lồng nhau) và 0,0492 (cố định) | Bảng 7 so với bản cố định 0,0492 |
| Tỷ trọng meme dùng từ 12 lần ở A | 3,8% (đếm trong phần train của fold) và khoảng 5% (BAO_CAO_TIEN_DO.md mục 14) | Dùng 3,8%, cùng cách đếm với Bảng 8 |
| Trạng thái reranker | "Đang chờ chạy" (KET_QUA_NGHIEM_THU.md) và đã có kết quả (BAO_CAO_TIEN_DO.md mục 18) | Dùng kết quả đã chạy |
| Nhãn function của B | humor 128 (gói dữ liệu B) và 129 (file Excel) | Dùng 128 theo gói dữ liệu chính thức |
