# ViMemeRec – Context-Aware Meme Reply Recommendation

> **Đọc file này trước.** Đây là bản tổng hợp tiến trình: bài toán, pipeline, cách chạy, kết quả và việc còn dang dở.
> Cập nhật lần cuối: 21/12/2026.

## 1. Bài toán (theo `Detail_Final_KHDL.pdf`)

- Cho context hội thoại (root post, parent comment, ảnh, metadata; **không có reply**), đề xuất **Top-20 meme** từ thư viện.
- Chấm **Recall@20** trên 100 context ẩn, mỗi context có đúng 1 meme đúng (chắc chắn nằm trong thư viện). Chiếm 40% điểm; annotation 30%, vấn đáp 30%.
- Nộp `submission.zip` chứa `submission.csv`: `context_id,rank,meme_filename`; 2.000 dòng; rank 1..20; giữ nguyên tên file; không trùng ảnh (kể cả khác tên cùng SHA-256) trong một Top-20.
- **Ngày thi chỉ có 1 tiếng để nộp** → dùng kernel dự đoán sẵn (mục 4.3).
- Được dùng pretrained/fine-tune, phải nêu rõ nguồn mô hình và quy trình.

## 2. Dữ liệu

- `data/raw/context_A/` (giải nén từ `Downloads/context_A.zip`): `contexts.jsonl` 21.098 dòng, `media/` 9.732 ảnh (meme + ảnh context lẫn nhau).
- 5.903 meme (= 5.903 SHA, không có ảnh trùng nội dung), 3.018 thread.
- Mỗi dòng: `a_id`, `context{root, parent, reply, root_images, parent_images}`, `labels{function, stance, target, context_requirement, confidence}`, `meme`.
- **Không có `ocr_text`** dù đề có liệt kê → tự sinh bằng VLM (mục 5).
- Phân bố lệch: top-20 meme phổ biến đã cho Recall@20 = 0,376. Meme đúng của val: 27,7% chưa từng gặp ở train, 13,1% hiếm (1–2 lần).

## 2b. Gói chính thức Context A + B: quy trình (cập nhật 21/12/2026)

> Thay cho mô tả gói A cũ ở mục 2. Gói A cũ (05/12) được giữ ở `data/context_A_0512/`, không dùng nữa. Chi tiết số liệu: `BAO_CAO_CONTEXT_AB.md`.

**1. Giải nén** (thư mục `data/` đã bị `.gitignore` chặn, không lên git):
```bash
cd data && unzip -q ../context_A.zip && unzip -q ../context_B_reviewer_batch_139.zip
```
Cấu trúc sau khi giải nén: `data/context_A/{contexts.jsonl,media/}` (27.146 dòng) và `data/context_B/{contexts.jsonl,targets.jsonl,media/}` (200 query).

**2. Đọc dữ liệu** bằng adapter `context_ab` (`src/adapters/context_ab.py`), config `configs/context_ab.yaml`:
- Các dòng A trùng (context, meme) được gộp thành 11.077 occurrence; thư viện có 7.034 meme. Mỗi `a_id` trong `targets.jsonl` được quy về occurrence của nó, vì README của A coi các `a_id` cùng occurrence là đáp án tương đương.
- `Dataset.test_contexts` là 200 query B. `QuerySet` chứa đáp án của từng query: `target_occurrences` (theo occurrence) và `target_memes` (theo meme, khi chấm thì đổi sang SHA-256).
- Đường dẫn ảnh tính từ `data/` (có tiền tố `context_A/` hoặc `context_B/`). Tên file meme giữ nguyên.
- **Chống rò rỉ:** 140/200 context B trùng y hệt một context trong A. Trước khi train hoặc chạy kNN phải gọi `leak_free_occurrences(ds)`. Hàm này bỏ 628 occurrence, còn lại 10.449.

```python
from pathlib import Path
from src.adapters.context_ab import load_with_queries, leak_free_occurrences
ds, qs = load_with_queries(Path("data"))
train_occ = leak_free_occurrences(ds)
```

**3. Chấm điểm** (`src/metrics.py`), mỗi query có nhiều đáp án đúng:
- `hits_at_k`: Hit@20, tức có ít nhất một đáp án đúng trong top-20. Thước đo này giống Recall@20 của Đề.
- `answer_recall_at_k`: tỷ lệ đáp án tìm được, chia cho min(20, số đáp án).
- `reciprocal_ranks`: MRR@20.
- `summarize_multi(preds, truth)`: trả cả 3 metric kèm khoảng tin cậy bootstrap 95%. So sánh hai hệ thì dùng `paired_bootstrap`.
- Chấm theo meme: `truth = {q: {sha(m) for m in qs.target_memes[q]}}`, còn dự đoán là danh sách SHA theo thứ hạng.

**4. Kiểm tra:** `pytest -q` cho 106 pass. Test trên data thật (`tests/test_adapter_context_ab.py::test_real_package_counts`) tự bỏ qua nếu chưa giải nén.

