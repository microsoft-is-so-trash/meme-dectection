# Kế hoạch xây dựng pipeline ViMemeRec (chưa train)

> Cập nhật: 10/12/2026. Dựa trên `pipeline_tom_tat.md` (thiết kế), ROADMAP §4, Đề §4–6.
> **Phạm vi bước này:** chỉ viết code và chạy thử trên **data giả**. Không train mô hình thật, không ghi số liệu nào vào report.
> `context_A.zip` **không phải** data chính thức giai đoạn 2 (snapshot Context A, nhãn của nhiều người, chưa verify). Nó chỉ dùng để kiểm tra adapter đọc đúng định dạng thật.

---

## 1. Nguyên tắc thiết kế

1. **Adapter tách biệt dữ liệu.** Mọi nguồn (data giả, context_A, data chính thức) được chuyển về **một schema chung** theo Đề §4.1. Khi có data chính thức chỉ viết thêm 1 adapter, phần còn lại không đổi.
2. **Chống rò rỉ.** Phía context chỉ gồm root + parent (text, ảnh). `reply_text` **không** đưa vào context vì test ẩn không có. Reply chỉ dùng để mô tả meme, gộp từ occurrence **train**. Chia fold theo **thread**.
3. **Mọi ứng viên là một SHA-256.** Khử trùng ảnh ở tầng dữ liệu, Top-20 không bao giờ có 2 file cùng nội dung. Tên file xuất ra giữ nguyên tên gốc.
4. **Encoder thay được.** Một interface chung, có bản `hashing` không cần model (chạy test trong vài giây trên CPU) và bản model thật (dùng trên Kaggle/GPU sau này).
5. **Mỗi file code mở đầu 2–3 dòng chú thích:** làm gì, input/output, vì sao chọn cách này (ROADMAP §0.3).
6. Chạy được trên Kaggle 2×T4 (fp16) và có đường lùi CPU.

## 2. Môi trường (đã kiểm tra trên máy)

| Môi trường | Có sẵn | Thiếu | Dùng cho |
|---|---|---|---|
| `~/miniconda3` (Python 3.14, CPU) | numpy, pandas, torch (CPU), transformers, scikit-learn, lightgbm, Pillow, PyYAML | pytest, sentence-transformers, open_clip | Viết code, chạy test trên data giả |
| `~/miniconda3/envs/gpu_rtx` (Python 3.13, RTX 2060 6 GB) | torch CUDA 12.4, numpy, Pillow | gần như mọi thứ khác | Tuỳ chọn: encode thử khi có data thật |
| Kaggle 2×T4 | — | — | Encode thư viện, train thật (giai đoạn sau) |

Cần cài thêm vào `~/miniconda3`: `pytest`. Model pretrained **chưa tải** ở bước này.

## 3. Cấu trúc thư mục

```
configs/      default.yaml (data thật) · fake.yaml (data giả, encoder hashing)
src/
  schema.py               Dataclass Occurrence/Context/Meme + tên trường chuẩn
  adapters/
    fake.py               Đọc data do make_fake_data sinh ra
    context_a.py          Đọc snapshot context_A (gộp dòng lặp → occurrence)
    official.py           Khung trống, viết khi có data chính thức
  data_io.py              Gọi adapter, tính SHA-256, bảng meme theo SHA, khoá thread, GroupKFold
  metrics.py              Recall@K theo SHA, khoảng tin cậy bootstrap
  validate_submission.py  Kiểm tra file nộp, đóng submission.zip
  eda.py                  Thống kê long-tail, độ đầy đủ trường, kích thước thread
  encoders.py             Interface Encoder · HashingEncoder · HFTextEncoder · ClipEncoder · cache .npy
  baselines.py            B1 popularity · B2 text retrieval · B3 CLIP zero-shot · B4 kNN context
  dual_encoder.py         2 projection head, InfoNCE, mask negative trùng SHA, early stopping
  rank.py                 Gộp điểm (trọng số / RRF), khử trùng SHA, lấy Top-20
  reranker.py             (tuỳ chọn) LightGBM LambdaRank trên top-100
  evaluate.py             Chạy CV theo thread, in bảng baseline + ablation
  predict.py              Context test → submission.csv → zip → validate
scripts/make_fake_data.py Sinh data giả đúng schema
tests/                    pytest cho từng module
notebooks/                (giai đoạn sau) 01_encode · 02_train · 03_exam_day
data/  outputs/           gitignore
```

## 4. Các giai đoạn

Mỗi giai đoạn kết thúc khi test của nó pass. Không giai đoạn nào train trên data thật.

### P0 – Chuẩn bị
- Thêm `data/`, `outputs/`, `*.zip`, `*.npy` vào `.gitignore` **trước** khi giải nén gì vào repo (hook tự push mỗi lần Write/Edit).
- Tạo khung thư mục, `configs/fake.yaml`, cài `pytest`.
- **Xong khi:** `pytest` chạy được (0 test), `git status` không thấy file data.

