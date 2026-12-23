# Báo cáo tiến độ ViMemeRec – xây dựng pipeline

> Cập nhật: 21/12/2026 (thêm mục 11). Bản 10/12 trên nhánh `claude/festive-pasteur-su7e1y`; cập nhật 21/12 trên nhánh `claude/brave-einstein-8crd12`.
> Phạm vi giai đoạn này: **chỉ dựng pipeline và chạy thử trên data giả, chưa train mô hình thật**. Mọi số liệu trong báo cáo này lấy từ data giả, chỉ chứng minh code chạy đúng và **không dùng cho report môn học**.

---

## 1. Bài toán (nhắc lại)

| Mục | Nội dung |
|---|---|
| Input | Context hội thoại: root post, parent comment, ảnh đi kèm, metadata thread |
| Output | Top-20 meme trong thư viện cho mỗi context, không trùng ảnh (kể cả khác tên nhưng cùng SHA-256) |
| Metric | Recall@20 = Hit@20 trên 100 context ẩn |
| Điểm | 0,3 Annotation + 0,4 Hidden test + 0,3 Vấn đáp |
| File nộp | `submission.zip` chứa `submission.csv` (`context_id,rank,meme_filename`, đúng 2.000 dòng) |
| Mốc | Annotation đã xong · **Lịch đã dời:** report nộp 23/12 · thi và vấn đáp 26/12 |

## 2. Hiện trạng dữ liệu

> **Cập nhật 21/12:** đã có gói A đầy đủ (27.146 dòng) và gói B kèm `targets.jsonl`. Phân tích chi tiết ở `BAO_CAO_CONTEXT_AB.md`; phần dưới đây là hiện trạng ngày 10/12.

`context_A.zip` (05/12) **chưa phải** dataset chính thức của giai đoạn 2:

| Đề hứa (§4.1) | Thực tế trong `context_A` |
|---|---|
| occurrence_id, meme_id (SHA-256), thread_depth, ocr_text | Chỉ có `a_id`, `context`, `labels`, `meme`; không có SHA, OCR, thread_depth |
| Cấp sau verification | Ra ngày 05/12, trước hạn gán nhãn 11/12 |
| Nhãn đã xác minh | 21.098 dòng nhưng chỉ **9.330 occurrence** khác nhau: nhãn của nhiều người gán, lặp tới 136 lần |

README của chính file này mô tả nó là "tập tra cứu chung". Vì vậy context_A chỉ được dùng để kiểm tra adapter đọc đúng định dạng thật.

**Quyết định đã chốt:** dùng PyTorch; data chính thức sẽ có `thread_id`; chưa train gì cho tới khi có data chính thức.

## 3. Kiến trúc pipeline

```
Nguồn dữ liệu ─► adapter ─► schema chung ─► data_io (SHA-256, bảng meme, khoá thread, GroupKFold)
                                                │
                                                ▼
                     inputs (ghép context / meme) ─► encoder + cache .npy
                                                │
              ┌─────────────────────────────────┼───────────────────────────────┐
              ▼                                 ▼                               ▼
   4 baseline (popularity, zero-shot,     dual-encoder (adapter residual,   fusion (z-score,
   centroid, kNN)                         InfoNCE, mask SHA)                trọng số lồng nhau)
              └─────────────────────────────────┬───────────────────────────────┘
                                                ▼
                       Top-20 không trùng SHA ─► submission.zip ─► validator
```

| Module | Vai trò |
|---|---|
| `src/schema.py` | Dataclass bất biến `Context`, `Labels`, `Occurrence`, `Dataset` theo Đề §4.1. `Context` không chứa reply |
| `src/adapters/` | `fake`, `context_a` (gộp 21.098 → 9.330 occurrence, nhãn theo đa số), `official` (khung trống) |
| `src/data_io.py` | SHA-256 có cache, bảng meme theo SHA, khoá thread, GroupKFold dừng ngay nếu rò thread |
| `src/inputs.py` | Context = "Bài đăng/Bình luận" + tối đa 2 ảnh (bỏ trùng SHA); meme = ảnh + OCR; không dùng `reply_text` |
| `src/encoders.py`, `src/qwen_embedder.py` | Interface chung; HashingEncoder để test; wrapper Qwen3-VL-Embedding-2B nạp lười |
| `src/embedding_cache.py` | Cache `.npy` theo (encoder, vai trò, text, SHA ảnh) |
| `src/baselines.py` | popularity, zero-shot, centroid, kNN (50 hàng xóm, vote sim²) |
| `src/dual_encoder.py` | Mô hình chính: adapter residual hạng thấp + InfoNCE hai chiều |
| `src/rank.py` | Gộp điểm z-score, lưới trọng số, chọn trọng số lồng nhau |
| `src/metrics.py` | Recall@K, bootstrap CI (theo cụm thread), paired bootstrap |
| `src/evaluate.py` | CV 5 fold theo thread cho mọi phương pháp + fusion |
| `src/train_final.py` | Train lại trên toàn bộ data, lưu `model.pt`, `fusion.json`, `manifest.json` |
| `src/predict.py` | Kiểm tra manifest, gộp điểm, Top-20, zip, validator |
| `src/validate_submission.py`, `src/submission.py` | Kiểm tra file nộp; file dự phòng popularity |

## 4. Encoder: Qwen3-VL-Embedding-2B

