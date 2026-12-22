# ViMemeRec: báo cáo nhanh kết quả 3 hướng cải tiến theo tiêu chí thi

Ngày 22/12/2026. Tiêu chí lấy từ `Detail_Final_KHDL.pdf` (gọi là Đề) và `KHDL_Final.pdf` (Slide).

## 1. Kết luận

- **Mô hình đem đi thi (đề xuất):** gộp điểm dual-encoder trung bình 3 seed + 2 × popularity + 2 × centroid.
- **Trong 3 hướng, chỉ có trung bình 3 seed được đưa vào mô hình**, vì nó ổn định hơn chứ không phải vì điểm cao hơn rõ. Các hướng còn lại chưa đủ bằng chứng hoặc phải đánh đổi.
- **Dự kiến trên 100 context ẩn:** khoảng 43 câu trúng nếu đề giống tập B, khoảng 5 câu nếu giống tập A. Đề không cho biết giống tập nào.
- **Còn thiếu trước ngày thi:** chương trình tạo file nộp chưa nối với mô hình 3 seed (mục 5).

## 2. Các tiêu chí và ý nghĩa

Điểm cuối kỳ = 0,3 × Annotation + 0,4 × Hidden + 0,3 × Oral (Đề §2.3).

| Tiêu chí | Nghĩa là gì | Trọng số |
|---|---|---|
| **T1. Recall@20** (Đề §6.3) | Mỗi context có đúng 1 meme đáp án. Đáp án nằm ở bất kỳ vị trí nào trong 20 gợi ý thì được 1, không thì 0. Điểm là trung bình trên 100 context | 40% |
| **T2. File nộp hợp lệ** (Đề §5.4) | Đủ 100 context, mỗi context đúng 20 meme khác nhau, hạng 1–20 liên tục, giữ nguyên tên file. Sai thì giảng viên xử lý theo quy định riêng | Điều kiện để có T1 |
| **T3. Đúng luật** (Đề §5.3) | Chỉ dùng meme trong thư viện, không sửa ảnh, không dùng đáp án ẩn | Điều kiện để có T1 |
| **T4. Kịp 1 tiếng** (Đề §7) | Nhận 100 context, chạy mô hình và nộp trên AI Challenge trong 1 tiếng | Điều kiện để có T1 |
| **T5. Tái lập được** (Đề §4.3–4.4) | Có mã nguồn và trọng số để chạy lại ra đúng kết quả, ghi rõ nguồn model | Mã nguồn được kiểm tra ở Oral |
| **T6. Báo cáo và vấn đáp** (Slide 26) | Trình bày bài toán, kiến trúc, cách train và xếp hạng, baseline và phân tích lỗi, giải thích code | 30% |
| **T7. Annotation** (Đề §3) | Chất lượng nhãn 200 cặp ViMemeShift | 30% |

- **Vị trí trong top 20 không ảnh hưởng T1.** Trúng ở hạng 1 hay hạng 20 đều được 1 điểm.
- **Quy đổi:** trúng thêm 1 trong 100 context là Recall@20 tăng 0,01. Nếu điểm Hidden bằng Recall@20 × 100 thì được thêm 0,4 điểm cuối kỳ. Đề chỉ nói "chuẩn hoá về thang 100", nên đây là giả định.
- **T7 không liên quan tới 3 hướng này** và không được đánh giá trong báo cáo.

## 3. T1: ba hướng thay đổi Recall@20 bao nhiêu

Đơn vị là **số câu trúng trên 100 context**. Tập A có 10.078 lượt, tập B có 200 câu. Ngoặc vuông là khoảng tin cậy 95%; nếu khoảng này chứa 0 thì chưa thể nói là khác biệt thật.

| Mô hình | A | B |
|---|---|---|
| Popularity (luôn gợi ý 20 meme phổ biến nhất) | 4,0 | 42,5 |
| Gộp điểm, 1 seed (trước cải tiến) | 4,9 | 43,0 |
| **Gộp điểm, 3 seed (đề xuất)** | **5,0** [4,4; 5,6] | **43,0** [36,0; 49,5] |

So với popularity, mô hình đề xuất hơn rõ trên A (+0,9 câu [0,6; 1,2]) nhưng chỉ **ngang bằng trên B** (+0,5 câu [−1,0; +2,5]).

| Hướng | Thay đổi trên A | Thay đổi trên B | Quyết định |
|---|---|---|---|
| **1.1** Thêm chữ và mô tả của meme | −0,03 [−0,22; +0,17] | +0,5 [0; +1,5] | Không dùng: chưa thấy cải thiện |
| **1.2** Dành 2 trong 20 chỗ cho dual-encoder | **+0,48 [+0,27; +0,70]** | −0,5 [−1,5; 0] | Không bật: tăng ở A, giảm ở B |
| **2.1** Trung bình 3 seed | +0,03 [−0,09; +0,15] | 0 [−1,5; +1,5] | **Dùng**, để bớt phụ thuộc may rủi |
| **2.2** Dò tham số (máy tự chọn) | −0,01 [−0,12; +0,10] | +0,5 [0; +1,5] | Giữ tham số gốc |
| **3.1** Reranker trên 100 ứng viên | +0,12 [−0,03; +0,27] | +1,0 [0; +2,5] | Không dùng: chưa đạt điều kiện đặt trước |
| **3.2** Fine-tune LoRA cho encoder | – | – | Chưa làm |

