# Lộ trình ôn & làm cuối kỳ KHDL (ViMemeRec)

Dec 1, 2026 · @Gia Khánh

## Thông tin chính và mục tiêu dự án

Dự án yêu cầu xây hệ thống **Context-Aware Meme Reply Recommendation**: với mỗi ngữ cảnh hội thoại, đề xuất 20 meme phù hợp nhất lấy từ thư viện có sẵn. Điểm cuối kỳ = 0,3 × Annotation + 0,4 × Hidden test + 0,3 × Vấn đáp (thang 100).

| Mục | Nội dung |
| --- | --- |
| Môn / giảng viên | Khoa học dữ liệu, TS. Trần Tiến Công. Hình thức thi: project cá nhân |
| Dataset | ViMemeThreads: các thread tiếng Việt (có cả tiếng Anh) theo dạng Root post → Parent comment (nếu có) → Meme reply. Mỗi lần một meme xuất hiện gọi là một *occurrence* |
| Trường dữ liệu giai đoạn 2 | occurrence\_id, meme\_id (SHA-256), meme\_image, reply\_text, parent\_text/image, root\_text/image, thread\_depth, ocr\_text |
| Nhãn mỗi occurrence | is\_meme · target (post\_author / parent\_author / entity\_in\_context / general\_audience / unclear) · stance (support / oppose / mock / neutral / unclear) · function (reaction / humor / agreement / disagreement / mockery / advice / information / other / unclear) · context\_requirement (image\_only / root\_needed / parent\_needed / full\_thread\_needed / unclear) · confidence 1–3 · evidence ≥ 15 ký tự |
| ViMemeShift | Tự suy ra từ nhãn A và B: target\_shift, stance\_shift, function\_shift, any\_shift. Không sửa trực tiếp, muốn đổi thì sửa lại occurrence |
| Trang gán nhãn | Meme Lab (aicontest.ptit.edu.vn:12006/label-meme), đợt **#143 Human review**: 200 cặp, mỗi cặp 5 bước (Giả thuyết ảnh → Context A → Context B → Meme shift → Giải thích). Nhãn nháp do GPT-6 Luna điền sẵn, bạn kiểm tra rồi sửa. **Hạn 19:06 11/12/2026** |
| Test ẩn | 100 context mới (root, parent, ảnh, metadata), không có meme đáp án. Đáp án chắc chắn nằm trong thư viện |
| Metric | Recall@20 = Hit@20: đáp án nằm ở bất kỳ vị trí nào trong top-20 thì được 1, không có thì 0. Lấy trung bình trên 100 context |
| File nộp | `submission.zip` chứa `submission.csv` với các cột `context_id,rank,meme_filename`, đúng 2.000 dòng. Rank từ 1 đến 20, không trùng ảnh (kể cả cùng SHA-256 nhưng khác tên), **giữ nguyên tên file gốc** |
| Ngày thi T = 21/12 | Nộp trong **1 tiếng** trên hệ thống AI Challenge, sau đó vấn đáp. Report bản mềm nộp lên QLĐT trước T−7 (14/12), bản cứng mang theo ngày thi |
| Report (6 phần) | Introduction · Dataset Understanding · Proposed Method · Experimental Setup · Results and Analysis (baseline, ablation, error analysis) · Conclusion |
| Vấn đáp | Hiểu bài toán và dataset, kiến trúc, cách train/rank, baseline, kết quả, error analysis, giải thích code và các lựa chọn thiết kế. Phải nêu rõ nguồn model và dữ liệu |
| Công cụ | Không giới hạn model, agent hay kiến trúc. Được dùng pretrained hoặc fine-tune |

**Mục tiêu cần đạt**

- [ ] **Annotation (30%):** xác nhận đủ 200/200 cặp trước 19:06 11/12. Khoảng 20 cặp mỗi ngày, không dồn vào một ngày. Không bấm qua nháp Luna mà phải đọc kỹ, bằng chứng cụ thể, chỉ dùng unclear hoặc skip khi thật sự cần.
- [ ] **Hidden test (40%):** Recall@20 trên validation cao hơn rõ rệt so với popularity baseline, tức chênh lệch vượt ra ngoài khoảng tin cậy bootstrap. Ngày thi nộp hợp lệ ngay lần đầu, trong vòng 1 tiếng.
- [ ] **Vấn đáp (30%):** report nộp đúng hạn và có đủ 6 phần, có ít nhất 3 baseline, có bảng ablation và 5–10 ca error analysis. Tự giải thích được mọi file code.
- [ ] **Vận hành:** pipeline tái lập được bằng mã nguồn đã nộp. Embedding thư viện tính sẵn. Có phương án dự phòng là file nộp popularity top-20.

