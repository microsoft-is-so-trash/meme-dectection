# Tài liệu kỹ thuật ViMemeRec (ôn vấn đáp)

Đọc file này để hiểu hệ thống chạy thế nào và code nằm ở đâu. Câu hỏi mẫu ở [02_cau_hoi_tra_loi.md](02_cau_hoi_tra_loi.md), số cần nhớ ở [03_to_ghi_nho.md](03_to_ghi_nho.md).

## 1. Bài toán

- **Đầu vào:** một context gồm bài gốc (root), bình luận cha (parent, có thể trống) và ảnh của hai phần đó. Không được thấy câu trả lời.
- **Đầu ra:** 20 meme khác nhau, lấy từ thư viện 7.034 meme.
- **Chấm:** Recall@20. Mỗi context có một đáp án, nên đúng nếu đáp án nằm trong 20 gợi ý. Vì vậy Recall@20 bằng Hit@20.
- **Mốc ngẫu nhiên:** chọn bừa 20 meme thì trúng 20/7.034, khoảng 0,28%.

Đây là hệ gợi ý, trong đó "người dùng" là context và "món hàng" là meme. Hệ thống lai hai kiểu:
- **Dựa trên nội dung:** so context với ảnh meme (dual-encoder).
- **Dựa trên lịch sử sử dụng:** popularity và centroid.

## 2. Luồng xử lý

```
context mới ─► Qwen3-VL-Embedding-2B (đóng băng) ─► vector 2.048 chiều
                                                      ├─► dual-encoder, 3 seed ─► điểm dual
                                                      └─► so với trung bình context cũ ─► điểm centroid
lịch sử tập A (10.078 lượt) ──────────────────────────► đếm số lượt dùng ─► điểm popularity

điểm cuối = z(dual) + 2 × z(popularity) + 2 × z(centroid) ─► 20 meme cao nhất ─► kiểm tra file ─► submission.zip
```

Vector của 7.034 meme được tính sẵn. Ngày thi chỉ cần encode 100 context mới.

## 3. Dữ liệu

| | Tập A | Tập B |
|---|---|---|
| Vai trò | Train và tra cứu | Đánh giá |
| Số dòng nhãn | 27.146 | 200 |
| Lượt dùng sau khi gộp | 11.077 | 200 |
| Meme khác nhau | 7.034 | 127, đều có trong A |

Ba bước chuẩn bị:

1. **Gộp dòng.** Nhiều người gán cùng một lượt dùng thì gộp thành một. Code: `_load_a` trong [context_ab.py](../src/adapters/context_ab.py).
2. **Nhận diện meme bằng SHA-256.** Đây là mã băm nội dung file: hai file giống từng byte có cùng mã, dù khác tên. Code: `build_meme_table` trong [data_io.py](../src/data_io.py). Hạn chế: ảnh bị nén lại hoặc đổi cỡ sẽ có mã khác, nên thư viện vẫn còn các bản gần trùng.
3. **Lọc rò rỉ.** 140/200 context của B trùng y hệt một context trong A. Bỏ mọi lượt của A có cùng bài gốc với B: 11.077 − 999 = 10.078 lượt, thuộc 3.090 bài gốc. Code: `leak_free_mask`.

Hai đặc điểm chi phối mọi kết quả:
- **Đuôi dài:** 5.147 meme (73,2%) chỉ được dùng một lần. 31 meme dùng từ 12 lần chiếm 0,4% thư viện.
- **A và B khác phân bố:** 44% context B có đáp án là meme dùng từ 12 lần, trong khi ở A chỉ 3,8%. Vì thế popularity đạt 0,425 trên B nhưng chỉ 0,040 trên A.

## 4. Encoder

Qwen3-VL-Embedding-2B đưa chữ và ảnh vào cùng một không gian vector 2.048 chiều, có hỗ trợ tiếng Việt, giấy phép Apache-2.0. Trọng số giữ nguyên.

