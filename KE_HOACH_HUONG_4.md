# Kế hoạch hướng 4: dùng các meme đã xuất hiện dưới cùng bài gốc

Lập ngày 22/12/2026, 21:10. Chỉ mới đo và lập kế hoạch: chưa sửa `src/`, chưa train, chưa chạy Kaggle.

Ký hiệu: **[Đo]** là số đã chạy, **[Suy luận]** là kết luận rút ra từ đề hoặc số đo, **[Ước đoán]** là chưa có số đo.

## 1. Kết luận

- **Đổi hướng.** Prompt đề xuất fine-tune LoRA cho encoder. Số đo cho thấy có một tín hiệu mạnh hơn và rẻ hơn nhiều: **các meme mà người khác đã dùng để trả lời cùng một bài gốc**.
- **Kết quả đo trên A:** Recall@20 tăng từ 0,0495 lên 0,0763 khi dành tối đa 5 trong 20 chỗ cho các meme này (+0,0268 [+0,0193; +0,0357]). Không cần train, chạy bằng CPU.
- **Rủi ro lớn nhất:** chỉ có ích nếu context ẩn có bài gốc nằm trong A. Chưa ai xác nhận điều này.
- **Nếu không có bài gốc nào trùng,** kết quả giữ nguyên như mô hình 3 seed.
- **Việc thứ hai, nếu còn giờ:** thử cách train mới trên embedding có sẵn (CPU). **LoRA để sau kỳ thi**, vì không kịp (mục 4, Cổng 3).

## 2. Bằng chứng

### 2.1 Đo lại các số trong prompt [Đo]

| Phát hiện | Trong prompt | Đo lại |
|---|---|---|
| Số cụm ảnh gần trùng (dHash tối đa 10 bit) | 5.024, lớn nhất 32 bản | Khớp |
| Đáp án chưa gặp trong train nhưng cụm đã gặp | 36% | 35,9% |
| Trúng nếu biết đúng cụm | 0,994 | 0,9936 |
| Cộng popularity của cụm lúc chấm điểm | tốt nhất +0,0002 | +0,0002 [−0,0004; +0,0008] |
| Recall@20 khi đáp án gặp ít nhất 1 lần trong train | 0,1105 | 0,1105 [0,0990; 0,1225] |
| Reply có chữ | 44% | 44% |

**Gom nhầm:** xem bằng mắt 50 cặp sát ngưỡng (8–10 bit), cả 50 cặp đều cùng ảnh gốc. Có 3 cặp thuộc một mẫu nhiều ô chữ, chưa chắc phần chữ giống hệt. Ngoài ngưỡng (11–16 bit) bắt đầu có cặp khác chữ hoặc khác ảnh, nên giữ ngưỡng 10.

### 2.2 Hai số đo làm yếu hướng LoRA nhận biết cụm [Đo]

- **Negative giả ít hơn tưởng:** trong batch 512, chỉ 10,5% số dòng có ít nhất một bản gần trùng của đáp án bị coi là sai. Trung bình là 0,15 cột trên khoảng 575 cột. Sửa lỗi này khó tạo ra thay đổi lớn.
- **Top 20 gần như cố định:** 71% số chỗ thuộc về meme dùng từ 12 lần, 28% thuộc về meme dùng 6–11 lần. Trên A chỉ có 25 meme dùng từ 12 lần. Muốn thêm câu trúng, meme mới phải có tín hiệu đủ mạnh để chen vào.

### 2.3 Tín hiệu cùng bài gốc [Đo]

Cách đo: với mỗi lượt trong A, tìm các lượt khác cùng bài gốc nhưng **khác context** (khác parent). Meme của chúng được đưa lên đầu, phần còn lại lấy từ mô hình 3 seed. Mô hình 3 seed vẫn được train không có bài gốc đó.

| Số chỗ tối đa | A | Chênh với mô hình 3 seed [CI 95%] | Mỗi bài gốc tính bằng nhau | Theo lượt gán |
|---|---|---|---|---|
| 0 (3 seed) | 0,0495 | mốc | 0,0779 | 0,3726 |
| 1 | 0,0643 | +0,0148 [+0,0105; +0,0195] | 0,0862 | 0,3861 |
| 2 | 0,0700 | +0,0204 [+0,0152; +0,0262] | 0,0885 | 0,3895 |
| 5 | 0,0763 | +0,0268 [+0,0193; +0,0357] | 0,0901 | 0,3902 |
| 10 | 0,0801 | +0,0306 [+0,0221; +0,0409] | 0,0907 | **0,3925** |
| 20 | 0,0829 | +0,0333 [+0,0233; +0,0465] | 0,0910 | 0,3892 |

Để so sánh: thay đổi tốt nhất trong ba hướng trước là +0,0050 trên A.