- Nguồn: [model card](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B), [repo chính thức](https://github.com/QwenLM/Qwen3-VL-Embedding), giấy phép Apache-2.0. Vector 2048 chiều, 33 ngôn ngữ (có tiếng Việt), nhận ảnh + text trong cùng một input.
- Ràng buộc phần cứng: Kaggle T4 và RTX 2060 đều là Turing (compute 7.5): **không bf16, không FlashAttention-2**. RTX 2060 (6 GB, desktop chiếm ~1,2 GB) không đủ chỗ an toàn → encode bằng Qwen chỉ chạy trên Kaggle.
- Cấu hình cho T4: `float16` (đường lùi `float32`), `attn_implementation="sdpa"`, `max_pixels=401.408` (~392 token ảnh), `max_length=512`, batch 16 (meme) / 8 (context), tự giảm nửa batch khi tràn bộ nhớ.
- Wrapper viết lại theo mã nguồn chính thức: instruction ở system prompt, ảnh trước text, pooling token cuối theo attention mask, chuẩn hoá L2. Khác bản gốc: **không giấu lỗi ảnh** (bản gốc thay cả batch bằng "NULL").
- **Chưa chạy thật lần nào.** Trước khi encode cả thư viện phải qua 3 bước kiểm tra (KE_HOACH_PIPELINE.md §7.4): pooling đúng theo ví dụ model card, fp16 khớp fp32 (cosine > 0,99), đo bộ nhớ và tốc độ.

## 5. Mô hình và cách đánh giá

**Dual-encoder (PyTorch):**
- Mỗi tháp: adapter residual hạng thấp f(x) = normalize(x + B·A·x), B khởi tạo 0, hạng 256 → lúc chưa train mô hình **đúng bằng zero-shot**, train chỉ học phần hiệu chỉnh.
- InfoNCE hai chiều, τ học được (khởi tạo 0,05); negative = meme của context khác trong batch + 64 meme ngẫu nhiên; **che cột cùng SHA với positive** (false negative).
- Early stopping theo Recall@20 trên 15% thread của phần train; mô hình cuối train lại trên toàn bộ data với trung vị epoch tốt nhất.

**Đánh giá trung thực:**
- CV GroupKFold 5 fold theo thread: không thread nào nằm ở cả train và val.
- Khoảng tin cậy 95% bằng bootstrap **theo cụm thread** (occurrence cùng thread không độc lập).
- So cặp với popularity (paired bootstrap).
- Trọng số fusion chọn **lồng nhau**: fold f dùng trọng số tốt nhất trên các fold khác → điểm fusion không lạc quan giả.

**File nộp:** validator bắt đủ 10 kiểu lỗi cố ý (sai header, thiếu dòng, rank 21, trùng rank, trùng SHA khác tên, sai đuôi file, context lạ, rank không phải số, thừa cột, ô rỗng) và zip sai cấu trúc.

## 6. Tiến độ theo kế hoạch

| Giai đoạn | Nội dung | Trạng thái |
|---|---|---|
| P0 | `.gitignore` chặn data, config, pytest | Xong |
| P1 | Schema, data giả, adapter, SHA, khoá thread, GroupKFold | Xong |
| P2 | Recall@20 + CI, validator, file dự phòng popularity | Xong |
| P3 | Encoder, cache `.npy`, wrapper Qwen (chưa chạy thật) | Xong phần code |
| P4 | 4 baseline + CV theo thread | Xong |
| P5 | Dual-encoder InfoNCE | Xong phần code, chưa train thật |
| P6 | Fusion, train_final, predict → submission.zip | Xong |
| P7 | Notebook Kaggle (00–03), reranker LightGBM (tuỳ chọn) | Chưa làm |
| P8 | Adapter data chính thức → encode, train, ablation | Chờ data |

Quy mô: 20 module (~2.300 dòng) trong `src/`, 15 file test (~1.060 dòng), **96/96 test pass**.

## 7. Chạy thử trên DATA GIẢ (không dùng cho report)

Data giả: 300 meme (310 file, 10 cặp trùng SHA), 887 occurrence, 400 thread, 100 context test. CV 5 fold theo thread, HashingEncoder (không phải encoder thật):

| Phương pháp | Recall@20 | CI 95% | Hơn popularity |
|---|---|---|---|
| popularity | 0,437 | 0,405–0,469 | — |
| zero-shot | 0,214 | 0,187–0,243 | −0,223 |
| centroid | 0,641 | 0,609–0,674 | +0,204 |
| kNN | 0,649 | 0,618–0,680 | +0,212 |
| dual-encoder | 0,591 | 0,555–0,627 | +0,153 |
| fusion | 0,710 | 0,680–0,741 | +0,273 |

- Trọng số fusion cuối: gốc dual-encoder, kNN 0,5, popularity 0,1, centroid 0.
- Cả 3 lệnh `evaluate → train_final → predict` chạy CPU khoảng 12 giây; riêng predict khoảng 3 giây. File nộp qua validator: hợp lệ, 100 context.
- Zero-shot thấp vì HashingEncoder chỉ khớp chữ thô; với Qwen kết quả sẽ khác.

## 8. Cách chạy

```bash
~/miniconda3/bin/python -m pytest -q
~/miniconda3/bin/python scripts/make_fake_data.py --out data/fake
~/miniconda3/bin/python -m src.evaluate --config configs/fake.yaml
~/miniconda3/bin/python -m src.train_final --config configs/fake.yaml
~/miniconda3/bin/python -m src.predict --config configs/fake.yaml --answers data/fake/test_answers.jsonl
~/miniconda3/bin/python -m src.submission --config configs/fake.yaml   # file dự phòng popularity
```

Data thật: đổi sang `configs/default.yaml` sau khi viết `src/adapters/official.py`.

## 9. Quy trình trên Kaggle (dự kiến)

| Notebook | Việc | Tài nguyên |
|---|---|---|
| 00_download_model | Tải Qwen3-VL-Embedding-2B, lưu thành Kaggle Dataset | Internet, không GPU |
| 01_encode | 3 bước kiểm tra, encode thư viện + context train, lưu theo shard | T4×2, 1 lần |
| 02_train | CV, baseline, dual-encoder, ablation, 3 seed, train_final | Nhẹ, có thể CPU |
| 03_exam_day | Encode 100 context test → predict → validator | T4, mục tiêu < 30 phút |

## 10. Rủi ro và việc tiếp theo

**Rủi ro**
- Wrapper Qwen chưa chạy thật; API `transformers` 5.x có thể khác 4.57 → ghim phiên bản trên Kaggle.
- Data chính thức có thể đến sát hạn report 14/12: phần Proposed Method / Experimental Setup viết được ngay từ báo cáo này.
- Popularity rất mạnh do long-tail: mô hình chính phải thắng vượt ngoài CI.

**Việc tiếp theo**
1. P7: dựng 4 notebook Kaggle; chạy notebook 00 và bước kiểm tra Qwen trên vài ảnh giả.
2. Hỏi thầy: định dạng data chính thức và test, thư viện ứng viên ngày thi, có `ocr_text` và tập validation không.
3. Khi có data: viết `adapters/official.py` → encode → CV → ablation → error analysis → train_final.
4. Diễn tập ngày thi 20/12; thi và vấn đáp 21/12.

---

## 11. Cập nhật 21/12/2026 – Phần A: chuẩn bị bài nộp tối thiểu

Lịch mới: nộp report **23/12**, thi và vấn đáp **26/12**. Dữ liệu `data/context_A/` (gói A đầy đủ) và `data/context_B/` (batch 139) đã giải nén, không đưa lên git.

| Việc | Kết quả |
|---|---|
| Môi trường | Cài `requirements.txt`; `pytest -q`: **95 pass, 1 skip** |
| Adapter cũ `context_a` trên gói A mới | Đọc được không cần sửa: 27.146 dòng → **11.077 occurrence**, **7.034** meme (theo SHA-256, không có hai file cùng SHA) |
| File nộp dự phòng popularity | `outputs/context_ab/fallback_popularity/submission.zip`: top-20 meme phổ biến nhất của A, dùng thử cho 200 `query_id` của B (4.000 dòng) → validator **HỢP LỆ** |
| Đường lùi CPU | Không cần GPU; đọc dữ liệu đến đóng zip khoảng **17 giây** |

**Ghi chú**
- Meme phổ biến nhất chỉ chiếm 72/11.077 occurrence, nên popularity dự kiến cho Recall@20 thấp. Con số thật sẽ đo ở phần B.
- Test bị skip (`tests/test_adapters.py:92`) viết cho gói A cũ (9.330 occurrence) và tìm dữ liệu ở `data/context_A/contexts.jsonl`. Sẽ sửa theo gói mới ở phần B.
- Thư viện ứng viên ngày thi chưa được công bố; file dự phòng hiện dùng thư viện A.
- Việc "kNN/centroid chạy CPU tốt hơn popularity" gộp vào phần B vì cần adapter và metrics nhiều đáp án để so sánh.

**Tiếp theo (phần B):** `src/adapters/context_ab.py`, metrics cho nhiều đáp án đúng (Hit@20, Recall@20, MRR, CI bootstrap), giao thức đánh giá trên 200 query B, cập nhật config.


---

## 12. Cập nhật 21/12/2026 – Phần B (bước 1–3): adapter, metrics, config cho gói A/B

| Việc | Kết quả |
|---|---|
| Dữ liệu | Giải nén gói A mới vào `data/context_A/` (27.146 dòng) và gói B vào `data/context_B/` (200 query + `targets.jsonl`). Gói A cũ (05/12) được đổi tên thành `data/context_A_0512/`, không dùng nữa |
| Test cũ bị skip | `tests/test_adapters.py`: test dữ liệu thật đổi sang số của gói mới (**11.077** occurrence, **7.034** meme). Test này giờ chạy được |
| Config | `configs/context_ab.yaml`: adapter `context_ab`, `root: data`, `out_dir: outputs/context_ab`. Phần encoder và dual-encoder giống `default.yaml` |
| Adapter | `src/adapters/context_ab.py`. `load_with_queries(root)` trả về `Dataset` (occurrence A đã gộp, `test_contexts` = 200 query B) và `QuerySet` (`target_occurrences`, `target_memes`, `query_memes`). Mỗi `a_id` được quy về occurrence của nó, vì README của A coi các `a_id` cùng occurrence là đáp án tương đương. `a_id` lạ thì báo lỗi. Đọc toàn bộ mất ~0,6 giây |
| Chống rò rỉ | **140/200 context B trùng y hệt một context trong A.** `leak_free_occurrences(ds)` bỏ **628** occurrence có context trùng một query B, còn lại **10.449** dùng để train hoặc kNN |
| Metrics | `src/metrics.py` thêm `answer_recall_at_k` (tỷ lệ đáp án tìm được, chia cho min(k, số đáp án)), `reciprocal_ranks` (MRR@k), `summarize_multi` (Hit@20, Recall@20, MRR@20, mỗi chỉ số kèm CI bootstrap 95%) |
| Test | Thêm `tests/test_adapter_context_ab.py` (5 test, có 1 test trên dữ liệu thật) và 5 test metric. `pytest -q`: **106 pass** |

**Quy trình dùng**
```python
from pathlib import Path
from src.adapters.context_ab import load_with_queries, leak_free_occurrences
ds, qs = load_with_queries(Path("data"))      # data/context_A + data/context_B
train_occ = leak_free_occurrences(ds)          # bắt buộc trước khi train hoặc chạy kNN
# chấm theo meme: truth = {q: {sha(m) for m in qs.target_memes[q]}}; preds = {q: [sha theo thứ hạng]}
```

**Ghi chú**
- Targets đã khép kín theo occurrence ở 192/200 query. 8 query còn lại chỉ liệt kê một phần các `a_id` của occurrence; adapter vẫn quy chúng về occurrence.
- Gói A/B không có `thread_id`. Split dùng khoá dự phòng trong `data_io` (băm root text + SHA ảnh root).

**Tiếp theo (bước 4):** chạy B1 popularity, B2 zero-shot, B3 kNN trên 200 query B, train bằng `train_occ`, ghi bảng Hit@20 / Recall@20 / MRR@20 kèm CI.

---

## 13. Cập nhật 21/12/2026 – Phần B bước 4: baseline trên 200 query B

Chạy bằng lệnh `python scripts/eval_context_ab.py --config configs/context_ab_cpu.yaml`, chỉ dùng CPU, hết khoảng 1 phút 40 giây (encode 97 giây). Kết quả được ghi vào `outputs/context_ab_cpu/baselines_context_ab.md`.
Encoder là `hashing` (feature hashing từ + ảnh thu nhỏ 8×8, **không phải model pretrained**). Thư viện gồm 7.034 meme, chấm theo SHA-256, k = 20, CI là bootstrap 95% trên 200 query.

| Lọc train | Số occurrence train | Baseline | Hit@20 [CI 95%] | MRR@20 [CI 95%] |
|---|---|---|---|---|
| context | 10.449 | B1 popularity | **0,435** [0,365–0,505] | 0,160 [0,124–0,198] |
| context | 10.449 | B2 zero-shot (hashing) | 0,005 [0,000–0,015] | 0,005 [0,000–0,015] |
| context | 10.449 | B3 centroid | 0,120 [0,075–0,165] | 0,040 [0,019–0,063] |
| context | 10.449 | B4 kNN (50 láng giềng) | 0,100 [0,060–0,145] | 0,049 [0,026–0,076] |
| thread | 10.078 | B1 popularity | **0,425** [0,355–0,495] | 0,160 [0,124–0,198] |
| thread | 10.078 | B2 zero-shot (hashing) | 0,005 [0,000–0,015] | 0,005 [0,000–0,015] |
| thread | 10.078 | B3 centroid | 0,110 [0,070–0,155] | 0,016 [0,008–0,024] |
| thread | 10.078 | B4 kNN (50 láng giềng) | 0,035 [0,010–0,060] | 0,009 [0,003–0,017] |

- **context**: bỏ các occurrence A có context trùng y hệt query. Ở mức này vẫn còn các occurrence cùng bài gốc nhưng khác parent.
- **thread**: bỏ thêm mọi occurrence A cùng bài gốc với query, tức cùng khoá băm root text + SHA ảnh root. Chế độ này gần với test ẩn nhất (context hoàn toàn mới), nên **dùng làm số chính**.

**Nhận xét**
- Recall@20 (tỷ lệ đáp án) trùng hoàn toàn với Hit@20. Lý do là mọi A đúng của một query đều dùng cùng một meme, nên ở mức meme mỗi query chỉ có đúng 1 đáp án. Vì vậy bảng chỉ ghi Hit@20.
- **Popularity rất mạnh (≈ 0,43)**. Mô hình chính phải vượt khoảng tin cậy của nó, tức cần Hit@20 > 0,50.
- B2 zero-shot với hashing gần bằng 0. Kết quả này đúng như dự kiến: meme không có OCR nên phần text của meme rỗng, còn ảnh thu nhỏ của context không giống ảnh meme. Con số này **không phải B2 thật**, chỉ chứng tỏ pipeline chạy được. B2 thật cần encode bằng Qwen3-VL-Embedding-2B trên Kaggle (`configs/context_ab.yaml`). GPU trên máy local (RTX 2060) không dùng được vì torch báo driver quá cũ.
- kNN giảm mạnh từ 0,100 xuống 0,035 khi chuyển từ lọc context sang lọc thread. Như vậy phần lớn "tín hiệu" của kNN với hashing đến từ việc khớp lại cùng bài gốc. Đây là bằng chứng cho thấy bắt buộc phải lọc theo thread.
- Centroid ít bị ảnh hưởng hơn (0,120 → 0,110). Dù vậy, cả B3 lẫn B4 đều thua popularity khi dùng encoder hashing.

**Tiếp theo:** encode bằng Qwen trên Kaggle để có B2/B3/B4 thật. Sau đó thử kết hợp popularity với kNN/centroid, và tune trọng số bằng CV trên A (không tune trên B).

---

## 14. Cập nhật 22/12/2026 – Baseline với Qwen3-VL-Embedding-2B và khác biệt phân bố A/B

Chạy trên Kaggle T4, fp16, `configs/context_ab.yaml`, encode hết 2.014 giây (khoảng 34 phút). Hit@20 trên 200 query B, CI bootstrap 95%.

| Baseline | Lọc context (10.449 occ.) | Lọc thread (10.078 occ.) | Hashing, lọc thread (mục 13) |
|---|---|---|---|
| popularity | 0,435 [0,365–0,505] | 0,415 [0,345–0,485] (*) | 0,425 |
| zero-shot | 0,015 [0,000–0,035] | 0,015 [0,000–0,035] | 0,005 |
| centroid | 0,245 [0,185–0,305] | **0,230** [0,175–0,290] | 0,110 |
| kNN | 0,135 [0,090–0,185] | **0,090** [0,050–0,130] | 0,035 |

(*) Popularity không phụ thuộc encoder. 0,415 và 0,425 khác nhau vì 6 meme cùng số lần dùng tranh một chỗ cuối top-20, và numpy trên hai máy chọn khác nhau. `top_k_indices` nay xử lý hoà tất định; con số dùng từ đây là **0,425**.

**Kiểm tra encoder:** fp16 so với fp32 có cosine thấp nhất 0,9990, không có NaN. Ví dụ văn bản trên model card ra 0,8159 (công bố 0,8160). Ở `max_pixels` = 401.408, ví dụ có ảnh ra 0,752 / 0,723 (công bố 0,716 / 0,705).

**A và B khác phân bố, ảnh hưởng tới mọi kết luận**
- Popularity đạt 0,425 trên B nhưng chỉ **0,040** khi CV theo bài gốc trên A (mỗi occurrence tính bằng nhau).
- Khi tính mỗi occurrence theo số lượt được gán nhãn, popularity trên A lên 0,351, gần với B. Meme dùng từ 12 lần trở lên chiếm 5% occurrence của A, 38% số dòng nhãn và 44% query B.
- Như vậy B nghiêng mạnh về meme phổ biến. Đề không nói 100 context ẩn được chọn theo cách nào, nên popularity có thể rất mạnh hoặc gần như vô dụng trong ngày thi. Từ đây báo cáo cả hai phân bố, không kết luận chỉ dựa vào B.

**Bước tiếp theo:** `scripts/train_context_ab.py`: CV 5 fold trên A, train dual-encoder, chọn trọng số gộp điểm trên A theo cả hai cách tính trung bình, rồi chấm một lần trên B.

---

## 15. Kết quả 22/12/2026 – Dual-encoder và gộp điểm (Qwen)

`scripts/train_context_ab.py`, Kaggle T4. Train trên 10.078 occurrence A (3.090 bài gốc, đã loại bài gốc trùng với query B), CV 5 fold theo bài gốc. Trọng số gộp chọn trên A, B chỉ dùng để chấm. Hit@20.

| Phương pháp | A, trung bình đều [CI 95%] | A, theo lượt gán | B [CI 95%] | B: chênh với popularity [CI 95%] |
|---|---|---|---|---|
| popularity | 0,040 [0,035–0,046] | 0,351 | 0,425 [0,355–0,495] | – |
| zero-shot | 0,024 [0,020–0,028] | 0,022 | 0,015 [0,000–0,035] | −0,410 [−0,480–−0,340] |
| centroid | 0,037 [0,033–0,042] | 0,230 | 0,230 [0,175–0,290] | −0,195 [−0,255–−0,135] |
| kNN | 0,025 [0,021–0,029] | 0,068 | 0,090 [0,050–0,130] | −0,335 [−0,405–−0,265] |
| dual-encoder | 0,031 [0,026–0,037] | 0,046 | 0,045 [0,020–0,075] | −0,380 [−0,450–−0,310] |
| fusion, chọn theo trung bình đều | **0,050** [0,045–0,056] | 0,349 | 0,415 [0,345–0,485] | −0,010 [−0,035–+0,015] |
| fusion, chọn theo lượt gán | 0,049 [0,044–0,055] | **0,370** | **0,430** [0,360–0,500] | +0,005 [−0,010–+0,025] |

Trọng số (gốc dual-encoder = 1): trung bình đều → popularity 1, centroid 2, kNN 0; theo lượt gán → popularity 2, centroid 2, kNN 0. Dual-encoder tốt nhất ở epoch 4–6, bản cuối train 5 epoch.

**Nhận xét**
- Trên B, chưa có phương pháp nào hơn popularity một cách có ý nghĩa: chênh +0,005 là 1 query trong 200, CI chứa 0. Tiêu chí 3.8 trong ROADMAP (hơn popularity vượt CI) **chưa đạt trên B**.
- Trên A, fusion hơn popularity **có ý nghĩa** (paired bootstrap theo bài gốc): +0,0100 [+0,0063–+0,0140] khi chọn theo trung bình đều, +0,0090 [+0,0063–+0,0121] khi chọn theo lượt gán, tức tăng tương đối khoảng 22–25%. Không nguồn điểm đơn lẻ nào hơn popularity trên A.
- Học contrastive có tác dụng so với zero-shot: 0,024 → 0,031 trên A, 0,015 → 0,045 trên B. Khi đứng một mình, dual-encoder vẫn thua popularity.
- kNN nhận trọng số 0 ở cả hai cách chọn, tức không bổ sung gì khi đã có centroid.
- Chạy lại trên CPU của máy local từ `emb_cache` cho kết quả trùng với Kaggle (chỉ kNN lệch 0,001 ở A), hết 2 phút 26 giây.

---

## 16. Cải tiến nhóm 1 (22/12/2026)

**1.2 Dành chỗ trong top-20 cho dual-encoder** (`src/slots.py`, `scripts/exp_slots.py`). Giữ 20−s meme đầu của mô hình gộp, s chỗ cuối lấy từ dual-encoder. So từng cặp với mô hình chốt (A 0,0492 · B 0,430):

| Số chỗ | A | Chênh trên A [CI 95%] | A theo lượt gán | B | Chênh trên B [CI 95%] |
|---|---|---|---|---|---|
| 1 | 0,0536 | +0,0044 [+0,0027–+0,0061] | 0,370 | 0,425 | −0,005 [−0,015–0,000] |
| 2 | 0,0540 | +0,0048 [+0,0027–+0,0070] | 0,367 | 0,425 | −0,005 [−0,015–0,000] |
| 4 | 0,0542 | +0,0050 [+0,0024–+0,0076] | 0,360 | 0,420 | −0,010 [−0,025–0,000] |
| 6 | 0,0535 | +0,0043 [+0,0013–+0,0073] | 0,351 | 0,400 | −0,030 [−0,055–−0,010] |
| 10 | 0,0520 | +0,0028 [−0,0011–+0,0069] | 0,329 | 0,385 | −0,045 [−0,075–−0,020] |

- Chọn lồng nhau theo trung bình đều: +0,0043 [+0,0018–+0,0068], toàn A chọn 4 chỗ. Chọn theo lượt gán: giữ 0 chỗ, không cải thiện.
- Chỉ cho meme gặp tối đa 2 lần vào chỗ riêng thì không hơn cho mọi meme.
- 1–2 chỗ là điểm cân bằng: A tăng 9–10%, B mất 1 query.

**1.1 OCR + mô tả meme** (`scripts/describe_memes.py`, `scripts/encode_meme_variants.py`, `scripts/exp_meme_text.py`, `notebooks/02_mo_ta_meme.ipynb`). Qwen3-VL-4B-Instruct (Apache-2.0, đóng băng) đọc đủ 7.034 meme trên 2 GPU T4; 4.794 meme có chữ, 56 câu trả lời (0,8%) không đọc được nên chỉ dùng ảnh. Encode lại meme theo 3 biến thể và train lại dual-encoder trên cùng các fold:

| Cách làm | Meme encode bằng | A | Chênh trên A [CI 95%] | A theo lượt gán | B | Chênh trên B [CI 95%] |
|---|---|---|---|---|---|---|
| Dual-encoder | chỉ ảnh | 0,0313 | mốc | 0,046 | 0,045 | mốc |
| Dual-encoder | ảnh + chữ | 0,0312 | −0,0001 [−0,0028–+0,0025] | 0,046 | 0,040 | −0,005 [−0,030–+0,015] |
| Dual-encoder | ảnh + chữ + mô tả | 0,0344 | +0,0032 [0,0000–+0,0063] | 0,053 | 0,030 | −0,015 [−0,045–+0,015] |
| Dual-encoder | chỉ chữ + mô tả | 0,0281 | −0,0032 [−0,0069–+0,0004] | 0,043 | 0,045 | 0,000 [−0,025–+0,030] |
| Gộp (mô hình chốt) | chỉ ảnh | 0,0492 | mốc | 0,371 | 0,430 | mốc |
| Gộp | ảnh + chữ | 0,0489 | −0,0003 [−0,0018–+0,0012] | 0,368 | 0,425 | −0,005 [−0,015–0,000] |
| Gộp | ảnh + chữ + mô tả | 0,0489 | −0,0003 [−0,0022–+0,0017] | 0,371 | 0,435 | +0,005 [0,000–+0,015] |
| Gộp | chỉ chữ + mô tả | 0,0483 | −0,0009 [−0,0027–+0,0009] | 0,371 | 0,435 | +0,005 [−0,015–+0,025] |

- Không biến thể nào cải thiện mô hình gộp. Chênh +0,005 trên B là đúng 1 query.
- Dual-encoder dùng riêng có thể nhích lên khi thêm mô tả (+0,0032), nhưng khoảng tin cậy chạm 0 và đây là 1 trong nhiều phép so, nên chưa coi là bằng chứng. Kết hợp với 2 chỗ cũng chỉ 0,0541 so với 0,0540 khi chỉ dùng ảnh.
- Nguyên nhân khả dĩ (chưa kiểm chứng): mô tả quá chung chung. 89% câu "tình huống dùng" có từ "hài hước", nên khó phân biệt meme này với meme khác; encoder cũng đã tự đọc được một phần chữ trong ảnh.
- **Quyết định:** giữ meme chỉ encode bằng ảnh. Đây là một dòng ablation cho report.

## 17. Cải tiến nhóm 2 (22/12/2026)

`scripts/exp_dual_tuning.py`, chạy trên CPU. Mỗi cấu hình đổi đúng một tham số so với gốc (lr 1e-3, temperature 0,05, hạng 256). B chỉ chấm cho cấu hình gốc, bản 3 seed và cấu hình được chọn trên A.

| Mô hình gộp với dual-encoder | A | Chênh trên A [CI 95%] | A theo lượt gán | B |
|---|---|---|---|---|
| gốc, seed 0 (mô hình chốt) | 0,0492 | mốc | 0,371 | 0,430 |
| gốc, seed 1 | 0,0486 | −0,0006 [−0,0025–+0,0013] | 0,371 | 0,425 |
| gốc, seed 2 | 0,0485 | −0,0007 [−0,0025–+0,0011] | 0,369 | 0,425 |
| **2.1 trung bình 3 seed** | 0,0495 | +0,0003 [−0,0009–+0,0015] | 0,373 | 0,430 |
| lr 3e-4 | 0,0489 | −0,0003 [−0,0017–+0,0012] | 0,372 | – |
| lr 3e-3 | 0,0434 | −0,0059 [−0,0089–−0,0032] | 0,353 | – |
| temperature 0,02 | 0,0434 | −0,0059 [−0,0089–−0,0032] | 0,353 | – |
| temperature 0,10 | 0,0495 | +0,0003 [−0,0011–+0,0018] | 0,373 | 0,435 |
| hạng 64 | 0,0482 | −0,0010 [−0,0026–+0,0006] | 0,368 | – |
| hạng 512 | 0,0479 | −0,0013 [−0,0030–+0,0004] | 0,367 | – |

- **2.1:** trung bình 3 seed không tăng rõ, nhưng ngang hoặc hơn cả 3 seed riêng lẻ và không còn phụ thuộc may rủi của một seed. Cộng thêm 2 chỗ: A 0,0557 (+0,0064 [+0,0039–+0,0093] so với mô hình chốt), B 0,425. So với 1 seed + 2 chỗ: +0,0017 [−0,0002–+0,0038], chưa có ý nghĩa thống kê.
- **2.2:** chọn lồng nhau cho 0,0491 (trung bình đều) và 0,0490 (theo lượt gán), không hơn mô hình chốt. Giữ tham số gốc.
- lr 3e-3 và temperature 0,02: early stopping quay về epoch 0 ở cả 5 fold, tức dual-encoder không học được gì hơn zero-shot nên hai dòng trùng số.
- Dual-encoder dùng riêng dao động theo seed 0,0281–0,0313. Mức +0,0032 của "ảnh + chữ + mô tả" ở mục 16 bằng đúng độ dao động này, thêm lý do để không dùng.
- **Đề xuất:** thay dual-encoder 1 seed bằng trung bình 3 seed, giữ nguyên tham số và trọng số gộp.

## 18. Nhóm 3: reranker Qwen3-VL-Reranker-2B (22/12/2026)

- Cách làm: mô hình 3 seed chọn 100 ứng viên, reranker đóng băng chấm lại từng cặp (`src/qwen_reranker.py`, `scripts/rerank_pairs.py`, `notebooks/03_reranker.ipynb`), rồi thử 9 cách ghép điểm, chọn lồng nhau trên A (`scripts/exp_rerank.py`).
- Đã chấm đủ 109.400 cặp (1.094 query) trên Kaggle T4 x2, hết 10.571 giây, 5,3–5,7 cặp/s mỗi GPU. Ví dụ model card ra 0,8622 (công bố 0,8613).
- Điều kiện đặt trước khi chạy: chỉ thay mô hình nếu hơn rõ trên A (CI 95% nằm trên 0) và không giảm B.

| Cách xếp | A | Chênh trên A [CI 95%] | B (trên 200) |
|---|---|---|---|
| không rerank (3 seed) | 0,0495 | – | 86 |
| tầng 1 + 0,1 × reranker | 0,0502 | +0,0007 [−0,0002; +0,0016] | 86 |
| tầng 1 + 0,25 × reranker | 0,0511 | +0,0016 [+0,0002; +0,0030] | 88 |
| tầng 1 + 0,5 × reranker | 0,0508 | +0,0013 [−0,0005; +0,0032] | 86 |
| tầng 1 + 1 × reranker | 0,0503 | +0,0008 [−0,0018; +0,0035] | 81 |
| tầng 1 + 2 × reranker | 0,0467 | −0,0028 [−0,0062; +0,0008] | 73 |
| chỉ reranker | 0,0332 | −0,0163 [−0,0215; −0,0113] | 39 |
| dành 1 / 2 / 4 chỗ | 0,0499 / 0,0506 / 0,0496 | không cách nào có CI trên 0 | 86 / 85 / 86 |
| **chọn lồng nhau** | **0,0507** | **+0,0012 [−0,0003; +0,0027]** | **88** |

- Kết luận: **không thay mô hình**. Trọng số 0,25 có CI trên 0, nhưng nó là cách tốt nhất trong 9 cách thử trên chính A nên con số bị lạc quan. Ước lượng chọn lồng nhau có CI chứa 0, không đạt điều kiện.
- Có tín hiệu tốt nhưng nhỏ: trọng số 0,25 thêm 31 và mất 15 query trên A, thêm 2 và không mất query nào trên B.
- Lý do: trong top-100, hạng trung vị của meme đúng là 20 (A) và 5 (B) theo mô hình 3 seed, còn theo reranker là 36 và 31. Reranker hơn xếp ngẫu nhiên (50,5) nhưng kém mô hình hiện tại.
- 3.2 (fine-tune LoRA cho encoder): chưa làm.

## 19. Mốc để quay lại từng phương án

| Tag git | Phương án | A | B |
|---|---|---|---|
| `phuong-an-goc` | gộp điểm, dual-encoder 1 seed | 0,0492 | 0,430 |
| `nhom-1` | thử OCR/mô tả và dành chỗ; mô hình giữ như gốc | 0,0492 (0,0540 nếu bật 2 chỗ) | 0,430 (0,425) |
| `nhom-2` | trung bình 3 seed (đề xuất) | 0,0495 | 0,430 |
| `nhom-3-code` | code reranker, trước khi có kết quả | – | – |
| `nhom-3-reranker` | kết quả reranker; mô hình giữ như `nhom-2` | 0,0495 (0,0507 nếu bật reranker, chọn lồng nhau) | 0,430 (0,440) |

Trọng số 3 seed lưu ở `outputs/context_ab/final/` (`scripts/save_final_model.py`), điểm trùng với lần báo cáo.

## 20. Hướng 4: meme đã dùng dưới cùng bài gốc (22/12/2026)

- Cách làm: nếu bài gốc của context mới đã có trong A, đưa tối đa 10 meme từng dùng dưới bài đó lên đầu danh sách, phần còn lại lấy từ mô hình 3 seed. Lượt A có context trùng y hệt bị loại, vì dùng nó là tra lại đáp án. Không train thêm (`src/same_root.py`, `scripts/exp_same_root.py`).
- Điều kiện đặt trước khi chạy: CI 95% trên A nằm trên 0 và B từ 86/200 trở lên. **Đạt cả hai.**

| Số chỗ tối đa | A | Chênh trên A [CI 95%] | Mỗi bài gốc tính bằng nhau | Theo lượt gán | B (trên 200) |
|---|---|---|---|---|---|
| 0 (3 seed) | 0,0495 | mốc | 0,0779 | 0,3726 | 86 |
| 1 | 0,0643 | +0,0148 [+0,0105; +0,0195] | 0,0862 | 0,3861 | không chấm |
| 2 | 0,0700 | +0,0204 [+0,0152; +0,0262] | 0,0885 | 0,3895 | không chấm |
| 5 | 0,0763 | +0,0268 [+0,0193; +0,0357] | 0,0901 | 0,3902 | không chấm |
| **10 (chọn lồng nhau, cả 5 fold)** | **0,0801** | **+0,0306 [+0,0221; +0,0409]** | 0,0907 | 0,3925 | **88** |

- **Chỉ có ích khi bài gốc nằm trong A.** 54% lượt của A có ứng viên cùng bài gốc: nhóm này tăng từ 0,0390 lên 0,0952, nhóm còn lại không đổi. Vì vậy 0,0801 không phải dự đoán điểm thi.
- **Trên B chưa thể nói là tốt hơn:** chênh +0,010 [0,000; +0,025], tức thêm 2 query và không mất query nào. 78 query có ứng viên. 2 query trúng thêm không phải do cùng một lượt bị ghi hai lần.
- **Trúng được meme hiếm:** đáp án gặp 1–2 lần tăng từ 0,0007 lên 0,0408. Đổi lại, đáp án gặp từ 12 lần giảm từ 0,9633 xuống 0,9501.
- Các mức 1–10 chỗ được nêu sau khi đã xem một lượt đo thử trên A. Mức tăng ở mọi mức đều có CI trên 0, nên kết luận không phụ thuộc vào việc chọn 10.
- Chưa nối vào `src/predict.py`. Cần hỏi giảng viên context ẩn có thể nằm dưới bài gốc của A không, và luật này có được phép không.
- **Bản dự đoán riêng có luật này** (`src/predict_same_root.py`, `notebooks/05_ngay_thi_cung_bai_goc.ipynb`) đã chạy thật trên Kaggle T4 với 200 context B: tắt luật 86/200, bật luật 88/200, embedding encode lại có cosine thấp nhất 1,0000 so với lần nghiệm thu. Tạo file nộp mất 54 giây khi bật luật (gồm nạp model và encode) và thêm 6 giây cho bản tắt luật. Chưa thử định dạng đề thật.

## 21. Hướng 4, Cổng 2: loss mới cho dual-encoder (22/12/2026)

`scripts/exp_cluster_loss.py`, CPU, 3 loss × 3 seed × 5 fold = 45 lượt train. Trung bình 3 seed, giữ trọng số gộp (1, 2, 2), so với mô hình 3 seed hiện tại. B không chấm vì không có cấu hình nào được chọn.

| Loss | A (gộp) | Chênh trên A [CI 95%] | Theo lượt gán | Đáp án gặp 3–11 lần | Dual-encoder dùng riêng |
|---|---|---|---|---|---|
| Loss gốc | 0,0495 | mốc | 0,3726 | 0,1071 | 0,0322 |
| (a) bản gần trùng là positive | 0,0497 | +0,0002 [−0,0007; +0,0011] | 0,3719 | 0,1087 | 0,0321 |
| (b) hiệu chỉnh logQ | 0,0501 | +0,0006 [−0,0010; +0,0023] | 0,3742 | 0,1112 | 0,0454 |
| (a) + (b) | 0,0493 | −0,0002 [−0,0018; +0,0015] | 0,3738 | 0,1038 | 0,0466 |

- **Không đạt điều kiện:** mọi CI đều chứa 0, nên giữ loss gốc. Phần (c) dùng reply cũng không làm, theo điều kiện đã đặt.
- (b) làm dual-encoder dùng riêng tốt hơn (0,0322 lên 0,0454) nhưng gộp vào thì không hơn. Lý do hợp lý: (b) tự học độ phổ biến, phần mà mô hình gộp đã có. Kế hoạch ghi ngược điểm này: chính loss gốc mới tách riêng độ phổ biến.
- Chọn lại trọng số gộp với loss gốc (chủ yếu popularity 1, centroid 0) tăng A +0,0035 [+0,0009; +0,0061] nhưng giảm theo lượt gán từ 0,3726 xuống 0,3594. Đây là đánh đổi giữa meme hiếm và phổ biến như ở mục 16, không phải lợi ích của loss mới. Không đổi trọng số.

**Cổng 3 (LoRA):** code đã viết và thử trên máy, **chưa có kết quả**. Gradient đúng bằng khi đưa cả batch vào một lần; LoRA gắn đúng lớp trên một mô hình Qwen3-VL thu nhỏ. Chạy bằng `notebooks/06_lora.ipynb`, chấm bằng `scripts/exp_lora.py`.
- Thử fold 0 và 1, 2 epoch, batch 128, lr 1e-4, loss gốc. Không dò tham số.
- Chốt trước khi chạy: chỉ làm tiếp 3 fold còn lại nếu LoRA dùng riêng hơn adapter 3 seed dùng riêng, và bản gộp không thấp hơn.

## 22. Chọn số epoch để hạn chế học vẹt (22/12/2026)

`scripts/exp_epochs.py`, CPU, 3 seed × 5 fold, chỉ dùng A. Số epoch cố định train trên toàn bộ phần train của fold, giống bản đi thi. Mốc so sánh là cố định 5 epoch.

| Cách chọn epoch | Dùng riêng | Gộp | Chênh của bản gộp [CI 95%] | Gộp, theo lượt gán |
|---|---|---|---|---|
| Dừng sớm cũ | 0,0322 | 0,0495 | −0,0007 [−0,0022; +0,0007] | 0,3726 |
| Dừng sớm, tối thiểu 3 epoch | 0,0325 | 0,0496 | −0,0006 [−0,0021; +0,0008] | 0,3726 |
| Cố định 3 epoch | 0,0280 | 0,0500 | −0,0002 [−0,0020; +0,0016] | 0,3762 |
| **Cố định 4 epoch (chọn lồng nhau, cả 5 fold)** | 0,0331 | **0,0519** | **+0,0017 [+0,0002; +0,0032]** | 0,3787 |
| Cố định 5 epoch (bản đi thi) | 0,0301 | 0,0502 | mốc | 0,3741 |
| Cố định 6 epoch | 0,0304 | 0,0485 | −0,0017 [−0,0030; −0,0004] | 0,3684 |
| Cố định 7 epoch | 0,0307 | 0,0491 | −0,0011 [−0,0025; +0,0003] | 0,3738 |

- **Dừng sớm có mức tối thiểu:** sửa đúng 1/15 lượt bị dừng ở epoch 0 (nay dừng ở epoch 5), điểm gần như không đổi. Nên dùng cho thí nghiệm sau vì cách đo đúng hơn.
- **4 epoch hơn 5 epoch** có ý nghĩa thống kê trên A nhưng rất nhỏ: thêm khoảng 0,17 câu trúng trên 100. Đường cong không trơn (3, 4, 5 epoch cho 0,0500, 0,0519, 0,0502), nên một phần có thể là may rủi.
- **Chưa đổi bản đi thi, chưa chấm trên B.** Bản cuối train trên nhiều dữ liệu hơn mỗi fold 25% nên mỗi epoch có nhiều bước cập nhật hơn; số epoch tốt nhất có thể không chuyển nguyên sang được.
- Dấu hiệu học vẹt (4 fold, 1 seed): từ epoch 5 lên 15, Recall@20 trên dữ liệu đã train tăng từ 0,098 lên 0,721, còn trên dữ liệu mới giảm từ 0,031 xuống 0,019.

## 23. Trung bình trọng số, weight decay, dropout, giảm learning rate dần (22/12/2026)

`scripts/exp_regularize.py`, 9 cấu hình × 3 seed × 5 fold = 135 lượt train trên RTX 2060 của máy, hết khoảng 2 phút (đỉnh 1,2 GB bộ nhớ GPU). Chỉ dùng A. Mốc là bản đi thi: gốc, 5 epoch. Bản gốc trên GPU cho đúng các số đã đo bằng CPU ở mục 22. Bảng dưới lấy mức epoch tốt nhất của từng cách; bảng đủ ở `outputs/context_ab/exp_regularize/results.md`.

| Cách làm | Trên dữ liệu đã train | Dùng riêng | Gộp | Chênh của bản gộp [CI 95%] |
|---|---|---|---|---|
| Gốc, 5 epoch (bản đi thi) | 0,108 | 0,0301 | 0,0502 | mốc |
| Gốc, 4 epoch | 0,066 | 0,0331 | 0,0519 | +0,0017 [+0,0002; +0,0032] |
| Trung bình trọng số epoch 3–6 | 0,088 | 0,0342 | 0,0514 | +0,0012 [−0,0001; +0,0025] |
| Weight decay 0,01 hoặc 0,1; 4 epoch | 0,066 | 0,0330–0,0332 | 0,0519 | +0,0017 [+0,0002; +0,0032] |
| Weight decay 1; 4 epoch | 0,067 | 0,0327 | 0,0515 | +0,0013 [0,0000; +0,0026] |
| Dropout 0,1; 4 epoch | 0,068 | 0,0337 | 0,0520 | +0,0018 [+0,0004; +0,0032] |
| Dropout 0,3; 5 epoch | 0,097 | 0,0325 | 0,0520 | +0,0018 [+0,0006; +0,0030] |
| Learning rate giảm dần, 6 epoch | 0,052 | 0,0346 | 0,0507 | +0,0005 [−0,0014; +0,0024] |
| **Chọn lồng nhau trong mọi cấu hình** | – | – | 0,0511 | +0,0009 [−0,0004; +0,0022] |

- **Không cách nào hơn việc chỉ giảm từ 5 xuống 4 epoch.** Chọn trong mọi cấu hình so với chỉ chọn số epoch: −0,0008 [−0,0018; +0,0002].
- **Dropout 0,3 làm chậm học vẹt rõ nhất:** ở epoch 10, Recall@20 trên dữ liệu đã train còn 0,357 thay vì 0,528, và trên dữ liệu mới (dùng riêng) là 0,0289 thay vì 0,0235. Nhưng điểm cao nhất của bản gộp không tăng.
- **Trung bình trọng số** cho kết quả gần bằng epoch 4 mà không phải chọn đúng một epoch.
- **Weight decay** tới 0,1 gần như không có tác dụng vì mỗi lượt chỉ có khoảng 80 bước cập nhật.
- Không đổi bản đi thi, không chấm trên B.