Hướng 1 và 2 so với mô hình 1 seed; hướng 3 so với mô hình 3 seed. Ở mục 2.2 và 3.1, số trên A là ước lượng chọn lồng nhau: chọn cấu hình trên 4 fold rồi chấm fold còn lại. Mục 1.2 đo theo cách này vẫn hơn rõ trên A (+0,43 [+0,18; +0,68]), nhưng khi đó máy chọn 4 chỗ trên toàn A và B giảm 1,0 câu.

**Dự kiến khi thi:** chỉ riêng may rủi của việc bốc 100 câu đã làm kết quả dao động trong khoảng 33–53 câu nếu giống B, 1–10 câu nếu giống A. Khoảng này lớn hơn nhiều so với tác động của mọi hướng ở trên.

## 4. Từng hướng đáp ứng các tiêu chí còn lại

| Tiêu chí | Hướng 1: chữ trên meme, dành chỗ | Hướng 2: 3 seed, tham số | Hướng 3: reranker |
|---|---|---|---|
| **T2. File hợp lệ** | Không ảnh hưởng | **Đã thử:** file từ mô hình 3 seed cho 200 câu B (4.000 dòng) hợp lệ; chấm lại từ file ra đúng 86/200 | Không ảnh hưởng |
| **T3. Đúng luật** | Chỉ đọc ảnh, không sửa ảnh | Đạt | Không gửi đáp án lên Kaggle |
| **T4. Kịp 1 tiếng** | Chữ trên meme làm trước được; dành chỗ gần như không tốn thời gian | Tính điểm và ghi file cho 200 câu hết 0,8 giây trên CPU, chưa kể bước Qwen đọc context | Thêm khoảng 15 phút trên 2 GPU |
| **T5. Tái lập** | Tag `nhom-1` | Tag `nhom-2`, đủ 3 file trọng số | Tag `nhom-3-reranker` |

**T3, context phải mới:** 999 lượt của A có cùng bài gốc với câu hỏi B đã bị bỏ khỏi dữ liệu train. Nhờ vậy điểm trên B không bị cao giả do mô hình đã thấy bài đó.

### T6: dùng 3 hướng này khi vấn đáp

| Nội dung bị hỏi (Slide 26) | Trả lời bằng kết quả nào |
|---|---|
| Hiểu bài toán, dataset | 73% meme chỉ xuất hiện 1 lần. A và B khác phân bố, nên popularity được 42,5 trên B mà chỉ 4,0 trên A |
| Kiến trúc | Qwen3-VL-Embedding-2B đóng băng, thêm dual-encoder nhỏ được train, rồi cộng với popularity và centroid |
| Training và ranking | Hướng 2: learning rate 3e-3 và temperature 0,02 làm mô hình kém đi ngay từ epoch đầu, nên giữ 1e-3 và 0,05 |
| Baseline, kết quả | Bỏ dual-encoder thì A giảm từ 5,0 xuống 4,1: phần tự train tạo ra gần hết mức hơn popularity |
| Phân tích lỗi | 84/86 câu trúng ở B có đáp án là meme đã dùng từ 12 lần trở lên. Với đáp án dùng 0–5 lần, B trúng 0/98 |
| Lựa chọn thiết kế | Hướng 3: xét các câu có đáp án trong 100 ứng viên, reranker xếp đáp án ở hạng trung vị 36 (A) và 31 (B), còn mô hình hiện tại là 20 và 5. Vì vậy không thay |

**Câu dễ bị hỏi xoáy:** *"Sao không lấy reranker khi nó hơn cả ở A lẫn B?"* Vì cách tốt nhất được chọn sau khi thử 9 cách trên chính A. Đo công bằng thì khoảng tin cậy còn chứa 0, và trên B chỉ hơn 2 câu trong 200.

## 5. Tình trạng sẵn sàng cho ngày thi

| Việc | Tình trạng |
|---|---|
| Mô hình, trọng số, kết quả 3 hướng | Xong |
| Bộ kiểm tra file nộp | Xong, đã thử với mô hình thật |
| `src/predict.py` (tạo file nộp) | **Chưa dùng được:** đang đọc định dạng 1 mô hình cũ, chưa nối với 3 seed |
| Notebook ngày thi và diễn tập 1 tiếng | **Chưa có.** Lượt chạy nền trên Kaggle hôm nay xếp hàng gần 30 phút, nên phải mở sẵn phiên GPU trước giờ thi |
| File popularity dự phòng khi mất GPU | **Phải tạo lại**, file cũ không còn trên máy |
| 5–10 ví dụ đúng và sai cho báo cáo | Chưa làm |

## 6. Giới hạn

- Tập B đã được chấm nhiều lần, nên không còn là tập kiểm tra hoàn toàn mới.
- B chỉ có 200 câu: hơn kém 1–2 câu không đủ để phân biệt hai mô hình.
- Mô hình thiên về meme phổ biến: cho 200 câu B, nó chỉ dùng 69 meme khác nhau trong thư viện 7.034 meme.

Số liệu đầy đủ: `BAO_CAO_TIEN_DO.md` mục 16–18.