**Tiếp theo:** chạy B1 popularity, B2 zero-shot và B3 kNN trên 200 query B (train bằng `train_occ`), ghi kết quả vào `BAO_CAO_TIEN_DO.md`.

## 3. Quy tắc làm việc

- **Mọi huấn luyện / đánh giá chạy trên Kaggle (GPU)**. Máy local chỉ đẩy code và tải tham số về; không train trên máy.
- Tài khoản Kaggle: đăng nhập bằng `kaggle auth login` (OAuth); `.env` chỉ cần `KAGGLE_USERNAME`. Không commit `.env`.
- Val = fold 0, **chia theo thread** (không rò rỉ root post giữa train/val).

## 4. Cách chạy

Cấu hình trong `.env` (mẫu: `.env.example`).

### 4.1 Huấn luyện + đánh giá + xuất tham số
```powershell
python tools/kaggle_run.py
```
Kernel `vimemerec-run`: preprocess → evaluate (val) → export (train toàn bộ). Tự tải về:
- `outputs/kaggle/<thời gian>/results/results.md` – bảng Recall@20, kể cả theo nhóm meme (cold/hiếm/vừa/phổ biến).
- `outputs/model/` – `bundle.joblib` (141 MB), `memes.csv`, `meta.json`: tham số cho app và kernel dự đoán.

Tuỳ chọn: `--status`, `--download`, `--update-data`, `--no-wait`. Biến `.env`: `RUN_CONFIG`, `RUN_ABLATION`, `RUN_EXPORT`, `RUN_USE_CAPTIONS`.

### 4.2 Chú thích meme bằng VLM (chạy 1 lần)
```powershell
python tools/kaggle_caption.py --limit 50
```
```powershell
python tools/kaggle_caption.py
```
Kernel `vimemerec-caption` (Qwen/Qwen2-VL-2B-Instruct, Apache-2.0) → `captions.jsonl`. Bản đầy đủ chạy vài giờ; xem `--status`, tải bằng `--download` (về `data/captions/`). Dùng trong huấn luyện: đặt `RUN_USE_CAPTIONS=1` rồi chạy lại 4.1.

### 4.3 Ngày thi: dự đoán 100 context (không huấn luyện)
```powershell
python tools/kaggle_predict.py --test "D:/duong_dan/test.zip"
```
Kernel `vimemerec-predict` dùng tham số từ output mới nhất của `vimemerec-run`, tự kiểm tra định dạng, tải về `outputs/submission/submission.zip`. Thử nghiệm: chạy thật 85 giây; cả quy trình ~5–10 phút (chưa tính hàng chờ GPU). Thêm `--test-file <tên>` nếu test có nhiều file; `--download-only` nếu bị ngắt.

### 4.4 App
```python
from src.app_predict import MemeRecommender
rec = MemeRecommender("outputs/model")
rec.recommend(root="...", parent="...", root_images=["a.jpg"], k=20)
```
Lần đầu tải model e5 + CLIP từ HuggingFace (~1–2 GB). Web chưa dựng.

## 5. Pipeline hiện tại

```
contexts.jsonl ─► preprocess (SHA-256, khoá thread, fold) ─► encode (đóng băng, cache)
  context: e5-base (root, parent) + CLIP ViT-B/32 (ảnh root, parent)
  meme:    CLIP ảnh + ocr_text (= chú thích VLM nếu bật) + trung bình reply train
─► Stage 1: 4 nguồn điểm  Popularity | Text (e5) | kNN | Dual-encoder (InfoNCE, numpy)
─► Chọn 300 ứng viên theo thứ tự: 200 phổ biến nhất, rồi mỗi nguồn góp meme MỚI
     (text 50, blend 20, dual 20, kNN 10), còn thiếu lấp bằng RRF
─► Stage 2: LightGBM LambdaRank (regularize mạnh), đặc trưng = điểm chuẩn hoá theo hàng + hạng
     + pragmatic (function/stance/target dự đoán)
─► Top-20 (mỗi ứng viên là 1 SHA → không trùng ảnh)
```

| File | Vai trò |
|---|---|
| `src/common.py` | đọc bảng (kể cả JSONL lồng `context`), chuẩn hoá cột, SHA, Recall@K |
| `src/preprocess.py` | bảng meme, chú thích VLM, khoá thread, chia fold |
| `src/encoders.py` | e5 / CLIP + cache |
| `src/models.py` | các nguồn điểm, bộ chọn ứng viên, reranker |
| `src/system.py` | ghép two-stage (OUTER học stage 1, INNER học reranker) |
| `src/evaluate.py` | bảng kết quả val + theo nhóm meme |
| `src/export.py` | huấn luyện toàn bộ, xuất `outputs/model` |
| `src/predict.py` | dự đoán từ tham số đã lưu + kiểm tra file nộp |
| `src/app_predict.py` | `MemeRecommender` cho app |
| `kaggle/*_entry.py` | script chạy trên Kaggle (huấn luyện, dự đoán, chú thích) |
| `tools/kaggle_*.py` | lệnh điều khiển từ máy |
| `configs/context_a.yaml` | cấu hình chính (GPU); `context_a_cpu.yaml` chỉ để thử pipeline |
| `docs/cai_tien_pipeline.md` | phân tích trần từng khâu và thứ tự cải tiến |

