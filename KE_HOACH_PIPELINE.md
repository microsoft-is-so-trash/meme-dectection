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
- `HashingEncoder` (không cần model, dùng cho test). `QwenVLEmbedder` theo cấu hình ở mục 7, chỉ chạy trên Kaggle. Bộ nhẹ (`intfloat/multilingual-e5-base`, `openai/clip-vit-base-patch32`, `sentence-transformers/clip-ViT-B-32-multilingual-v1`) làm đường lùi CPU. Model thật **chỉ tải khi được duyệt**.
- Cache `.npy` đặt tên theo hash của (model, danh sách input) để không encode lại.
- OCR meme: data chính thức có `ocr_text` thì dùng, không có thì để giai đoạn sau quyết định (Qwen3-VL-4B hoặc EasyOCR).
- **Xong khi:** encode data giả bằng hashing, cache đọc lại khớp từng giá trị.

### P4 – Baseline
- B1 popularity · B2 zero-shot (cosine context ↔ meme bằng encoder pretrained) · B3 centroid (cosine context ↔ trung bình các context train đã dùng meme) · B4 kNN context (50 hàng xóm, vote sim²).
- Đổi so với bản đầu: vì Qwen3-VL-Embedding đưa text và ảnh vào cùng một không gian, "text retrieval" và "CLIP zero-shot" gộp thành B2; thay bằng B3 centroid để đo giá trị lịch sử sử dụng.
- CI bootstrap lấy mẫu theo cụm thread; so cặp với popularity (paired bootstrap).
- **Đã xong 10/12** (`src/baselines.py`, `src/evaluate.py`).
- **Xong khi:** `evaluate.py --config configs/fake.yaml` in bảng 4 baseline với CI; popularity trên data giả cao hơn ngẫu nhiên (kiểm tra logic, không phải kết quả).

### P5 – Dual-encoder (code, chưa train thật)
- PyTorch, encoder đóng băng, chỉ học 2 projection head trên embedding đã cache.
- InfoNCE τ = 0.05, in-batch negatives, **mask negative trùng SHA với positive**, tuỳ chọn hard negatives từ B2/B4.
- Early stopping theo Recall@20 trên fold val; lưu weights + config.
- **Xong khi:** trên data giả, loss giảm và chạy hết trong dưới 1 phút trên CPU; test kiểm tra mask SHA.
- **Đã xong 10/12** (`src/dual_encoder.py`). Thay đổi so với bản đầu: thay vì chiếu thẳng 2048→256, mỗi tháp là **adapter residual hạng thấp** f(x) = normalize(x + B·A·x), B khởi tạo 0, hạng = `proj_dim`. Lúc chưa train mô hình đúng bằng zero-shot (B2), train chỉ học phần hiệu chỉnh. Early stopping dùng 15% thread của phần train (không đụng fold val). CV 5 fold trên data giả chạy CPU mất khoảng 5 giây.

### P6 – Ranking và nộp bài end-to-end
- `rank.py`: điểm = dual + w₁·popularity + w₂·kNN (hoặc RRF), tune w trên val, khử trùng SHA, Top-20.
- `predict.py`: context test → `submission.csv` → `submission.zip` → gọi validator.
- **Xong khi:** một lệnh chạy từ data giả ra `submission.zip` hợp lệ, có đo thời gian.
- **Đã xong 10/12** (`src/rank.py`, `src/train_final.py`, `src/predict.py`). Quy trình 3 lệnh:
  `src.evaluate` (CV, chọn trọng số fusion **lồng nhau** theo fold, ghi epoch tốt nhất) →
  `src.train_final` (train lại trên toàn bộ với trung vị epoch, lưu `model.pt`, `fusion.json`, `manifest.json`) →
  `src.predict` (kiểm tra manifest khớp encoder + thư viện, gộp điểm, Top-20, zip, validator).
  Trên data giả cả 3 lệnh chạy CPU khoảng 12 giây; riêng predict khoảng 3 giây.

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

## 6. Quyết định đã chốt (10/12)

1. **Dual-encoder viết bằng PyTorch.**
2. **Data chính thức có `thread_id`.** Khoá thread lấy trực tiếp từ trường này; cách băm root text + ảnh root chỉ còn dùng cho data giả và context_A.
3. **Encoder:** đang cân nhắc Qwen3-VL-Embedding-2B, cấu hình ở mục 7. Bộ nhẹ (e5-base + CLIP) giữ làm đường lùi chạy CPU.
4. **Còn phải hỏi thầy:** định dạng data test; thư viện ứng viên ngày thi gồm những meme nào; có `ocr_text` và tập validation không.