## Mốc thời gian và rủi ro

Việc gấp nhất là **gán nhãn đợt #143: 200 cặp, hạn 19:06 ngày 11/12**. Data giai đoạn 2 chỉ được cấp sau khi thầy kiểm tra xong nhãn, tức sớm nhất khoảng 12/12. Như vậy chỉ còn 1–2 ngày trước hạn nộp report (14/12).

| Ngày | Sự kiện | Ảnh hưởng tới KHDL |
| --- | --- | --- |
| 2–11/12 | Gán nhãn đợt #143, khoảng 22 cặp/ngày | Mỗi ngày dành khoảng 2 giờ |
| Thứ Ba 8/12 | Thi TOEIC | Ngày 7–8/12 chỉ gán nhãn nhẹ |
| Thứ Sáu 11/12, 19:06 | Hạn gán nhãn | Phải đạt 200/200 |
| Thứ Hai 14/12 | Hạn nộp report (T−7) | Cần viết sẵn phần không phụ thuộc data |
| Thứ Ba 15/12 | Thi TRR1 | 14/12 dành cho TRR1 |
| Thứ Năm 17/12 | Thi Nền tảng TTNT |  |
| Thứ Bảy 19/12 | Thi Mạng máy tính |  |
| Thứ Hai 21/12 | MMT + **KHDL**: nộp bài trong 1 tiếng trên AI Challenge, rồi vấn đáp |  |

**Cần hỏi thầy ngay trong tuần này:** (1) ngày cấp data giai đoạn 2; (2) report nộp 14/12 có được ghi kết quả sơ bộ, hay hạn report được lùi lại. Trong lúc chờ, cứ viết code và chạy thử trên data giả để có pipeline sẵn.

## Hướng đi chốt: Recommendation System + Contrastive Learning

Hệ thống chia hai tầng: **retrieval** dùng mô hình two-tower học bằng contrastive learning, sau đó **gộp điểm** với popularity và kNN để chọn ra top-20. Encoder pretrained được giữ nguyên (đóng băng), chỉ train hai lớp projection nhỏ, nên dữ liệu ít vẫn train được và dễ giải thích.

1. **Bài toán theo góc nhìn recommender:** context đóng vai *user/query*, meme đóng vai *item*. Mỗi occurrence là một tương tác dương (context này đã dùng meme này).
2. **Context tower:** ghép text của root và parent (bỏ phần lặp khi parent trùng root), rồi encode bằng model text đa ngữ như BGE-M3. Nếu có ảnh context thì thêm embedding ảnh bằng CLIP.
3. **Meme tower:** embedding ảnh meme bằng CLIP, cộng embedding của OCR và reply\_text. Ghép lại thành vector của meme.
4. **Contrastive learning:** thêm một projection head nhỏ ở mỗi tower để đưa cả hai về cùng một không gian. Train sao cho context nằm *gần* meme đúng của nó và *xa* các meme khác trong cùng batch (in-batch negatives). Phải bỏ các negative trùng SHA-256 với meme đúng, vì thực ra đó là cùng một ảnh.
5. **Ranking:** điểm cuối = điểm contrastive + trọng số × popularity + trọng số × kNN (context mới giống context cũ nào thì vote cho meme của context đó). Sau đó bỏ ảnh trùng SHA-256 và lấy top-20.
6. **Đánh giá:** Recall@20 trên validation, chia theo thread bằng GroupKFold. Dùng early stopping để chống overfit.

**Baseline bắt buộc để so sánh:** (B1) popularity; (B2) retrieval zero-shot, tức dùng embedding pretrained mà không train; (B3) chỉ kNN. Nếu mô hình contrastive không thắng B2 thì đó vẫn là một kết quả hợp lệ, miễn là giải thích được lý do (ví dụ dữ liệu quá ít).

