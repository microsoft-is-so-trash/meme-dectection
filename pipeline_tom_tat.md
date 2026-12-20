# Tóm tắt pipeline ViMemeRec

Bài toán: với mỗi context hội thoại (root post + parent comment + ảnh), chọn **Top-20 meme** trong thư viện. Chấm bằng **Recall@20** trên 100 context ẩn.
Pipeline chỉ dùng các hướng mà đề gợi ý (mục 4.3): content-based retrieval, multimodal, contrastive learning, learning-to-rank, two-stage, pragmatic-aware.

## 1. Sơ đồ tổng thể

```
occurrences.csv + thư viện ảnh
        │
        ▼
[1] Tiền xử lý ── SHA-256 mỗi ảnh ─ bảng meme (1 dòng / SHA) ─ chia fold theo THREAD
        │
        ▼
[2] Encode (đóng băng, có cache)
     • văn bản: multilingual-e5-base        • ảnh: CLIP ViT-B/32
     • văn bản → không gian CLIP: clip-ViT-B-32-multilingual-v1
        │
        ▼
[3] Stage 1 – Retrieval ──────────────────────────────┐
     • Dual-encoder (InfoNCE)                          │
     • kNN theo occurrence                             ├─ RRF → top-100 ứng viên
     • Popularity prior                                │
        │                                              ┘
        ▼
[4] Stage 2 – Rerank (LightGBM LambdaRank)
     đặc trưng: điểm + hạng của dual, kNN, text, CLIP, popularity, số thread, (pragmatic)
        │
        ▼
[5] Top-20 (không trùng SHA) → submission.csv → submission.zip → kiểm tra hợp lệ
```

## 2. Các bước

| Bước | Làm gì | File |
|---|---|---|
| 1. Tiền xử lý | Đọc dataset, chuẩn hoá cột, tính SHA-256 từng ảnh, gộp file trùng nội dung, tìm ảnh root/parent. Khoá thread = `thread_id` hoặc băm (root text + ảnh root). Chia GroupKFold theo thread. | `src/preprocess.py` |
| 2. Biểu diễn | Context gồm 4 khối: root text, parent text, ảnh root, ảnh parent. Meme gồm 3 khối: ảnh, OCR, trung bình reply của các occurrence train. Khối thiếu → vector 0 + cờ "thiếu". | `src/encoders.py`, `Space` |
| 3. Baselines | (a) Popularity, (b) Text retrieval, (c) CLIP zero-shot, (d) kNN | `src/models.py` |
| 4. Stage 1 | Dual-encoder: học 2 projection head bằng InfoNCE | `DualEncoder` |
| 5. Stage 2 | Reranker learning-to-rank trên top-100 ứng viên | `Reranker` |
| 6. Đánh giá | Recall@20 trên fold val, ablation, phân tích theo độ phổ biến | `src/evaluate.py` |
| 7. Nộp bài | Huấn luyện trên toàn bộ dữ liệu → Top-20 cho 100 context → zip → kiểm tra | `src/infer.py`, `src/validate_submission.py` |

## 3. Chi tiết các mô hình

**Baselines (content-based)**
- (a) Popularity: điểm = log(1 + số lần meme xuất hiện trong train).
- (b) Text retrieval: cos(e5(root + parent), e5(OCR + reply của meme)).
- (c) CLIP zero-shot: cos(CLIP-text(context), ảnh meme) + cos(ảnh root, ảnh meme).
- (d) kNN: tìm 50 context train giống nhất, mỗi hàng xóm cộng điểm sim² cho meme của nó.

**Stage 1 – Dual-encoder (contrastive learning)**
- Embedding của encoder được giữ nguyên. Mô hình chỉ học 2 ma trận chiếu: f(c) = norm(X_c·W_c), g(m) = norm(X_m·W_m).
- X_c là vector ghép từ các khối context, nên trọng số của root, parent và ảnh được **học** trong W_c.
- Loss InfoNCE: `L = −log exp(f·g⁺/τ) / Σ exp(f·g/τ)`, với τ = 0.05.
- Tập phủ định trong mỗi batch gồm meme đúng của các context khác (in-batch negatives), 8 hard negatives (meme có điểm text/kNN cao nhưng sai), và 64 meme ngẫu nhiên.
- Tối ưu bằng Adam viết tay trong numpy, early stopping theo Recall@20.