## 7. Cấu hình Qwen3-VL-Embedding-2B

Nguồn: [model card](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B), [repo QwenLM/Qwen3-VL-Embedding](https://github.com/QwenLM/Qwen3-VL-Embedding), `config.json`. Giấy phép Apache-2.0.

### 7.1 Thông số chính (từ tài liệu)

| Mục | Giá trị |
|---|---|
| Tham số | ~2B (LLM 28 lớp, hidden 2048; vision encoder 24 lớp, patch 16, merge 2) |
| Vector | 2048 chiều, có MRL (cắt còn 64–2048 chiều) |
| Pooling | hidden state của token [EOS] ở lớp cuối |
| Ngôn ngữ | 33 ngôn ngữ, có tiếng Việt |
| Input | text, ảnh, hoặc ảnh + text trong cùng một input; ảnh có thể là đường dẫn hoặc PIL |
| Instruction | system prompt, mặc định "Represent the user's input."; nên tự viết bằng tiếng Anh (tác giả báo +1–5%) |
| Ảnh | `min_pixels=4096`, `max_pixels=1843200` (mặc định) |
| Thư viện | `transformers>=4.57.0`, `qwen-vl-utils>=0.0.14`; mẫu code dùng `torch==2.8.0` |
| MMEB-V2 (All) | 2B: 73.2 · 8B: 77.8 |

Tài liệu không nêu yêu cầu phần cứng (nằm trong technical report, chưa đọc được).

### 7.2 Ràng buộc phần cứng

| GPU | VRAM | Compute | Hệ quả |
|---|---|---|---|
| Kaggle T4 (×2) | 16 GB mỗi card | 7.5 (Turing) | **Không có bf16 gốc, không chạy FlashAttention-2** |
| RTX 2060 (máy bạn) | 6 GB, desktop đã dùng ~1,2 GB | 7.5 (Turing) | Trọng số fp16 ~4,3 GB (ước tính) + activation → **không đủ chỗ an toàn** |

Vì vậy: **encode bằng Qwen chỉ chạy trên Kaggle.** Máy bạn dùng để viết code, test và train projection head trên embedding đã cache.

### 7.3 Cấu hình đề xuất cho Kaggle T4

| Tham số | Giá trị | Lý do |
|---|---|---|
| dtype | `float16`; nếu kiểm tra thấy NaN/lệch thì `float32` | T4 không có bf16. Model 2B ở fp32 chỉ ~8,5 GB nên vẫn vừa 16 GB, dùng làm đường lùi |
| attention | `attn_implementation="sdpa"` | FlashAttention-2 không hỗ trợ Turing |
| `max_pixels` | **401.408** (~392 token ảnh, ≈ 633×633) | Ảnh meme trong data nhỏ (đa số 5–80 KB). Mặc định 1,84 triệu pixel (~1.800 token) tốn bộ nhớ gấp ~4,5 lần mà gần như không thêm thông tin |
| `min_pixels` | 4096 (mặc định) | |
| `max_length` text | 512 token | Post và comment ngắn; mặc định 8192 lãng phí |
| batch | 16 (meme), 8 (context có 2 ảnh); tự giảm một nửa khi OOM | Context có tới 2 ảnh nên nặng gấp đôi |
| Chia 2 GPU | Mỗi GPU một bản model, chia đôi danh sách input | Model 2B vừa 1 card; không cần `device_map="auto"` chia lớp |
| Số chiều lưu cache | 2048, dạng fp16 | 6.000 meme × 2048 × 2 byte ≈ 24 MB; projection head sẽ giảm chiều sau |
| Chế độ chạy | `torch.inference_mode()`, model `.eval()`, encoder đóng băng | Không lưu gradient |

Instruction đề xuất (tiếng Anh, theo khuyến nghị của tác giả):
- **Context (query):** "Given a Vietnamese social media post, its parent comment and attached images, retrieve a meme image that would be a fitting reply."
- **Meme (document):** "Represent this meme image and its caption for reply retrieval."

Cách ghép input:
- **Context:** text = root + parent (bỏ parent nếu trùng root); ảnh = ảnh root + ảnh parent (bỏ ảnh trùng SHA, tối đa 2 ảnh).
- **Meme:** ảnh meme + `ocr_text` nếu có. Không ghép `reply_text` vào ở bước encode; reply được dùng riêng ở phía meme trong lúc train.

### 7.4 Kiểm tra bắt buộc trước khi encode cả thư viện

1. **Đúng cách pooling:** chạy ví dụ trên model card, so ma trận tương đồng với giá trị mẫu (hàng đầu ≈ 0,816 / 0,718 / 0,717). Lệch thì dừng lại.
2. **fp16 có ổn không:** encode 50 ảnh và 50 context bằng fp16 và fp32, cosine giữa 2 bản phải > 0,99 và không có NaN. Không đạt thì dùng fp32.
3. **Đo bộ nhớ và tốc độ:** `torch.cuda.max_memory_allocated()` ở batch 16, ghi số ảnh/giây. Dùng số này để ước lượng thời gian thật, không đoán trước.
4. **Ablation nhỏ cho `max_pixels`** (200.704 / 401.408 / 802.816) trên validation, khi đã có data chính thức.

### 7.5 Rủi ro

- `transformers` trên máy là 5.18, còn tài liệu viết cho 4.57. API có thể khác: ghim phiên bản trong `requirements-kaggle.txt` và kiểm tra bằng bước 7.4.1.
- Lớp `Qwen3VLEmbedder` nằm trong repo GitHub, không có trên pip. Cần chép phần pooling vào `src/encoders.py`, ghi rõ nguồn và giấy phép.
- Hạn mức GPU Kaggle theo tuần: encode một lần, lưu thành Kaggle Dataset.

## 8. Quy trình train trên Kaggle

> Chỉ chạy khi đã có data chính thức. Trước đó chỉ dựng sẵn notebook và chạy thử bằng data giả.

### 8.1 Ý tưởng chính: tách phần nặng và phần nhẹ

| Phần | Tốn gì | Chạy mấy lần | Ở đâu |
|---|---|---|---|
| **Encode** bằng Qwen3-VL-Embedding-2B (encoder đóng băng) | GPU, vài chục phút (phải đo) | **1 lần** cho thư viện + context train | Kaggle T4×2 |
| **Train** 2 projection head bằng InfoNCE trên embedding đã cache | Rất nhẹ (ma trận ~10k × 2048) | Nhiều lần (CV, tune, seed) | Kaggle, có thể cả CPU máy bạn |
| **Rank + nộp bài** | Encode 100 context + phép nhân ma trận | Diễn tập 1–2 lần + ngày thi | Kaggle T4 |

Vì encoder đóng băng, "train trên Kaggle" thực chất là: encode một lần, sau đó mọi lần train chỉ đọc file `.npy` nên không tốn hạn mức GPU.

### 8.2 Các Kaggle Dataset (đều để private)

| Dataset | Nội dung | Ai tạo |
|---|---|---|
| `vimemerec-data` | Data chính thức (occurrence + thư viện ảnh), sau này thêm 100 context test | Bạn tải lên |
| `vimemerec-code` | Thư mục `src/`, `configs/`, `requirements-kaggle.txt` | Script `scripts/push_code.sh` đẩy từ repo |
| `qwen3-vl-emb-2b` | Trọng số model, tải từ Hugging Face 1 lần | Notebook 00, để ngày thi không phụ thuộc mạng |
| `vimemerec-emb` | `meme_emb.npy`, `ctx_emb.npy`, `manifest.json` (model, cấu hình, SHA của input) | Tạo từ output của notebook 01 |
| `vimemerec-model` | Trọng số projection head, trọng số gộp điểm, file popularity dự phòng | Tạo từ output của notebook 02 |

Thư mục trên Kaggle: input chỉ đọc ở `/kaggle/input/<dataset>`, output ghi vào `/kaggle/working` và được giữ lại khi chạy bằng "Save & Run All".

### 8.3 Bốn notebook

**00_download_model** (bật Internet, không cần GPU)
- Tải `Qwen/Qwen3-VL-Embedding-2B` về `/kaggle/working`, lưu thành dataset `qwen3-vl-emb-2b`.

**01_encode** (GPU T4×2, tắt Internet)
- Chạy 3 kiểm tra ở mục 7.4: pooling đúng, fp16 khớp fp32, đo bộ nhớ và tốc độ.
- Mỗi GPU chạy một process, mỗi process encode một nửa danh sách input.
- Ghi theo từng shard (ví dụ 1.000 mẫu/file) và bỏ qua shard đã có, để nếu session bị ngắt thì chạy tiếp được.
- Encode: toàn bộ meme theo SHA (ảnh + `ocr_text`), toàn bộ context train (root + parent + ảnh).
- Output thành dataset `vimemerec-emb`.

**02_train** (GPU tuỳ chọn; có CPU vẫn chạy)
- Đọc `vimemerec-emb`, chia **GroupKFold 5 fold theo `thread_id`**.
- Phần mô tả meme từ `reply_text` tính lại **trong từng fold**, chỉ từ occurrence train.
- Chạy baseline B1–B4, sau đó dual-encoder, rồi tune trọng số gộp điểm trên validation.
- Ablation: có/không contrastive, có/không ảnh, có/không popularity, có/không kNN.
- Chạy 3 seed, báo cáo trung bình ± độ lệch và CI bootstrap.
- Train lại trên toàn bộ data với số epoch tốt nhất, lưu thành dataset `vimemerec-model`.

**03_exam_day** (GPU T4, tắt Internet)
- Input: `vimemerec-data` (có test), `vimemerec-code`, `qwen3-vl-emb-2b`, `vimemerec-emb`, `vimemerec-model`.
- Encode 100 context test → rank → `submission.csv` → `submission.zip` → validator.
- Mục tiêu dưới 30 phút. Diễn tập ngày 20/12.
- Lỗi GPU: nộp file popularity dự phòng có sẵn trong `vimemerec-model`.

### 8.4 Cấu hình train projection head (khởi điểm)

| Tham số | Giá trị đầu | Ghi chú |
|---|---|---|
| Kiến trúc | Mỗi tháp: adapter residual x + B·A·x, A: 2048→256, B: 256→2048 (khởi tạo 0); L2-normalize | Bắt đầu đúng bằng zero-shot; ablation hạng 64/256 |
| Loss | InfoNCE hai chiều, τ học được (khởi tạo 0,05) | Mask negative trùng SHA với positive |
| Batch | 512 | Batch lớn thì nhiều negative hơn; vừa sức GPU dư thừa |
| Optimizer | AdamW, lr 1e-3, weight decay 1e-4 | |
| Epoch | tối đa 50, early stopping patience 5 theo Recall@20 trên fold val | |
| Hard negative | Tuỳ chọn: 8 meme điểm cao nhất của B4 mà sai | Bật sau khi bản cơ bản chạy ổn |
| Khởi tạo | Gần ma trận đơn vị (hoặc residual), để mô hình bắt đầu bằng zero-shot | Giảm rủi ro kém hơn B2 khi data ít |
| Seed | 3 seed cố định | |

### 8.5 Kỷ luật vận hành

- **Hạn mức GPU:** xem số giờ còn lại ở trang Settings của Kaggle trước khi chạy. Chỉ notebook 01 và 03 cần GPU thật.
- **Chạy nền:** dùng "Save Version → Save & Run All" để không phải mở tab; output được lưu kể cả khi bạn tắt máy.
- **Tái lập:** ghi seed, phiên bản từng dataset và `manifest.json` vào output; ghim thư viện trong `requirements-kaggle.txt`. Mô hình nộp ngày thi phải đúng phiên bản mô tả trong report.
- **Điều khiển từ máy (tuỳ chọn):** cài `kaggle` CLI. Bạn tự tạo token ở Settings của Kaggle và đặt vào `~/.kaggle/kaggle.json`; Claude không đọc hay lưu token. Khi đó có thể đẩy code (`kaggle datasets version`), chạy notebook (`kaggle kernels push`) và tải kết quả (`kaggle kernels output`) mà không cần mở trình duyệt.
- Tài khoản phải xác minh số điện thoại mới bật được Internet và GPU trong notebook.

### 8.6 Việc chuẩn bị được ngay (trước khi có data)

1. Viết code theo P0–P6, chạy thử trên data giả.
2. Viết sẵn 4 notebook, chạy thử notebook 02 và 03 trên data giả **với encoder hashing** (không tốn GPU).
3. Chạy notebook 00 (tải model) và các kiểm tra 7.4.1–7.4.3 trên vài ảnh trong data giả: tốn ít GPU và trả lời được câu hỏi tràn bộ nhớ trước khi có data thật.
