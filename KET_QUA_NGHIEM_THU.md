# ViMemeRec: kết quả đã nghiệm thu (22/12/2026)

> **BẢN NHÁP, chưa chốt.** Chờ có kết quả nhóm 3 rồi mới hoàn thiện. Chưa dùng để viết report.

Tài liệu nguồn để viết report. Chỉ ghi số đã chạy trên dữ liệu chính thức; không có số từ dữ liệu giả.

## 1. Kết luận chính

1. **Trên tập A, mô hình cuối hơn popularity có ý nghĩa thống kê:** Hit@20 0,0495 so với 0,0404, chênh +0,0091 [+0,0064–+0,0122], tức tăng tương đối khoảng 23%.
2. **Trên tập B, mô hình chỉ ngang popularity:** 86/200 so với 85/200, chênh +0,005 [−0,010–+0,025]. Không được viết là "tốt hơn trên B".
3. **Dual-encoder (contrastive) là phần tạo ra mức tăng trên A.** Bỏ nó đi, mô hình còn 0,0412, gần bằng popularity.
4. **Mô hình gần như không gợi ý được meme hiếm.** Meme gặp tối đa 2 lần chiếm 84% lượt dùng của A nhưng hầu như không trúng.

**Mô hình cuối (đề xuất, chờ chốt):** điểm = z(dual-encoder, trung bình 3 seed) + 2 × z(popularity) + 2 × z(centroid), lấy top 20.

## 2. Dữ liệu (cho phần Dataset Understanding)

| Mục | Context A | Context B (batch 139) |
|---|---|---|
| Vai trò | train và tra cứu | 200 query để đánh giá |
| Số dòng | 27.146 dòng nhãn, gộp còn 11.077 lượt dùng | 200 |
| Meme khác nhau (SHA-256) | 7.034 | 127, đều có trong A |
| Ảnh | 11.205 | 321 |

- Đuôi dài: 73% meme chỉ có 1 lượt dùng; meme phổ biến nhất có 72 lượt.
- Ở mức meme, mỗi query B có đúng 1 đáp án, nên Hit@20 bằng Recall@20.
- 140/200 context của B trùng y hệt một context trong A, nên bắt buộc phải lọc rò rỉ.
- Thiếu text ở B: 71 query không có parent, 89 query không có reply.
- Nhãn function ở B: humor 128, reaction 49, mockery 14, disagreement 4, agreement 3, unclear 1, information 1.

**A và B khác phân bố.** Popularity đạt 0,425 trên B nhưng chỉ 0,040 trên A. Meme dùng từ 12 lần trở lên chiếm 44% query B, chỉ khoảng 5% lượt dùng của A. Đề không nói 100 context ẩn giống tập nào, nên luôn báo cáo cả hai.

## 3. Phương pháp (cho phần Proposed Method)

| Thành phần | Chi tiết | Train? |
|---|---|---|
| Encoder | [Qwen3-VL-Embedding-2B](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B) (Apache-2.0), vector 2.048 chiều, fp16 | Đóng băng |
| Context | text root + parent, tối đa 2 ảnh; không dùng reply vì test ẩn không có | – |
| Meme | chỉ ảnh | – |
| Dual-encoder | adapter residual hạng 256 cho mỗi tháp, khoảng 2,1 triệu tham số, loss InfoNCE hai chiều, che negative trùng meme | Có |
| Popularity | log(1 + số lượt dùng trong train) | Đếm |
| Centroid | cosine với trung bình các context từng dùng meme đó | Tính trung bình |

Tham số train: lr 1e-3, temperature 0,05 (học được), batch 512, 64 negative ngẫu nhiên, 5 epoch cho bản cuối, seed 0, 1, 2.

## 4. Cách đánh giá (cho phần Experimental Setup)

- **Metric chính:** Hit@20 trên thư viện 7.034 meme, so khớp bằng SHA-256.
- **Chống rò rỉ:** bỏ 999 lượt của A có cùng bài gốc với một query B, còn 10.078 lượt (3.090 bài gốc).
- **Trên A:** cross-validation 5 fold, chia theo bài gốc. **Trên B:** train toàn bộ A đã lọc rồi chấm.
- **Hai cách tính trên A:** "đều" là mỗi lượt dùng tính như nhau; "theo lượt gán" là nhân với số người gán nhãn, gần với B hơn.
- **Chọn trọng số và tham số:** chỉ dựa trên A, chọn lồng nhau giữa các fold.
- **Khoảng tin cậy:** bootstrap 95%. Trên A lấy mẫu theo bài gốc. So sánh hai mô hình bằng paired bootstrap.

