# Tờ ghi nhớ (đọc 5 phút trước khi vào)

## Nói trong 1 phút
> Bài toán của em là gợi ý 20 meme để trả lời một hội thoại tiếng Việt. Em dùng Qwen3-VL-Embedding-2B đóng băng để đổi chữ và ảnh thành vector, rồi train thêm hai adapter nhỏ bằng InfoNCE. Điểm này được cộng với độ phổ biến của meme và độ giống với các context cũ. Trên tập A, mô hình hơn cách luôn chọn meme phổ biến khoảng 23%, và khoảng tin cậy không chứa 0. Trên tập B, mô hình trúng 86/200 so với 85/200, nên em chưa kết luận được là tốt hơn. Điểm yếu lớn nhất là meme hiếm.

## Nếu được hỏi về loss mới và Pareto
> Ngoài InfoNCE, em đã thử cộng thêm ba loss đoán function, stance và target. Bản tốt nhất chỉ tăng 0,0008 và khoảng tin cậy chứa 0, nên em không dùng. Lý do có khả năng nhất là encoder đóng băng, vector context chứa ít thông tin về nhãn. Em cũng thử MGDA, một cách tối ưu Pareto khi train, và kết quả kém hơn. Pareto có ích hơn ở bước chọn mô hình: nó cho thấy em đang đánh đổi giữa meme phổ biến và meme hiếm.

## Công thức
- score = z(dual) + 2 × z(popularity) + 2 × z(centroid)
- f(x) = normalize(x + B A x), B khởi tạo bằng 0
- popularity = log(1 + số lượt dùng)
- InfoNCE: đạo hàm theo điểm meme đúng là (p − 1)/τ (kéo), theo điểm meme sai là p/τ (đẩy)
- Loss đã thử: InfoNCE + λ_f × function + λ_s × stance + λ_t × target

## Số phải thuộc

| Nội dung | Số |
|---|---|
| Thư viện | 7.034 meme, 73,2% chỉ dùng một lần |
| Tập A | 27.146 dòng → 11.077 lượt → 10.078 sau lọc, 3.090 bài gốc |
| Tập B | 200 context, 140 trùng y hệt context trong A |
| Mô hình cuối | A 0,0495 · B 86/200 (0,430) |
| Popularity | A 0,0404 · B 85/200 (0,425) |
| Chênh trên A | +0,0091 [+0,0064; +0,0122] |
| Chênh trên B | +0,005 [−0,010; +0,025] |
| Bỏ dual-encoder | A còn 0,0412 |
| Bỏ popularity | A còn 0,0255 · B còn 0,100 |
| Đáp án dùng từ 12 lần | trúng 96,3% trên A, 95,5% trên B |
| Đáp án dùng 0–5 lần | B trúng 0/98 |
| Luật cùng bài gốc | A 0,0801 · B 88/200 |
| Tham số train được | khoảng 2,1 triệu |
| Train | batch 512, lr 0,001, τ 0,05, 5 epoch, 3 seed |
| Gán nhãn | 200/200 cặp, 104 cặp có thay đổi |
| Qwen | 2,13 tỉ tham số; vision 24 lớp, 1.024 chiều; Qwen3 28 lớp, 2.048 chiều |
| Ảnh | ô 16 × 16, gộp 2 × 2, tối đa 392 token |
| Bảng điểm InfoNCE | 512 × 576; loss khi đoán ngẫu nhiên 6,30 |
| Số bước train | 20 bước mỗi epoch, 100 bước mỗi seed |
| Loss theo nhãn tốt nhất | +0,0008 [−0,0004; +0,0019], không dùng |
| MGDA không chuẩn hoá | −0,0023 [−0,0044; −0,0003] |
| Trường hợp 1 | hạng 4.371 trước khi train, hạng 4 sau khi train |

## Bảy câu không được nói
1. "Mô hình tốt hơn popularity trên B." → Chưa kết luận được.
2. "Em fine-tune Qwen." → Qwen đóng băng, chỉ train adapter.
3. "LoRA cải thiện kết quả." → Chưa có kết quả.
4. "Luật cùng bài gốc sẽ cho 0,08 lúc thi." → Tùy bài gốc của đề có trong A không.
5. "Đáp án của tập B hoàn toàn chưa bị động tới." → B đã được chấm nhiều lần.
6. "Thêm loss function, stance, target giúp mô hình tốt hơn." → Chưa kết luận được, khoảng tin cậy chứa 0.
7. "Mô hình của em là tối ưu Pareto." → Mô hình cuối chỉ train bằng InfoNCE. Pareto dùng để so các cấu hình.

## Khi không biết
> "Phần này em chưa đo. Nếu làm, em sẽ thử ... trên tập A và so khoảng tin cậy."