**Stage 2 – Rerank (learning-to-rank)**
- Ứng viên: hợp nhất dual, kNN và popularity bằng Reciprocal Rank Fusion, lấy top-100.
- Mỗi cặp (context, ứng viên) có đặc trưng là điểm và log-hạng theo từng nguồn, cùng số thread của meme và đặc trưng pragmatic nếu có.
- Mô hình: LightGBM LambdaRank, tối ưu trực tiếp thứ hạng. Nếu máy chưa cài lightgbm thì tự chuyển sang HistGradientBoosting.

**Pragmatic-aware (tùy chọn, cần file nhãn)**
- Logistic regression dự đoán P(function | context) và P(stance | context).
- Từ nhãn của occurrence train, tính phân bố function/stance của mỗi meme.
- Đặc trưng đưa vào reranker = tích vô hướng của hai phân bố trên.

## 4. Chống rò rỉ dữ liệu

1. Chia fold theo **thread**: một thread chỉ thuộc train hoặc val. Script sẽ dừng nếu phát hiện thread chung.
2. Phần "reply của meme" chỉ lấy từ occurrence train.
3. Tập train được chia tiếp: stage 1 học trên OUTER, reranker học trên INNER (các thread stage 1 chưa thấy), giống tình huống gặp context mới.
4. Sau đó stage 1 được huấn luyện lại trên toàn bộ train, với số epoch tốt nhất tìm được ở trên.

## 5. Ràng buộc nộp bài

- Mỗi ứng viên là một **SHA-256**, nên Top-20 không bao giờ chứa hai file cùng nội dung.
- Tên file xuất ra là tên xuất hiện nhiều nhất trong dataset của SHA đó, có thật trong thư viện, giữ nguyên phần mở rộng.
- `validate_submission.py` kiểm tra: cột `context_id,rank,meme_filename`, 2000 dòng, rank liên tục 1..20, tên file thuộc thư viện, không trùng SHA.

## 6. Kết quả chạy thử (dữ liệu GIẢ)

| Phương pháp | Recall@20 |
|---|---|
| Ngẫu nhiên (20/120) | 0.167 |
| Popularity | 0.610 |
| Text retrieval | 0.843 |
| CLIP zero-shot | 0.550 |
| kNN | 0.817 |
| Stage 1 dual-encoder | 0.910 |
| **Two-stage** | **0.930** |

Trên 100 context test giả, Recall@20 đạt 0.89. Các số này chỉ để chứng minh pipeline chạy đúng, không phải kết quả thật.

## 7. Chạy

```
python -m src.preprocess --config configs/default.yaml
python -m src.evaluate  --config configs/default.yaml
python -m src.infer     --config configs/default.yaml
```
Bước encode bằng model thật nên chạy trên Kaggle có GPU. Để thử nhanh không cần model, dùng `configs/synthetic.yaml` (xem README).

## 8. Gợi ý trả lời vấn đáp

- **Vì sao chia theo thread?** Các occurrence cùng thread dùng chung root post. Nếu chia ngẫu nhiên, mô hình chỉ cần nhớ root post là đoán đúng, nên Recall trên val bị thổi phồng.
- **Vì sao đóng băng encoder?** Dữ liệu chỉ vài nghìn occurrence. Fine-tune toàn bộ model dễ overfit và tốn GPU, còn chỉ học projection head thì nhẹ và ổn định.
- **Vì sao cần two-stage?** Stage 1 cần recall cao trên toàn thư viện. Stage 2 dùng đặc trưng phong phú để sắp xếp lại một tập nhỏ.
- **Vì sao dedupe theo SHA?** Đề cấm trùng ảnh trong Top-20 kể cả khi khác tên file. Dedupe theo SHA còn tránh lãng phí suất trong 20 vị trí.
- **Điểm yếu?** Meme hiếm hoặc chưa từng xuất hiện (cold-start) chỉ dựa được vào ảnh và OCR, và context mơ hồ khó đoán. Hướng cải thiện: fine-tune nhẹ encoder, hoặc OCR tốt hơn cho meme thiếu chữ.