**Đã kiểm tra xem có phải số ảo không:**
- **Không phải một lượt bị ghi hai lần.** Khi loại mọi cặp có parent hoặc reply gần giống nhau, mức tăng với 5 chỗ vẫn là +0,0266. Xem 14 ví dụ thì phần lớn là các người khác nhau dùng cùng meme dưới một bài.
- **Không do vài bài gốc lớn.** Bài gốc đóng góp nhiều nhất là 34 trong 287 lượt trúng thêm. Bỏ 3 bài lớn nhất, kết quả vẫn tăng từ 0,0502 lên 0,0721.
- **Trúng được meme hiếm.** Trong 287 lượt trúng thêm, 222 lượt có đáp án gặp tối đa 2 lần ngoài bài gốc đó. Mô hình hiện tại gần như không bao giờ trúng nhóm này.
- **Đổi lại rất ít:** với 5 chỗ, thêm 287 lượt và mất 17 lượt.

**Điều kiện áp dụng:** 54% lượt của A có context khác cùng bài gốc. Ở nhóm này, Recall@20 tăng từ 0,0390 lên 0,0882. 46% còn lại không đổi.

**Dấu hiệu từ B:** 166/200 query của B có bài gốc nằm trong A **[Đo]**. Nếu context ẩn được lấy cùng cách, đa số sẽ kích hoạt được luật này **[Suy luận]**. Tuy nhiên 118 query của B chính là lượt đã có trong A, còn đề nói context ẩn là "mới hoàn toàn". Vì vậy B không chứng minh được điều này.

## 3. Phương pháp

### 3.1 Phần chính: ứng viên cùng bài gốc

- **Đầu vào:** context mới, toàn bộ lượt dùng của A, danh sách xếp hạng của mô hình 3 seed.
- **Khoá bài gốc:** chữ của root (bỏ khác biệt hoa/thường, khoảng trắng) và SHA-256 của ảnh root. Parent giống hệt root thì coi như không có parent. Nếu root không có cả chữ lẫn ảnh thì không áp dụng.
- **Thứ tự ứng viên:** số lượt dùng dưới bài gốc đó, bằng nhau thì theo điểm của mô hình 3 seed.
- **Đầu ra:** tối đa s ứng viên đứng đầu, sau đó là danh sách 3 seed bỏ phần trùng, cắt ở 20.
- **Số chỗ dự kiến: s = 10.** Đây là mức cao nhất khi tính theo lượt gán và giữ được 92% mức tăng của s = 20. Con số này chọn sau khi đã nhìn bảng, nên Cổng 1 phải chọn lại bằng cách chọn lồng nhau.

Vì sao hợp lý: người xem cùng một bài cùng thấy một câu chuyện và thường dùng lại meme của nhau. Đây là content-based retrieval, một hướng được đề gợi ý ở §4.3.

**Có đúng luật không? [Suy luận]** Chỉ dùng dữ liệu train được phát và meme trong thư viện, nên không vi phạm Đề §5.3. Nếu một context ẩn trùng y hệt context trong A thì đó là tra lại đáp án, không phải gợi ý. Cần đếm riêng số này, và hỏi giảng viên trước khi dùng.

### 3.2 Phần phụ: cách train mới cho adapter

Ký hiệu: `f(c,m)` là cosine chia temperature, `P(c)` là các meme cùng cụm ảnh với đáp án trong batch.