- **Phía context** (`context_input` trong [inputs.py](../src/inputs.py)): "Bài đăng: ..." và "Bình luận: ...", kèm tối đa 2 ảnh, ảnh bài gốc trước. Bỏ bình luận trùng bài gốc và ảnh trùng SHA.
- **Phía meme:** chỉ có ảnh.
- **Lấy vector:** dùng trạng thái ẩn của token cuối, rồi chuẩn hoá L2 để độ dài bằng 1. Khi đó tích vô hướng chính là cosine. Code: [qwen_embedder.py](../src/qwen_embedder.py).
- **Cache** ([embedding_cache.py](../src/embedding_cache.py)): khoá gồm cấu hình encoder, chữ và SHA ảnh. Đổi một trong ba thì tự encode lại.

## 5. Dual-encoder: phần tự train

Code: [dual_encoder.py](../src/dual_encoder.py).

### Kiến trúc
Mỗi phía có một adapter riêng (`ResidualAdapter`):

```
f(x) = normalize(x + B A x)      A: 2.048 → 256      B: 256 → 2.048
```

- **Residual:** adapter chỉ cộng thêm phần hiệu chỉnh vào vector gốc.
- **B khởi tạo bằng 0:** trước khi train, f(x) = x, nên mô hình bắt đầu đúng bằng zero-shot.
- **Số tham số:** 2 phía × 2 ma trận × 2.048 × 256 = 2.097.152. Thêm một tham số temperature.

### Hàm mất mát InfoNCE (`info_nce_loss`)
Mỗi batch có 512 cặp (context, meme đúng), thêm 64 meme ngẫu nhiên. Với một context, meme của 511 cặp kia và 64 meme ngẫu nhiên là mẫu sai.

```
loss = −log( exp(s_đúng/τ) / tổng exp(s_j/τ) )
```

Ví dụ: cosine với meme đúng là 0,6, với hai meme sai là 0,5 và 0,1.

| τ | Xác suất của meme đúng | Loss |
|---|---|---|
| 0,05 | 0,881 | 0,127 |
| 1,0 | 0,398 | 0,921 |

τ nhỏ làm chênh lệch nhỏ giữa các cosine trở nên rõ hơn. Mô hình bắt đầu ở 0,05 và tự học tiếp, giới hạn trong [0,01; 1].

- **Hai chiều:** tính loss từ context sang meme và từ meme sang context, rồi lấy trung bình.
- **Che mẫu sai giả:** nếu một cột có cùng mã SHA với đáp án thì gán −∞, để không bắt mô hình đẩy xa chính đáp án.

### Train (`train_dual_encoder`)
AdamW, learning rate 0,001, weight decay 0,0001.
- **Khi đánh giá trên A:** tách 15% bài gốc của phần train để dừng sớm, tối đa 50 epoch, chờ 5 epoch.
- **Bản cuối:** train trên toàn bộ A đã lọc, cố định 5 epoch, với seed 0, 1, 2.
- **Vì sao 5:** 14/15 lượt dừng sớm chọn epoch 4 đến 6.

## 6. Hai nguồn điểm từ lịch sử

Code: [baselines.py](../src/baselines.py).

- **Popularity** = log(1 + số lượt dùng). Log để meme dùng 72 lần không lấn át hoàn toàn. Giống nhau với mọi context.
- **Centroid** = cosine(context mới, trung bình các context từng dùng meme đó). Meme chưa từng gặp nhận −1.

## 7. Gộp điểm và xếp hạng

Code: `zscore_rows`, `fuse` trong [rank.py](../src/rank.py); `top_k_indices` trong baselines.py.

Ba nguồn có thang khác nhau, nên mỗi nguồn được chuẩn hoá theo từng context: z = (điểm − trung bình) / độ lệch chuẩn. Trung bình 3 seed được tính **trước** khi chuẩn hoá.

Ví dụ với 3 meme (số minh hoạ, không phải dữ liệu thật):

| Meme | dual | Số lượt | centroid | z(dual) | z(pop) | z(cen) | Điểm cuối |
|---|---|---|---|---|---|---|---|
| Sticker phổ biến | 0,30 | 44 | 0,40 | −1,34 | 1,16 | 0,60 | **2,18** |
| Meme hiếm | 0,60 | 1 | −1 | 1,07 | −1,28 | −1,41 | **−4,31** |
| Meme trung bình | 0,50 | 11 | 0,55 | 0,27 | 0,12 | 0,81 | **2,14** |