## 5. Kết quả chính (cho phần Results)

| Phương pháp | A, đều [CI 95%] | A, theo lượt gán | B [CI 95%] |
|---|---|---|---|
| B1 Popularity | 0,040 [0,035–0,046] | 0,351 | 0,425 [0,355–0,495] |
| B2 Zero-shot Qwen | 0,024 [0,020–0,028] | 0,022 | 0,015 [0,000–0,035] |
| B3 Centroid | 0,037 [0,033–0,042] | 0,230 | 0,230 [0,175–0,290] |
| B4 kNN (50 láng giềng) | 0,024 [0,021–0,029] | 0,068 | 0,090 [0,050–0,130] |
| Dual-encoder, 1 seed | 0,031 [0,026–0,037] | 0,046 | 0,045 [0,020–0,075] |
| Gộp điểm, 1 seed | 0,049 [0,044–0,055] | 0,371 | 0,430 [0,360–0,500] |
| **Gộp điểm, 3 seed (mô hình cuối)** | **0,050 [0,044–0,056]** | **0,373** | **0,430 [0,360–0,495]** |

- MRR@20 của mô hình cuối: A 0,0142 (popularity 0,0111); B 0,155 (popularity 0,160). Trên B, đáp án đúng nằm thấp hơn một chút so với popularity.
- Train contrastive giúp dual-encoder hơn zero-shot: 0,024 lên 0,031 trên A, 0,015 lên 0,045 trên B.
- Đứng một mình, dual-encoder vẫn thua popularity.

## 6. Ablation

### 6.1 Bỏ từng nguồn điểm (giữ nguyên trọng số còn lại)

| Cấu hình | A | Chênh so với mô hình cuối [CI 95%] | A, theo lượt gán | B |
|---|---|---|---|---|
| **Đủ ba nguồn** | 0,0495 | mốc | 0,373 | 0,430 |
| Bỏ dual-encoder | 0,0412 | −0,0083 [−0,0111–−0,0058] | 0,354 | 0,415 |
| Bỏ centroid | 0,0487 | −0,0008 [−0,0015–−0,0002] | 0,369 | 0,430 |
| Bỏ popularity | 0,0255 | −0,0240 [−0,0294–−0,0188] | 0,078 | 0,100 |

Popularity là nền, dual-encoder tạo phần tăng thêm, centroid đóng góp rất nhỏ.

### 6.2 Thêm chữ trên meme (nhóm 1)

Qwen3-VL-4B-Instruct đọc 7.034 meme: 4.794 meme có chữ, 56 câu trả lời (0,8%) không đọc được. So với mô hình gộp 1 seed:

| Meme encode bằng | A | Chênh [CI 95%] | B |
|---|---|---|---|
| **Chỉ ảnh** | 0,0492 | mốc | 0,430 |
| Ảnh + chữ | 0,0489 | −0,0003 [−0,0018–+0,0012] | 0,425 |
| Ảnh + chữ + mô tả | 0,0489 | −0,0003 [−0,0022–+0,0017] | 0,435 |
| Chỉ chữ + mô tả | 0,0483 | −0,0009 [−0,0027–+0,0009] | 0,435 |

Không cải thiện, nên không dùng. Cách giải thích khả dĩ, chưa kiểm chứng: 89% câu mô tả tình huống có từ "hài hước", nên khó phân biệt các meme.

### 6.3 Dành chỗ trong top 20 cho dual-encoder (nhóm 1)

| Số chỗ (1 seed) | A | Chênh [CI 95%] | B |
|---|---|---|---|
| **0** | 0,0492 | mốc | 0,430 |
| 1 | 0,0536 | +0,0044 [+0,0027–+0,0061] | 0,425 |
| 2 | 0,0540 | +0,0048 [+0,0027–+0,0070] | 0,425 |
| 4 | 0,0542 | +0,0050 [+0,0024–+0,0076] | 0,420 |
| 6 | 0,0535 | +0,0043 [+0,0013–+0,0073] | 0,400 |
| 10 | 0,0520 | +0,0028 [−0,0011–+0,0069] | 0,385 |

Với 3 seed và 2 chỗ: A 0,0557, B 0,425. Đây là đánh đổi: tăng ở A, giảm ở B. Mô hình cuối không bật.

### 6.4 Seed và tham số (nhóm 2)