### P1 – Tầng dữ liệu
- `schema.py`: trường theo Đề §4.1 (`occurrence_id, meme_id, meme_image, reply_text, parent_text, parent_image, root_text, root_image, thread_depth, ocr_text`) + `thread_id`, `labels` (tuỳ chọn).
- `scripts/make_fake_data.py`: khoảng 300 meme, 2.000 occurrence, có meme trùng SHA khác tên, long-tail, thread nhiều occurrence, trường thiếu, 100 context test giả kèm đáp án riêng để kiểm tra.
- `adapters/fake.py`, `adapters/context_a.py` (gộp 21.098 dòng → 9.330 occurrence; nhãn nhiều người → lấy đa số, chỉ để kiểm tra định dạng).
- `data_io.py`: SHA-256, bảng meme theo SHA (tên đại diện = tên xuất hiện nhiều nhất), khoá thread (`thread_id` nếu có, không thì băm root text + SHA ảnh root), GroupKFold có kiểm tra không thread nào nằm ở cả train và val.
- **Xong khi:** test pass: SHA trùng được gộp, không rò thread, adapter context_A đọc đủ 9.330 occurrence và mọi ảnh tồn tại.

### P2 – Đánh giá và nộp bài
- `metrics.py`: Recall@20 so theo SHA, bootstrap CI 95%, so sánh cặp hai hệ thống (paired bootstrap).
- `validate_submission.py`: header đúng, 2.000 dòng, rank liên tục 1..20, đúng danh sách context_id, tên file có trong thư viện, không trùng SHA trong cùng context, đóng zip.
- Test bằng các file sai cố ý (thiếu dòng, trùng rank, trùng SHA khác tên, sai đuôi file, context lạ).
- File dự phòng popularity Top-20 (không cần GPU).
- **Xong khi:** mọi file sai bị bắt, file đúng pass.

### P3 – Encoder và cache
- Interface `encode_texts(list[str])`, `encode_images(list[path])` → ma trận đã chuẩn hoá L2.
- `HashingEncoder` (không cần model, dùng cho test). Bản model thật viết sẵn nhưng **chỉ chạy khi được duyệt tải model**: text `intfloat/multilingual-e5-base`, ảnh `openai/clip-vit-base-patch32`, text→không gian CLIP `sentence-transformers/clip-ViT-B-32-multilingual-v1`. Tuỳ chọn thay bằng `Qwen3-VL-Embedding-2B` qua cùng interface.
- Cache `.npy` đặt tên theo hash của (model, danh sách input) để không encode lại.
- OCR meme: data chính thức có `ocr_text` thì dùng, không có thì để giai đoạn sau quyết định (Qwen3-VL-4B hoặc EasyOCR).
- **Xong khi:** encode data giả bằng hashing, cache đọc lại khớp từng giá trị.

### P4 – Baseline
- B1 popularity · B2 text retrieval (context ↔ OCR + reply train) · B3 CLIP zero-shot (text/ảnh context ↔ ảnh meme) · B4 kNN context (50 hàng xóm, vote sim²).
- **Xong khi:** `evaluate.py --config configs/fake.yaml` in bảng 4 baseline với CI; popularity trên data giả cao hơn ngẫu nhiên (kiểm tra logic, không phải kết quả).

### P5 – Dual-encoder (code, chưa train thật)
- PyTorch, encoder đóng băng, chỉ học 2 projection head trên embedding đã cache.
- InfoNCE τ = 0.05, in-batch negatives, **mask negative trùng SHA với positive**, tuỳ chọn hard negatives từ B2/B4.
- Early stopping theo Recall@20 trên fold val; lưu weights + config.
- **Xong khi:** trên data giả, loss giảm và chạy hết trong dưới 1 phút trên CPU; test kiểm tra mask SHA.

### P6 – Ranking và nộp bài end-to-end
- `rank.py`: điểm = dual + w₁·popularity + w₂·kNN (hoặc RRF), tune w trên val, khử trùng SHA, Top-20.
- `predict.py`: context test → `submission.csv` → `submission.zip` → gọi validator.
- **Xong khi:** một lệnh chạy từ data giả ra `submission.zip` hợp lệ, có đo thời gian.

### P7 – Tuỳ chọn (chỉ khi P0–P6 xong)
- `reranker.py` LightGBM LambdaRank, đặc trưng pragmatic từ nhãn (function/stance).
- Khung 3 notebook Kaggle.

### P8 – Khi có data chính thức (ngoài phạm vi bước này)
- Viết `adapters/official.py`, chạy `eda.py`, rồi mới sang ROADMAP §5 (encode, train, ablation, error analysis).

## 5. Thứ tự và ước lượng

| Ngày | Việc |
|---|---|
| 11/12 | P0, P1, P2 |
| 12/12 | P3, P4, P5 |
| 13/12 | P6; nếu còn thời gian P7 |

Report hạn 14/12: phần Proposed Method và Experimental Setup viết được từ kế hoạch này, không cần số liệu.

## 6. Cần chốt trước khi code

1. **Encoder chính:** bộ nhẹ (e5-base + CLIP ViT-B/32, chạy được trên RTX 2060 và CPU) hay Qwen3-VL-Embedding-2B như trong `summary_log.md` (mạnh hơn, chỉ chạy tốt trên Kaggle)? Đề xuất: viết interface chung, chọn bộ nhẹ làm mặc định.
2. **Dual-encoder bằng PyTorch** thay vì numpy viết tay như `pipeline_tom_tat.md` (gọn hơn, dễ giải thích). Đề xuất: PyTorch.
3. **Hỏi thầy:** định dạng data chính thức và test; thư viện ứng viên ngày thi gồm những meme nào; có `thread_id`/`ocr_text`/tập validation không.