Meme hiếm có điểm dual cao nhất mà vẫn đứng cuối. Đây đúng là điểm yếu của hệ thống (trường hợp 4 trong báo cáo).

**Hoà điểm:** sắp xếp ổn định, lấy chỉ số nhỏ hơn. Trước đó popularity từng ra 0,425 trên máy và 0,415 trên Kaggle vì các meme cùng số lượt tranh vị trí cuối.

**Chọn trọng số:** thử lưới trọng số trên A bằng CV 5 fold. Trọng số (2, 2) là bộ tốt nhất khi tính A theo số lượt gán nhãn. Tính trung bình đều thì ra (1, 2). kNN nhận trọng số 0 ở cả hai cách nên bị bỏ.

## 8. Đánh giá

- **CV 5 fold theo bài gốc** (`group_kfold`): các lượt cùng bài gốc nằm chung một fold. Code tự dừng nếu một bài gốc xuất hiện ở cả hai phía.
- **Chọn lồng nhau** (`nested_select`): chọn cấu hình trên 4 fold, chấm trên fold còn lại.
- **Bootstrap** (`paired_bootstrap` trong [metrics.py](../src/metrics.py)): lấy mẫu lại 10.000 lần, lấy phân vị 2,5% và 97,5%. Trên A lấy mẫu theo bài gốc. So hai mô hình trên cùng context. Khoảng chứa 0 thì chưa kết luận được là khác nhau.

## 9. Luật cùng bài gốc (phần mở rộng)

Code: [same_root.py](../src/same_root.py), chạy riêng qua [predict_same_root.py](../src/predict_same_root.py).

1. Tính khoá bài gốc từ chữ và SHA của ảnh.
2. Tìm bài gốc đó trong A, bỏ những lượt có bình luận cha trùng với context mới.
3. Đưa tối đa 10 meme từng dùng dưới bài đó lên đầu, còn lại lấy từ mô hình.

Không cần train. Bài gốc không có trong A thì kết quả giữ nguyên. **Chỉ dùng lúc thi nếu giảng viên đồng ý.**

## 10. Ngày thi

Code: `predict_exam` trong [predict.py](../src/predict.py), chạy bằng [notebook 04](../notebooks/04_ngay_thi.ipynb).

1. Nạp gói thi và so SHA-256 từng file, để tránh dùng nhầm bản hỏng ([exam_bundle.py](../src/exam_bundle.py)).
2. Đọc đề ([exam_input.py](../src/exam_input.py)).
3. **Ghi file dự phòng popularity trước**, để GPU hỏng vẫn có bài nộp.
4. Kiểm tra encoder đúng cấu hình lúc train, kiểm tra ảnh thiếu.
5. Encode context, chấm điểm, ghi `submission.zip`.
6. Kiểm tra file: đủ 20 dòng mỗi context, không trùng ảnh, tên file có trong thư viện ([validate_submission.py](../src/validate_submission.py)).

## 11. Thầy bảo "mở code chỗ..." thì mở đâu

| Hỏi về | File | Hàm |
|---|---|---|
| Lọc rò rỉ | `src/adapters/context_ab.py` | `leak_free_mask` |
| Chia fold | `src/data_io.py` | `group_kfold`, `check_no_leakage` |
| Ghép đầu vào encoder | `src/inputs.py` | `context_input` |
| Adapter | `src/dual_encoder.py` | `ResidualAdapter` |
| Loss | `src/dual_encoder.py` | `info_nce_loss` |
| Vòng train, dừng sớm | `src/dual_encoder.py` | `_run_epoch`, `train_dual_encoder` |
| Popularity, centroid, kNN | `src/baselines.py` | `popularity_scores`, `centroid_scores`, `knn_scores` |
| Gộp điểm | `src/rank.py` | `zscore_rows`, `fuse` |
| Khoảng tin cậy | `src/metrics.py` | `paired_bootstrap` |
| Dự đoán ngày thi | `src/predict.py` | `predict_exam` |
| Ba seed | `src/exam_bundle.py` | `score_bundle` |