| Mô hình gộp | A | Chênh [CI 95%] | B |
|---|---|---|---|
| **Gốc, seed 0** | 0,0492 | mốc | 0,430 |
| Seed 1 | 0,0486 | −0,0006 [−0,0025–+0,0013] | 0,425 |
| Seed 2 | 0,0485 | −0,0007 [−0,0025–+0,0011] | 0,425 |
| **Trung bình 3 seed** | 0,0495 | +0,0003 [−0,0009–+0,0015] | 0,430 |
| lr 3e-4 | 0,0489 | −0,0003 [−0,0017–+0,0012] | không chấm |
| lr 3e-3 | 0,0434 | −0,0059 [−0,0089–−0,0032] | không chấm |
| temperature 0,02 | 0,0434 | −0,0059 [−0,0089–−0,0032] | không chấm |
| temperature 0,10 | 0,0495 | +0,0003 [−0,0011–+0,0018] | 0,435 |
| hạng 64 | 0,0482 | −0,0010 [−0,0026–+0,0006] | không chấm |
| hạng 512 | 0,0479 | −0,0013 [−0,0030–+0,0004] | không chấm |

Dùng 3 seed để ổn định, không phải vì điểm cao hơn rõ. Chọn tham số lồng nhau cho 0,0491, không hơn bản gốc. Với lr 3e-3 và temperature 0,02, early stopping quay về epoch 0 ở cả 5 fold.

## 7. Trúng và trượt theo độ phổ biến (cho phần Error Analysis)

| Số lần meme đúng có trong train | Tỷ trọng ở A | Hit@20 trên A | Trúng trên B |
|---|---|---|---|
| 0 | 55,2% | 0,000 | 0/3 |
| 1–2 | 29,0% | 0,001 | 0/63 |
| 3–5 | 8,4% | 0,019 | 0/32 |
| 6–11 | 3,7% | 0,309 | 2/14 |
| Từ 12 | 3,8% | 0,963 | 84/88 |

Trên B, 84 trong 86 lần trúng là meme phổ biến.

## 8. Giới hạn cần nói thẳng trong report

- B đã được chấm nhiều lần qua các thí nghiệm nên không còn là tập test hoàn toàn mới. Ý tưởng tính A "theo lượt gán" cũng nảy sinh sau khi thấy A và B khác nhau.
- B chỉ có 200 query: chênh 1 query là 0,005, không đủ để phân biệt các mô hình gần nhau.
- Mỗi cấu hình ở 6.2 và phần dò tham số chỉ chạy 1 seed.
- Kiểm tra encoder: ví dụ chữ của model card khớp (0,8159 so với 0,8160). Ví dụ có ảnh lệch tới 0,037 ở độ phân giải đang dùng, chưa xác nhận được nguyên nhân.

## 9. Chưa nghiệm thu, không đưa vào report như kết quả

| Việc | Trạng thái |
|---|---|
| Reranker Qwen3-VL-Reranker-2B (nhóm 3) | Có code, đang chờ chạy Kaggle. Trần nếu xếp lại hoàn hảo top 100: A 0,098, B 0,520 |
| Fine-tune encoder bằng LoRA | Chưa làm, ghi ở hướng phát triển |
| Ablation bỏ ảnh hoặc bỏ chữ của **context** | Chưa làm, cần encode lại trên Kaggle |
| 5–10 ca đúng và sai điển hình | **Chưa làm, report bắt buộc có** |

## 10. Nguồn số liệu

| Mục | File trong `outputs/context_ab/` | Lệnh tạo lại |
|---|---|---|
| 5 (baseline, 1 seed) | `train_context_ab/results.md` | `scripts/train_context_ab.py` |
| 5 (3 seed), 6.1, 7 | `exp_dual/final_eval.md` | `scripts/eval_final_model.py` |
| 6.2 | `exp_meme_text/results.md` | `scripts/exp_meme_text.py` |
| 6.3 | `exp_slots/results.md` | `scripts/exp_slots.py` |
| 6.4 | `exp_dual/results.md` | `scripts/exp_dual_tuning.py` |

- Trọng số mô hình cuối: `final/dual_s0.pt`, `dual_s1.pt`, `dual_s2.pt`.
- "Gộp điểm, 1 seed" có thể ghi 0,0494 hoặc 0,0492 trên A (theo lượt gán: 0,370 hoặc 0,371). Số đầu chọn trọng số lồng nhau theo từng fold, số sau dùng trọng số cố định. Các bảng ablation dùng 0,0492.
- Phân tích dữ liệu chi tiết: `BAO_CAO_CONTEXT_AB.md`. Nhật ký đầy đủ: `BAO_CAO_TIEN_DO.md`.