**Ablation:** có và không có contrastive; có và không có ảnh; có và không có popularity.

## Chọn model pretrained (Qwen / Kimi) cho Kaggle

Nên dùng **Qwen3-VL-Embedding-2B làm encoder cho cả hai tower**, và **Qwen3-VL-4B-Instruct để mô tả meme** (OCR, biểu cảm). Không nên dùng Kimi-VL: model này nặng hơn nhiều mà dự án không cần năng lực suy luận của nó.

| Vai trò | Model | Vì sao hợp | Chạy trên Kaggle (2×T4, mỗi card 16 GB) |
| --- | --- | --- | --- |
| Encoder hai tower (chính) | [Qwen3-VL-Embedding-2B](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B) | Đưa ảnh, text, hoặc ảnh và text trộn lẫn vào **cùng một không gian vector**, nên context tower và meme tower dùng chung được. Hỗ trợ hơn 30 ngôn ngữ. Bản thân model cũng được huấn luyện bằng contrastive, rất dễ giải thích khi vấn đáp | Khoảng 2B tham số, chạy fp16 trên 1 card T4 thoải mái. Đóng băng model, chỉ train projection head |
| Encoder bản lớn (tuỳ chọn) | [Qwen3-VL-Embedding-8B](https://huggingface.co/Qwen/Qwen3-VL-Embedding-8B) | Mạnh hơn, vector 4096 chiều | Bản fp16 không vừa 1 card T4. Chỉ thử nếu còn thời gian, khi đó chia ra 2 card hoặc lượng tử hoá 4-bit |
| Mô tả meme, OCR | [Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) | Đọc chữ trên ảnh và mô tả biểu cảm. Kết quả thêm vào phía meme tower dưới dạng text | Chạy 1 lần cho cả thư viện rồi lưu ra file JSON. Ngày thi không cần chạy lại phần này |
| Rerank (tuỳ chọn) | Qwen3-VL-Reranker-2B | Chấm lại top-50 ứng viên | Chỉ thử sau khi pipeline chính đã ổn định |
| Không khuyến nghị | [Kimi-VL-A3B](https://huggingface.co/moonshotai/Kimi-VL-A3B-Instruct) | Mỗi lần chỉ kích hoạt 3B tham số, nhưng tổng là 16B và phải nạp hết vào bộ nhớ. Cần `trust_remote_code`, khó cài | Phải chia ra 2 card, rất sát giới hạn bộ nhớ |

**Quy trình trên Kaggle:**

1. **Notebook 1, chạy offline 1 lần:**
   - Dùng Qwen3-VL-4B mô tả mọi meme unique, lưu `meme_desc.json`.
   - Dùng Qwen3-VL-Embedding-2B encode toàn bộ meme (ảnh + mô tả), lưu `meme_emb.npy`.
   - Encode toàn bộ context train, lưu `ctx_emb.npy`.
   - Cả ba file lưu thành một Kaggle Dataset.
2. **Notebook 2, train:** chỉ đọc các file `.npy` và train projection head bằng contrastive. Không cần nạp lại model lớn, mỗi lần train chạy trong vài phút.
3. **Ngày thi:**
   - Chỉ encode 100 context test bằng model 2B, khoảng vài phút.
   - Sau đó chạy projection, ranking, ghi CSV.
   - Chạy thử toàn bộ một lần trước ngày thi để biết chính xác mất bao lâu.

**Lưu ý Kaggle:**

- Card T4 không hỗ trợ bf16, nên dùng `torch_dtype=float16`.
- Bật Internet trong notebook để tải model, hoặc thêm model từ tab Models của Kaggle.
- Hạn mức GPU mỗi tuần có giới hạn. Đừng để notebook chạy không, và nên lưu kết quả ra file sau mỗi bước.

**Ghi vào report:** nêu đủ tên model, link nguồn, phần nào đóng băng, phần nào được train. Đề bắt buộc phải có các thông tin này.

## Lộ trình kiến thức: học bản chất, không đi sâu toán

Tổng cộng khoảng **10 giờ**, chia thành 6 khối. Thứ tự các khối bám theo 5 điểm vấn đáp trong slide. Mỗi khối kết thúc khi bạn tự trả lời trôi chảy được câu kiểm tra, bằng lời của mình và không cần công thức. Playlist CS109 bỏ hẳn vì thiên về toán xác suất.

| # | Khối | Bản chất cần nắm | Câu tự kiểm tra | Nguồn | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Hiểu bài toán và dataset *(slide: "Hiểu bài toán và dataset")* | Occurrence là gì. Vì sao cùng một meme đổi nghĩa theo context (ViMemeShift). Vì sao Recall@20 tương đương Hit@20 | "Tại sao không thể chỉ so ảnh với text?" | Đề chi tiết + kinh nghiệm tự gán nhãn | 1 |
| 2 | Recommender system cơ bản | User/item → context/meme. Content-based khác collaborative thế nào. Vì sao chia retrieval rồi ranking. Vì sao popularity là baseline bắt buộc | "Hệ của em thuộc loại recommender nào, vì sao?" | [TFRS: basic retrieval](https://www.tensorflow.org/recommenders/examples/basic_retrieval) (đọc phần giải thích, bỏ code TF), [Two-tower retrieval](https://recsysml.substack.com/p/two-tower-models-for-retrieval-of) | 2 |
| 3 | Embedding và độ giống | Vector biểu diễn nghĩa. Cosine similarity đo "gần hay xa". Pretrained là gì, vì sao cần model đa ngữ | "Hai câu khác chữ nhưng cùng nghĩa thì embedding có gần nhau không?" | [SBERT image search](https://www.sbert.net/examples/applications/image-search/README.html), [Vietnamese\_Embedding](https://huggingface.co/AITeamVN/Vietnamese_Embedding) | 1,5 |
| 4 | Contrastive learning *(trọng tâm)* | Cặp dương / cặp âm. Kéo cặp đúng lại gần, đẩy cặp sai ra xa. In-batch negatives. False negative (ảnh trùng SHA-256). Vì sao đóng băng encoder khi data ít. **CLIP chính là contrastive giữa ảnh và text**, nên dùng làm ví dụ giải thích | "Mô hình của em học từ đâu, negative lấy ở đâu, chống overfit thế nào?" | Phần negative sampling trong bài two-tower ở khối 2; mục Usage của [clip-ViT-B-32-multilingual](https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1) | 2,5 |
| 5 | Đánh giá và thực nghiệm *(slide: "Baseline, kết quả, error analysis")* | Train/val chia theo thread để không rò rỉ dữ liệu. Baseline để làm gì. Ablation là bỏ từng phần để xem phần đó đóng góp bao nhiêu. Với 100 context, chênh lệch vài % chưa chắc là thật | "Nếu bỏ contrastive thì kết quả đổi thế nào?" | scikit-learn `GroupKFold` (docs) | 1,5 |
| 6 | Bài toán liên quan | Chọn sticker/meme theo hội thoại. Popularity thường là baseline rất khó vượt | "Đã có ai làm bài này chưa?" | [Memes-as-Replies (EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.2076.pdf), [Reply with Sticker](https://arxiv.org/html/2403.05427v4): chỉ đọc abstract và kết luận | 1 |

**Khối 7, học dần trong lúc code** *(slide: "Giải thích được mã nguồn và lựa chọn thiết kế")*: với mỗi file code, tự viết 2–3 dòng chú thích trả lời ba câu: file này làm gì, đầu vào và đầu ra là gì, vì sao chọn cách này mà không chọn cách khác.

**Bỏ qua:** công thức InfoNCE, đạo hàm, xác suất chi tiết, LightGBM. Chỉ cần hiểu ba ý: loss thưởng khi cặp đúng có điểm cao hơn các cặp sai; temperature điều chỉnh độ "gắt"; batch lớn thì có nhiều negative hơn.

## Lịch từng ngày

Mỗi ngày từ 2/12 đến 11/12 chia hai phần: **gán nhãn khoảng 2 giờ** và **học hoặc code khoảng 2 giờ**. Code được viết và chạy thử trên data giả trước; khi có data thật chỉ việc thay vào và chạy.

| Ngày | Gán nhãn (cộng dồn) | Học / code KHDL | Môn khác |
| --- | --- | --- | --- |
| T4 2/12 | 22 | Khối 1 + khối 2 (recommender) | TRR1 1h |
| T5 3/12 | 44 | Khối 3 (embedding). Code: loader, hàm Recall@20, script kiểm tra file nộp | TRR1 1h |
| T6 4/12 | 66 | Khối 4 (contrastive). Code: baseline B1–B3 trên data giả | TRR1 1h |
| T7 5/12 | 90 | Code: two-tower + training contrastive, chạy thử trên data giả | TOEIC 1 đề |
| CN 6/12 | 115 | Khối 5 + 6. Viết sẵn Introduction và Related Work | TRR1 1h |
| T2 7/12 | 130 | Nghỉ code | TOEIC ôn nhẹ, ngủ sớm |
| T3 8/12 | 135 | Nghỉ | **Thi TOEIC** |
| T4 9/12 | 160 | Viết Proposed Method và Experimental Setup (không cần số liệu) | TRR1 1h |
| T5 10/12 | 185 | Viết Dataset Understanding từ ghi chú gán nhãn | TRR1 1h |
| T6 11/12 | **200, trước 19:06** | Rà lại các cặp đã đánh dấu "Cần hỗ trợ" | TRR1 1h |
| T7–CN 12–13/12 | — | *(có data)* chạy baseline, contrastive, ablation, error analysis. Điền Results và Conclusion, **nộp report 13/12** | — |
| T2 14/12 | — | Không làm | TRR1 cả ngày |
| T3 15/12 | — | Không làm | **Thi TRR1** · chiều ôn TTNT |
| T4 16/12 | — | 30 phút đọc lại sổ vấn đáp | TTNT |
| T5 17/12 | — | Không làm | **Thi TTNT** · chiều ôn MMT |
| T6 18/12 | — | 30 phút đọc lại sổ vấn đáp | MMT |
| T7 19/12 | — | Chiều: tự giải thích từng file code | **Thi MMT** |
| CN 20/12 | — | Chạy thử quy trình thi trong 1 tiếng, tập vấn đáp | MMT ôn nhẹ |
| T2 21/12 | — | **Nộp trên AI Challenge và vấn đáp** | **MMT** |

Nếu data đến muộn hơn 13/12, hoặc thầy cho lùi hạn report, thì chuyển phần thực nghiệm sang các buổi chiều 16/12 và 18/12. Mô hình chạy ngày thi phải đúng là mô hình đã mô tả trong report.

## Checklist ngày thi và vấn đáp

Trước 21/12, phải tick đủ các mục dưới đây.

- [ ] Đã tính sẵn và lưu embedding của toàn bộ thư viện meme. Ngày thi chỉ cần encode 100 context
- [ ] Script kiểm tra file nộp đã pass: đủ 100 context × 20 dòng, rank từ 1 đến 20, header đúng `context_id,rank,meme_filename`, không trùng SHA-256 trong cùng một context, tên file có trong thư viện, đã đóng `submission.zip`
- [ ] Không đổi tên bất kỳ file ảnh nào
- [ ] Đã chạy thử trọn quy trình dưới 30 phút, chừa dư thời gian xử lý lỗi
- [ ] Có phương án dự phòng khi GPU/Kaggle lỗi: chạy được bản CPU, hoặc có sẵn file popularity top-20 để nộp tạm
- [ ] Bản cứng report đã in
- [ ] Tự trả lời trôi chảy 8 câu vấn đáp sau:
  - Vì sao Recall@20 chỉ bằng Hit Rate@20 trong bài này? Khoảng tin cậy của kết quả là bao nhiêu?
  - Vì sao chia validation theo thread thay vì chia ngẫu nhiên?
  - Popularity baseline đạt bao nhiêu? Mô hình của bạn hơn nó bao nhiêu?
  - Đóng góp của từng nguồn (ảnh, OCR, kNN context) theo ablation là bao nhiêu?
  - Vì sao không fine-tune contrastive (hoặc có fine-tune thì chống overfit thế nào)?
  - Xử lý ảnh trùng SHA-256 ở đâu trong pipeline?
  - Một ca sai điển hình: mô hình nhầm humor với mockery vì sao, và nhãn annotation giúp gì?
  - Model nào được dùng, lấy từ nguồn nào, train ra sao (đề bắt buộc phải nêu rõ)?