| Thay đổi | Công thức | Nguồn và điều áp dụng |
|---|---|---|
| (a) Nhiều positive theo cụm | `−1/|P(c)| · Σ_{p∈P(c)} log( exp f(c,p) / Σ_a exp f(c,a) )` | [Supervised Contrastive Learning](https://arxiv.org/abs/2004.11362): nên đặt tổng ngoài log. Trên ImageNet, cách này đạt 78,7%, đặt trong log chỉ 67,4% |
| (b) Hiệu chỉnh logQ (làm mô hình học **cả** độ phổ biến) | `f(c,m) − log Q(m)` cho negative, `Q(m)` là tần suất meme trong train | [Correcting the LogQ Correction](https://arxiv.org/html/2507.09331v2): không đưa positive vào mẫu số và thêm trọng số `1 − P(p|c)`. Lợi ích không đều: Recall@20 trên Steam (chia theo thời gian) 0,1485 lên 0,1609, còn trên MovieLens thì giảm nhẹ |
| (c) Dùng reply khi train | Teacher thấy context và reply, student chỉ thấy context; thêm một loss kéo điểm của student về teacher | [Privileged Features Distillation](https://arxiv.org/abs/1907.05171): chỉ student được dùng lúc suy luận. Cần encode thêm reply trên Kaggle |

**Tài liệu cùng bài toán:** [Memes-as-Replies](https://arxiv.org/abs/2602.15842) (mới đọc abstract) cho biết mô hình ngôn ngữ khó phân biệt các câu trả lời gần nghĩa nhau, và thêm hình ảnh không làm kết quả tốt hơn. Điều này phù hợp với việc reranker và mô tả meme của ta không giúp được.

### 3.3 Phản biện và so sánh các hướng

| Hướng | Ủng hộ | Lý do mạnh nhất khiến nó thất bại | Quyết định |
|---|---|---|---|
| **Cùng bài gốc** | +0,0306 trên A với 10 chỗ, không cần train | Bài gốc của context ẩn có thể không nằm trong A | **Làm trước** |
| Train mới trên adapter (a, b, c) | Phần tự train tạo ra gần hết mức hơn popularity | Negative giả ít; đổi tham số trước đây không giúp | Làm nếu còn giờ, chỉ trên CPU |
| LoRA cho encoder | Encoder chưa được dạy bài toán này | Khoảng 10.000 cặp, 73% meme chỉ có 1 lượt; không kịp trước ngày thi | Để sau kỳ thi |

## 4. Các cổng thí nghiệm

### Cổng 0: đo lại dữ liệu (đã xong)
Kết quả ở mục 2. Script nằm trong thư mục tạm, nên Cổng 1 phải viết lại thành file trong repo.

### Cổng 1: luật cùng bài gốc (CPU, tối 22/12 đến trưa 23/12)
- **Trạng thái: đã xong tối 22/12, đạt điều kiện.** A 0,0801 (+0,0306 [+0,0221; +0,0409]) với 10 chỗ, B 88/200. Chi tiết ở `BAO_CAO_TIEN_DO.md` mục 20.
- **Giả thuyết:** luật ở mục 3.1 tăng Recall@20 trên A và không làm giảm B.
- **File:** tạo `src/same_root.py`, `scripts/exp_same_root.py`, `tests/test_same_root.py`. Test phải có: context trùng y hệt không được dùng, root rỗng không kích hoạt, không trùng SHA trong top 20, không có ứng viên thì danh sách giữ nguyên.
- **Lệnh:** `~/miniconda3/bin/python scripts/exp_same_root.py --config configs/context_ab.yaml`
- **Thời gian máy chạy:** khoảng 25 giây, dựa trên script tạm (23 giây).
- **Đi tiếp khi:** đạt đủ điều kiện ở mục 5.
- **Dừng khi:** số chạy lại không khớp mục 2.3 và không giải thích được, hoặc B thấp hơn 86/200.

### Cổng 1b: nối vào đường ngày thi (CPU, chiều 23/12 đến hết 24/12)
- **File:** thêm khoá bài gốc của A vào gói thi (`src/exam_bundle.py`), thêm tuỳ chọn bật/tắt trong `src/predict.py`, cập nhật `notebooks/04_ngay_thi.ipynb`.
- **Phải in ra khi chạy:** số context có bài gốc trong A, số context trùng y hệt, số danh sách bị thay đổi.
- **Lệnh kiểm tra:** `scripts/check_exam_pipeline.py --expect 86` khi tắt luật.
- **Đi tiếp khi:** tắt luật thì ra đúng 86/200, và toàn bộ test pass.

### Cổng 2: cách train mới trên adapter (CPU, chỉ khi Cổng 1b xong trước tối 24/12)
- **Trạng thái: đã xong 22/12, không đạt.** Loss tốt nhất chỉ hơn +0,0006 [−0,0010; +0,0023]. Giữ loss gốc, không làm phần (c). Chi tiết ở `BAO_CAO_TIEN_DO.md` mục 21.
- **Giả thuyết:** (a) hoặc (b) nâng nhóm meme gặp 3–11 lần, hiện trúng 0,107 trên A.
- **File:** thêm lựa chọn loss vào `src/dual_encoder.py`, tạo `scripts/exp_loss.py`. Mặc định giữ loss cũ.
- **Thời gian máy chạy:** 3 cấu hình (a, b, a+b) × 3 seed × 5 fold = 45 lượt train, khoảng 10 phút [Ước đoán]. Các lượt cũ mất khoảng 3–12 giây mỗi lượt, tính theo giờ ghi file.
- **Phần (c)** cần encode reply trên Kaggle, nên chỉ làm nếu (a) hoặc (b) có tín hiệu.
- **Dừng khi:** không cấu hình nào có CI trên 0, hoặc đến 20:00 ngày 24/12.

### Cổng 3: LoRA (Kaggle, sau kỳ thi)
- **Trạng thái: code sẵn sàng, chờ chạy Kaggle** (`notebooks/06_lora.ipynb`). Dùng loss gốc vì (a) không đạt ở Cổng 2.
- **Cấu hình khởi đầu:** hạng 32, alpha 32, các lớp `q_proj, k_proj, v_proj, up_proj, down_proj, gate_proj`, theo [repo Qwen3-VL-Embedding](https://github.com/QwenLM/Qwen3-VL-Embedding).
- **Công cụ:** [ms-swift](https://swift.readthedocs.io/en/v4.4/BestPractices/Embedding.html) hỗ trợ model này nhưng mỗi context chỉ được 1 positive. Muốn dùng (a) phải tự viết vòng lặp train.
- **Tham khảo:** [một bản LoRA cùng model gốc](https://huggingface.co/tomaarsen/ColQwen3-VL-Embedding-2B-vdr-lora) train 10.000 mẫu, 1 epoch hết 2,3 giờ, dùng bf16. T4 không có bf16, nên phải thử NaN với fp16 trước.
- **Thời gian [Ước đoán]:** encode cũ đạt khoảng 9 mục/giây. Giả sử train chậm hơn 4 lần, một epoch 20.000 mục mất khoảng 2,5 giờ trên 1 GPU. 5 fold × 2 epoch cộng encode lại là khoảng 28 giờ GPU, tức 14 giờ với 2 GPU, chưa kể bản cuối và lần chạy lỗi.
- **Thử trước 1 fold:** đo tốc độ, bộ nhớ, NaN. Dừng nếu fold đó không hơn adapter hiện tại.

## 5. Cách đánh giá và điều kiện thay mô hình

- **Metric chính (chốt trước Cổng 1): Recall@20 trên A, mỗi lượt tính bằng nhau.** Lý do: cùng thước đo với các báo cáo trước và không dựa vào giả định nào về context ẩn.
- **Báo cáo kèm:** theo lượt gán, mỗi bài gốc tính bằng nhau, chỉ đáp án đã gặp ít nhất 1 lần, và bảng theo số lần gặp. Luôn tách hai nhóm có và không có bài gốc trùng.
- **Chọn số chỗ:** chọn lồng nhau trên A trong các mức 1, 2, 3, 5, 10, theo cách "mỗi bài gốc tính bằng nhau", để vài bài gốc lớn không quyết định thay. Không xét mức 20 vì khi đó cả danh sách có thể bị thay hết.
- **B chỉ chấm một lần,** với cấu hình cuối. Khi chấm phải bỏ mọi lượt A có context trùng y hệt query.
- **Chỉ thay mô hình khi:** CI 95% của chênh lệch trên metric chính nằm trên 0 **và** B từ 86/200 trở lên.
- **Khi báo cáo phải nói rõ:** mức tăng này chỉ áp dụng cho context có bài gốc nằm trong A.

**Điều chỉnh kỳ vọng:** con số 0,0801 trên A không phải dự đoán điểm thi. Mức tăng thật phụ thuộc vào tỷ lệ context ẩn có bài gốc trong A. Tỷ lệ này chỉ biết được khi nhận đề, và đếm được ngay mà không cần đáp án.

## 6. Lịch đến 26/12

| Khi nào | Việc | Xong khi |
|---|---|---|
| Tối 22/12 | Commit phần `predict.py` đã kiểm tra; bắt đầu Cổng 1 | Có bảng kết quả từ script trong repo |
| 23/12 | **Ưu tiên nộp report.** Cổng 1 đạt thì thêm một dòng vào Results; không thì ghi vào hướng phát triển | Đã nộp report |
| 23/12 (sau khi nộp) và 24/12 | Cổng 1b; diễn tập notebook trên Kaggle T4 | Notebook chạy hết trên T4 thật |
| Tối 24/12 | Cổng 2 nếu còn giờ | Dừng lúc 20:00 |
| **24/12, 20:00** | **Dừng nghiên cứu, khoá mô hình đi thi** | Gói thi cuối đã tải lên Kaggle |
| 25/12 | Diễn tập đủ 1 tiếng, chuẩn bị vấn đáp | Có file nộp hợp lệ trong giờ |
| 26/12 | Thi | Mở sẵn phiên GPU trước giờ thi |

**Phương án dự phòng:** mô hình 3 seed, đã tạo được file nộp hợp lệ và chấm lại đúng 86/200 (kiểm tra lại ngày 22/12, 145 test pass). Phần này chưa chạy thử trên Kaggle T4.

## 7. Câu cần hỏi giảng viên

1. Context ẩn có thể là bình luận khác **dưới cùng một bài gốc** đã có trong Context A không? Đây là câu quan trọng nhất.
2. Nếu có, dùng các meme đã xuất hiện dưới bài gốc đó làm ứng viên có hợp lệ không?
3. Nếu một context ẩn trùng y hệt context trong A thì xử lý thế nào?
4. Thư viện ngày thi có đúng bằng 7.034 meme của Context A không?
5. Có thể cho xem trước định dạng file 100 context không?

Không có câu trả lời thì vẫn làm theo kế hoạch: luật chỉ kích hoạt khi thấy bài gốc trùng. Riêng context trùng y hệt thì không dùng đáp án cũ.