## 6. Kết quả (val fold 0, 4.220 dòng, Recall@20)

| Lần chạy (Kaggle) | Thay đổi | Ứng viên chứa meme đúng | Dual | Two-stage |
|---|---|---|---|---|
| 20/12 #1 | e5 + CLIP thật | 0,44 | 0,321 | 0,291 |
| 20/12 #2 | lr 3e-4, 300 ứng viên, reranker regularize + chuẩn hoá điểm | 0,51 | 0,184 | 0,365 |
| 20/12 #3 | lr 1e-3, suất text 150, thêm blend | 0,50 | 0,136 | 0,376 |
| **21/12 #5** | **ưu tiên 200 meme phổ biến, nguồn khác chỉ thêm meme mới** | **0,532** | 0,136 | **0,388** |

Baseline: Popularity 0,376 · Text e5 0,270 · kNN 0,107 · CLIP zero-shot 0,017 · ngẫu nhiên 0,003.

Theo nhóm meme đúng (lần 21/12 #5):

| | cold (1.170) | hiếm 1–2 (551) | vừa 3–10 (492) | phổ biến >10 (2.007) |
|---|---|---|---|---|
| Popularity | 0 | 0 | 0 | 0,790 |
| Text e5 | 0,001 | 0,004 | 0,016 | 0,562 |
| CLIP zero-shot | 0,024 | 0,022 | 0,022 | 0,009 |
| Two-stage | 0 | 0 | 0,002 | 0,815 |

→ Mức tăng chỉ đến từ meme phổ biến; 41% val (cold + hiếm) vẫn 0%, vì meme chưa gặp không có văn bản nào (không reply, không OCR).

Trần đo từ dữ liệu (không train), chi tiết trong `docs/cai_tien_pipeline.md`:
- Popularity top-100 / 300 / 1000 chứa meme đúng: 0,46 / 0,53 / 0,60.
- Biết **chính xác** nhãn function rồi lấy meme phổ biến theo nhãn: 0,386 (chỉ +0,01) → pragmatic không giúp Recall, chỉ giữ để giải thích.
- Ảnh root của val từng xuất hiện ở train: 0,2%.

## 7. Đang làm / việc tiếp theo

1. **[Đang chạy]** Chú thích VLM cho meme.
   - Thử 1 (Qwen2-VL-2B, 1 câu lệnh tiếng Việt dài): nhanh (50 meme / 0,6 phút → ~70 phút cho 5.903) nhưng **hỏng**: model chép lại câu lệnh như "chữ trong ảnh", lan man.
   - Thử 2 (đang chạy 21/12): Qwen2.5-VL-3B, tách 2 câu lệnh ngắn (đọc chữ / mô tả 1 câu tiếng Anh), lọc câu trả lời lặp lại câu lệnh. Kết quả ở `data/captions/captions.jsonl` sau `kaggle_caption.py --download`.
   - Nếu ổn: chạy toàn bộ 5.903 meme → `RUN_USE_CAPTIONS=1` → huấn luyện lại, xem nhóm cold/hiếm có thoát 0% không.
2. Đổi encoder mạnh hơn (bge-m3 / e5-large; jina-clip-v2 / SigLIP multilingual) — giữ nếu tăng ≥ 0,02.
3. Fine-tune encoder (context ↔ mô tả meme) có trừ popularity, thay dual-encoder numpy.
4. Cross-encoder (bge-reranker-v2-m3) làm đặc trưng cho reranker; quét tham số reranker trong 1 kernel.
5. Chú thích ảnh root/parent bằng VLM (41% root không có chữ) — cần chạy VLM cả lúc dự đoán.
6. Dựng web: nhập context → lưới Top-20 ảnh + điểm + giải thích pragmatic.

## 8. Lưu ý đã biết

- Dual-encoder numpy không ổn định (0,32 → 0,14 khi đổi lr); hiện chủ yếu học lại độ phổ biến.
- Reranker không regularize thì học thuộc INNER (100% in-sample, val 0,25); regularize mạnh thì bám popularity.
- `src/infer.py` cũ huấn luyện lại từ đầu → **không dùng ngày thi**, dùng `src/predict.py` / `tools/kaggle_predict.py`.
- `configs/default.yaml`, `synthetic.yaml`, `tools/make_synthetic.py`: phần dữ liệu giả từ trước khi có dataset thật.
- README của dự án ContextVLM (`Downloads/README.md`, `project.zip`) đã được đánh giá: giải bài toán khác (đoán nhãn khi đã biết meme), số truy hồi có rò rỉ → không dùng.
