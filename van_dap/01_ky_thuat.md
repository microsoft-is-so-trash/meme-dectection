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

### Một dòng dữ liệu gồm gì

Mỗi dòng của `contexts.jsonl` ghi lại một lần người thật dùng meme để trả lời.

| Trường | Nội dung | Mô hình có thấy không |
|----------------|--------------------------|------------------------------|
| `root`, `root_images` | Chữ và ảnh của bài gốc | Có |
| `parent`, `parent_images` | Chữ và ảnh của bình luận cha | Có |
| `reply` | Chữ đi kèm meme trả lời | Không, vì đề thi không có |
| `labels` | function, stance, target | Không. Chỉ dùng để phân tích và thử loss theo nhãn |
| `meme` | File ảnh đã dùng | Là đáp án khi train |

Trong 11.077 lượt dùng của A, 56% có chữ ở bài gốc, 58% có chữ ở bình luận cha, 99,7% có ảnh. Ở 45% số lượt, chữ của bình luận cha trùng y hệt bài gốc, nên code phải bỏ phần lặp trước khi encode.

### Từ file đến tensor

1. **Đọc và gộp:** 27.146 dòng thành 11.077 lượt dùng. Nhãn của các dòng bị gộp được lấy theo đa số.
2. **Đánh số meme:** 7.034 mã SHA khác nhau được sắp theo số lần dùng giảm dần, rồi đánh số từ 0 đến 7.033.
3. **Tạo khoá bài gốc:** băm chữ và SHA ảnh của bài gốc. Các lượt cùng khoá luôn nằm cùng một phía khi chia dữ liệu.
4. **Lọc rò rỉ:** còn 10.078 lượt. Sau bước này, 388 meme trong thư viện không còn lượt dùng nào.
5. **Encode:** được ma trận context X cỡ 10.078 × 2.048, ma trận meme M cỡ 7.034 × 2.048, và dãy y gồm 10.078 số nguyên. Số thứ i của y là chỉ số meme đúng của context i.
6. **Chia 5 fold theo bài gốc:** các fold có 1.928, 2.038, 1.832, 2.311 và 1.969 lượt.
7. **Tạo batch:** xáo trộn chỉ số rồi cắt mỗi lần 512 cặp. Code không dùng `DataLoader`, vì cả X và M đã nằm sẵn trên GPU.

Dữ liệu **chỉ có cặp đúng**. Không có dòng nào ghi "meme này không hợp". Mẫu sai được tạo ra trong lúc train, từ meme của các cặp khác trong batch.

## 4. Encoder

Qwen3-VL-Embedding-2B đưa chữ và ảnh vào cùng một không gian vector 2.048 chiều, có hỗ trợ tiếng Việt, giấy phép Apache-2.0. Trọng số giữ nguyên.

- **Phía context** (`context_input` trong [inputs.py](../src/inputs.py)): "Bài đăng: ..." và "Bình luận: ...", kèm tối đa 2 ảnh, ảnh bài gốc trước. Bỏ bình luận trùng bài gốc và ảnh trùng SHA.
- **Phía meme:** chỉ có ảnh.
- **Lấy vector:** dùng trạng thái ẩn của token cuối, rồi chuẩn hoá L2 để độ dài bằng 1. Khi đó tích vô hướng chính là cosine. Code: [qwen_embedder.py](../src/qwen_embedder.py).
- **Cache** ([embedding_cache.py](../src/embedding_cache.py)): khoá gồm cấu hình encoder, chữ và SHA ảnh. Đổi một trong ba thì tự encode lại.

### Kiến trúc Qwen3-VL-Embedding-2B

![Kiến trúc Qwen3-VL-Embedding-2B](../report/figures/hinh_kien_truc_qwen.png)

Mô hình có 2,13 tỉ tham số, chia thành ba khối:

1. **Vision encoder** (dựa trên SigLIP-2) cắt ảnh thành các ô 16 × 16 pixel, rồi đưa qua 24 lớp transformer.
2. **Merger** ghép mỗi nhóm 2 × 2 ô thành một token và đổi từ 1.024 sang 2.048 chiều. Nhờ vậy token ảnh có cùng cỡ với token chữ.
3. **Qwen3** gồm 28 lớp transformer, đọc token ảnh và token chữ trong cùng một chuỗi. Đây là chỗ chữ và ảnh được liên hệ với nhau.

| Thành phần | Vision encoder | Qwen3 (phần ngôn ngữ) |
|----------------------|------------------|--------------------------|
| Số lớp | 24 | 28 |
| Số chiều ẩn | 1.024 | 2.048 |
| Số đầu attention | 16 | 16 (8 đầu key/value) |
| Số chiều tầng feed-forward | 4.096 | 6.144 |
| Hướng attention | Mọi ô nhìn nhau | Token chỉ nhìn các token đứng trước |
| Mã hoá vị trí | Bảng vị trí 48 × 48 (nội suy theo cỡ ảnh) và RoPE 2 chiều | MRoPE: thời gian, chiều cao, chiều rộng |

Từ vựng có 151.936 token. Các số trên lấy từ `config.json` của mô hình trên Hugging Face.

**DeepStack.** Ngoài đường chính, đặc trưng từ ba lớp giữa của vision encoder (chỉ số 5, 11, 17 trong config) được cộng thẳng vào ba lớp đầu của Qwen3. Cách này giữ lại chi tiết mà lớp cuối có thể đã làm mờ.

**Vì sao lấy token cuối.** Trong Qwen3, mỗi token chỉ nhìn được các token đứng trước nó. Chỉ token cuối đã đọc hết câu hướng dẫn, ảnh và chữ, nên trạng thái ẩn của nó đại diện cho cả đầu vào.

**Một ảnh thành bao nhiêu token.** Mỗi token ảnh ứng với vùng 32 × 32 pixel. Dự án giới hạn ảnh ở 401.408 pixel, tức tối đa 392 token.

**Bản Embedding khác bản chat.** Bản này trả về vector, không sinh chữ. Nhà phát hành train tiếp từ Qwen3-VL-Instruct bằng LoRA, dùng InfoNCE trên dữ liệu tìm kiếm (Li và cộng sự, 2026). Dự án không train thêm phần nào của Qwen.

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

### Mục tiêu của hàm loss

Loss dạy hai adapter sắp xếp lại không gian vector, sao cho **context nằm gần meme mà người thật đã dùng, và xa các meme khác**. Khi có context mới, meme nằm càng gần thì điểm dual càng cao.

- **Vì sao cần:** Qwen gốc giỏi tìm nội dung giống nhau, nhưng meme trả lời hay thường không giống bài đăng. Loss dạy mô hình chuyển từ "giống nhau" sang "hợp để trả lời".
- **Loss chỉ train dual-encoder.** Popularity và centroid tính từ lịch sử sử dụng. Trọng số gộp 1 : 2 : 2 được chọn bằng cách thử lưới, không học qua loss.
- **Loss là mục tiêu thay thế cho Recall@20.** Recall chỉ có trúng hoặc trượt nên không cho gradient để train. InfoNCE đẩy điểm của meme đúng lên cao hơn các meme khác, nhờ đó meme đúng dễ vào 20 gợi ý hơn.
- **Loss thấp chưa chắc là tốt.** Train quá lâu thì mô hình học vẹt, nên vẫn phải chấm bằng Recall@20 trên dữ liệu chưa train.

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

### InfoNCE chạy từng bước trong code

![Bảng điểm của một batch: mỗi dòng là một context, mỗi cột là một meme](figures/hinh_bang_logits.png)

1. **Tính điểm.** Nhân 512 vector context với 576 vector meme, chia cho $\tau$. Kết quả là bảng 512 × 576.
2. **Xác định cặp đúng.** Meme đúng của dòng i nằm ở cột i, tức là trên đường chéo.
3. **Che mẫu sai giả.** Ô nào ngoài đường chéo mà trùng meme với đáp án thì gán $-\infty$, nên xác suất của nó bằng 0.
4. **Context tìm meme.** Softmax theo từng dòng, chọn 1 trong 576 cột.
5. **Meme tìm context.** Lấy 512 cột đầu, chuyển vị, rồi softmax lại: mỗi meme phải tìm đúng context của nó. 64 meme ngẫu nhiên không tham gia chiều này vì chúng không có context đi kèm.
6. **Lấy trung bình** hai loss, rồi cập nhật hai adapter và $\tau$.

Nếu mô hình đoán ngẫu nhiên, loss vào khoảng (ln 576 + ln 512) / 2 = 6,30. Đây là mốc để biết loss đang giảm hay không.

Sau khi train, $\tau$ của cả ba seed đều khoảng 0,0506, gần như không đổi so với 0,05 ban đầu.

### Hình "kéo lại gần, đẩy ra xa"

![Không gian embedding khi train](figures/hinh_khong_gian_embedding.png)

Hình này mô tả đúng việc InfoNCE làm trong một bước train:

| Trong hình | Trong hệ thống |
|----------------------|------------------------------------------------|
| Chấm xanh dương | Vector context sau adapter |
| Chấm xanh lá | Vector meme đúng, là meme người thật đã dùng |
| Chấm đỏ | Vector các meme khác trong batch và 64 meme ngẫu nhiên |
| Mũi tên xanh | Tăng cosine giữa context và meme đúng |
| Mũi tên đỏ | Giảm cosine giữa context và meme sai |
| Vùng elip | Vùng lân cận của context. Code không có vùng hay ngưỡng nào như vậy |

**Lực kéo và đẩy đến từ đâu.** Gọi $p_j$ là xác suất softmax của meme j. Đạo hàm của loss theo từng điểm là:

$$\frac{\partial \mathcal{L}}{\partial s_{+}}=\frac{p_{+}-1}{\tau},\qquad \frac{\partial \mathcal{L}}{\partial s_{j}}=\frac{p_{j}}{\tau}$$

Đạo hàm của meme đúng luôn âm, nên điểm của nó được tăng lên. Đạo hàm của meme sai luôn dương, nên điểm bị giảm xuống. Lấy lại ví dụ 0,6; 0,5; 0,1 với $\tau$ = 0,05:

| Meme | Điểm | Xác suất | Đạo hàm | Tác động |
|------------------|--------|----------|----------|--------------------------|
| Đúng | 0,6 | 0,8808 | −2,385 | Kéo lại gần |
| Sai, dễ nhầm | 0,5 | 0,1192 | +2,384 | Đẩy mạnh |
| Sai, đã ở xa | 0,1 | 0,00004 | +0,001 | Gần như không đẩy |

Lực kéo bằng tổng các lực đẩy. Meme sai càng giống context thì bị đẩy càng mạnh, còn meme sai đã ở xa gần như được bỏ qua.

**Quy trình của một bước train:**

1. Lấy vector context và vector meme đã lưu từ Qwen.
2. Đưa qua adapter của từng phía. Đây là vị trí các chấm trong hình.
3. Tính cosine giữa context và mọi meme trong batch.
4. InfoNCE cho biết cần kéo và đẩy bao nhiêu.
5. AdamW sửa trọng số hai adapter, nên các chấm dịch chuyển ở bước sau.

**Kết quả trên một ca thật.** Ở trường hợp 1 của báo cáo, meme đúng đứng hạng 4.371 khi chưa train và hạng 4 sau khi train (trung bình 3 seed). Đây là ca được chọn để minh hoạ. Trên toàn tập A, dual-encoder hơn encoder gốc 0,0085 [+0,0047; +0,0127] Hit@20.

**Bốn điểm hình này đơn giản hoá, dễ bị hỏi:**

- Hình có 2 chiều. Thật ra các vector nằm trên mặt cầu 2.048 chiều, và khoảng cách được đo bằng cosine.
- Hình chỉ có 4 mẫu sai. Mỗi context thật có tối đa 575 mẫu sai.
- Vector từ Qwen đứng yên. Chỉ vector sau adapter dịch chuyển.
- Một mũi tên đỏ trong hình xuất phát cạnh meme đúng. InfoNCE không so trực tiếp hai meme với nhau, mà chỉ đẩy giữa context và meme.

### Train (`train_dual_encoder`)
AdamW, learning rate 0,001, weight decay 0,0001.
- **Khi đánh giá trên A:** tách 15% bài gốc của phần train để dừng sớm, tối đa 50 epoch, chờ 5 epoch.
- **Bản cuối:** train trên toàn bộ A đã lọc, cố định 5 epoch, với seed 0, 1, 2.
- **Vì sao 5:** 14/15 lượt dừng sớm chọn epoch 4 đến 6.

## 6. Hai nguồn điểm từ lịch sử

Code: [baselines.py](../src/baselines.py).

- **Popularity** = log(1 + số lượt dùng). Log để meme dùng nhiều nhất (72 lần, còn 49 lần sau khi lọc rò rỉ) không lấn át hoàn toàn. Giống nhau với mọi context.
- **Centroid** = cosine(context mới, trung bình các context từng dùng meme đó). Meme chưa từng gặp nhận −1.

## 7. Gộp điểm và xếp hạng

Code: `zscore_rows`, `fuse` trong [rank.py](../src/rank.py); `top_k_indices` trong baselines.py.

Ba nguồn có thang khác nhau, nên mỗi nguồn được chuẩn hoá theo từng context: z = (điểm − trung bình) / độ lệch chuẩn. Trung bình 3 seed được tính **trước** khi chuẩn hoá.

### Vì sao phải gộp ba nguồn

Mỗi nguồn trả lời một câu hỏi khác nhau, và không nguồn nào đủ tốt khi dùng một mình:

| Nguồn | Câu hỏi | Thang điểm | Hit@20 khi dùng riêng (A / B) |
|----------------|------------------------------------|------------------------|--------------------------|
| dual | Nội dung meme có hợp context không? | Cosine, −1 đến 1 | 0,031 / 0,045 (1 seed) |
| popularity | Meme này có hay được dùng không? | 0 đến 3,91 | 0,040 / 0,425 |
| centroid | Context này có giống các context từng dùng meme không? | Cosine, −1 đến 1 | 0,037 / 0,230 |

### Hàm gộp chạy từng bước

```
dual  = trung bình điểm của 3 seed          # 100 x 7.034
total = zscore_rows(dual)                   # trọng số 1
total = total + 2 * zscore_rows(popularity)
total = total + 2 * zscore_rows(centroid)
top20 = top_k_indices(total, 20)            # 100 x 20
```

1. **Lấy trung bình 3 seed** trước, để cả ba seed gộp thành một nguồn dual.
2. **Chuẩn hoá z theo từng dòng.** Mỗi dòng là một context với 7.034 điểm. Lấy điểm trừ trung bình của dòng rồi chia cho độ lệch chuẩn của dòng. Nếu độ lệch chuẩn bằng 0 thì cả dòng nhận 0.
3. **Nhân trọng số rồi cộng.** z = +2 nghĩa là meme cao hơn mức trung bình của thư viện 2 độ lệch chuẩn, ở bất kỳ nguồn nào. Nhờ vậy ba nguồn cộng được với nhau.
4. **Sắp xếp giảm dần,** lấy 20 meme đầu.

**Phần nào của z thật sự quan trọng?** Phép chia cho độ lệch chuẩn. Phép trừ trung bình cộng cùng một số vào mọi meme của một context, nên không đổi thứ hạng.

### Ví dụ tính tay

Ví dụ với 3 meme (số minh hoạ, không phải dữ liệu thật):

| Meme | dual | Số lượt | centroid | z(dual) | z(pop) | z(cen) | Điểm cuối |
|---|---|---|---|---|---|---|---|
| Sticker phổ biến | 0,30 | 44 | 0,40 | −1,34 | 1,16 | 0,60 | **2,18** |
| Meme hiếm | 0,60 | 1 | −1 | 1,07 | −1,28 | −1,41 | **−4,31** |
| Meme trung bình | 0,50 | 11 | 0,55 | 0,27 | 0,12 | 0,81 | **2,14** |

**Tính tay dòng đầu.** Ba điểm dual là 0,30; 0,60; 0,50, có trung bình 0,467 và độ lệch chuẩn 0,125. Vậy z(dual) = (0,30 − 0,467) / 0,125 = −1,34. Làm tương tự với hai nguồn kia rồi cộng:

$$-1{,}34+2\times 1{,}16+2\times 0{,}60=2{,}18$$

Meme hiếm có điểm dual cao nhất mà vẫn đứng cuối. Đây đúng là điểm yếu của hệ thống (trường hợp 4 trong báo cáo).

**Hoà điểm:** sắp xếp ổn định, lấy chỉ số nhỏ hơn. Trước đó popularity từng ra 0,425 trên máy và 0,415 trên Kaggle vì các meme cùng số lượt tranh vị trí cuối.

**Chọn trọng số:** thử lưới trọng số trên A bằng CV 5 fold. Trọng số (2, 2) là bộ tốt nhất khi tính A theo số lượt gán nhãn. Tính trung bình đều thì ra (1, 2). kNN nhận trọng số 0 ở cả hai cách nên bị bỏ.

Lưới có 112 bộ: kNN 4 mức, popularity 7 mức (0 đến 8), centroid 4 mức (0 đến 2). Trọng số của dual luôn là 1, vì nhân cả ba trọng số với cùng một số dương không làm đổi thứ hạng. Chỉ tỉ lệ 1 : 2 : 2 là có ý nghĩa.

### Trọng số bằng nhau không có nghĩa là đóng góp bằng nhau

Popularity và centroid cùng có trọng số 2, nhưng bỏ từng nguồn thì kết quả rất khác:

| Bỏ nguồn | Chênh trên A | Chênh trên B |
|----------------|--------------------------------|--------------------------------|
| dual | −0,0083 [−0,0111; −0,0058] | −0,015 [−0,035; 0,000] |
| popularity | −0,0240 [−0,0294; −0,0188] | −0,330 [−0,400; −0,260] |
| centroid | −0,0008 [−0,0015; −0,0002] | 0,000 [−0,015; +0,015] |

Lý do popularity mạnh nằm ở phân bố lệch của nó. Phần lớn meme chỉ dùng một lần, nên độ lệch chuẩn của log số lượt chỉ là 0,366, và meme phổ biến nhận z rất cao:

| Số lượt dùng | 0 | 1 | 2 | 12 | 44 | 49 |
|----------------------|--------|--------|--------|--------|--------|--------|
| z(popularity) | −2,19 | −0,30 | +0,81 | +4,82 | +8,21 | +8,50 |

z(popularity) của một meme giống nhau ở mọi context. Vì thế nó tạo ra một nhóm sticker gần như luôn có mặt, còn dual và centroid thay đổi thứ tự theo từng context.

### Điểm mạnh và giới hạn

- **Dễ giải thích:** tách được mỗi nguồn đóng góp bao nhiêu điểm cho một meme.
- **Chỉ có hai trọng số phải chọn,** nên khó học vẹt hơn một mô hình xếp hạng phức tạp.
- **Trọng số dùng chung cho mọi context.** Context lạ và context quen được xử lý như nhau. Hướng 2 ở mục 15 nhằm sửa điểm này.
- **Bất lợi cho meme hiếm,** như ví dụ ở trên.
- **Chưa so với cách gộp khác,** ví dụ cộng nghịch đảo thứ hạng (RRF). RRF chỉ dùng thứ hạng nên bỏ mất khoảng cách giữa các điểm.

## 8. Kích thước tensor qua từng bước

Ký hiệu: L là số token của chuỗi dài nhất trong batch, P là tổng số ô 16 × 16 của mọi ảnh trong batch.

### Encode bằng Qwen

Batch 8 context hoặc 16 meme, số thực 16 bit (fp16).

| Bước | Tensor | Kích thước (batch 8 context) |
|------------------------------|--------------------------|--------------------------------|
| Chữ thành số | `input_ids`, `attention_mask` | 8 × L, L tối đa 4.096 |
| Ảnh thành ô | `pixel_values` | P × 1.536 |
| Lưới ô của từng ảnh | `image_grid_thw` | số ảnh × 3 |
| Qua vision encoder | đặc trưng ô | P × 1.024 |
| Qua merger | token ảnh | P/4 × 2.048 |
| Qua 28 lớp Qwen3 | `last_hidden_state` | 8 × L × 2.048 |
| Lấy token cuối, chuẩn hoá L2 | vector đại diện, 32 bit | 8 × 2.048 |

Số 1.536 bằng 3 kênh màu × 2 khung hình × 16 × 16 pixel. Mô hình dùng chung cho video nên luôn xử lý theo cặp khung hình, và ảnh tĩnh được nhân đôi. L tính cả token ảnh. Nếu đặt giới hạn 512 thì khoảng 118 context bị cắt mất nội dung, nên dự án dùng 4.096.

### Train dual-encoder

Từ đây mọi tensor đều là số thực 32 bit.

| Bước | Tensor | Kích thước |
|------------------------------|--------------------------|--------------------------------|
| Toàn bộ context | `x` | 10.078 × 2.048 |
| Toàn bộ thư viện | `memes_t` | 7.034 × 2.048 |
| Chỉ số cột của batch | `col_ids` | 576 (512 + 64) |
| Giảm chiều (ma trận A) | trọng số `down` | 256 × 2.048 |
| Tăng chiều (ma trận B) | trọng số `up` | 2.048 × 256 |
| Context sau adapter | `ctx` | 512 × 2.048 |
| Meme sau adapter | `cols` | 576 × 2.048 |
| Bảng điểm, bảng che | `logits`, `same` | 512 × 576 |
| Chiều ngược lại | `logits[:, :512].T` | 512 × 512 |
| Loss | `loss` | 1 số |

PyTorch lưu trọng số theo thứ tự (chiều ra, chiều vào), nên A có cỡ 256 × 2.048 dù nó biến 2.048 chiều thành 256.

Mỗi epoch có 20 bước: 19 batch đủ 512 cặp và một batch cuối 350 cặp. Bản cuối chạy 5 epoch, tức 100 bước cập nhật cho mỗi seed.

### Dự đoán 100 context ngày thi

| Bước | Kích thước |
|--------------------------------------------|--------------------------------|
| Vector context mới | 100 × 2.048 |
| Điểm dual của 3 seed, rồi lấy trung bình | 3 × (100 × 7.034), thành 100 × 7.034 |
| Điểm popularity | 100 × 7.034, mọi dòng giống nhau |
| Điểm centroid | 100 × 7.034 |
| Chuẩn hoá z theo dòng rồi gộp | 100 × 7.034 |
| Lấy 20 điểm cao nhất | 100 × 20 |
| File nộp | 2.000 dòng |

## 9. Một meme đi qua hệ thống

Ví dụ dùng trường hợp 1 của báo cáo (context của tập B). Hệ thống **không sinh chữ và không trò chuyện** với Qwen. "Prompt" ở đây chỉ là câu hướng dẫn cố định, cho Qwen biết cần tạo vector để làm gì.

### Bước 1. Prompt

Có hai câu, đặt trong `configs/context_ab.yaml`:

- **Cho context:** "Given a Vietnamese social media post, its parent comment and attached images, retrieve a meme image that would be a fitting reply."
- **Cho meme:** "Represent this meme image and its caption for reply retrieval."

Câu thứ hai có nhắc tới caption, nhưng dữ liệu không có chữ OCR nên bản cuối chỉ đưa ảnh. Đã thử thêm chữ OCR nhưng không dùng.

### Bước 2. Nội dung bài và bình luận

Bài gốc chỉ có ảnh, không có chữ. Bình luận cha có chữ, không có ảnh. Code ghép lại thành chuỗi sau (tên người được che):

```
<|im_start|>system
Given a Vietnamese social media post, ... a fitting reply.<|im_end|>
<|im_start|>user
<|vision_start|>[320 token ảnh]<|vision_end|>Bình luận: [tên] hai
coon bo duc ngu<|im_end|>
<|im_start|>assistant
```

Ảnh gốc 509 × 640 pixel được chỉnh về 512 × 640, chia thành 40 × 32 = 1.280 ô, rồi gộp còn 320 token. Vector của token cuối cùng là vector context. Phần trả lời (`reply`) của người thật không được đưa vào.

### Bước 3. Meme

Meme đúng là bảng sticker cười chảy nước mắt, cỡ 240 × 240 pixel, được chỉnh thành 256 × 256 và thành 64 token. Nó đi qua cùng mô hình Qwen với câu hướng dẫn cho meme. Vector này được tính một lần rồi lưu lại, cùng với 7.033 meme khác.

### Bước 4. Chấm điểm

| Nguồn điểm | Hạng của meme đúng trong 7.034 meme |
|--------------------------------------------|--------------------------------|
| Encoder gốc, chưa có adapter | 4.371 |
| Dual-encoder, trung bình 3 seed | 4 |
| Popularity (dùng 44 lần) | 2 |
| Centroid | 2 |
| **Điểm gộp** | **1** |

### Bước 5. Đầu ra

20 meme điểm cao nhất được ghi thành 20 dòng. Dòng đầu tiên của context này:

```
context_id,rank,meme_filename
q_c7f412370eac47efb0188f6ee63c3191,1,m_b722d795f2ac44fcb1a55ab397d41cd6.png
```

Context này trúng vì đáp án nằm trong 20 dòng.

### Cùng quy trình, nhưng trượt

Ở trường hợp 4, dual-encoder xếp meme đúng hạng 60, nhưng hạng cuối là 1.127. Lý do nằm ở popularity:

| Meme | Số lần dùng | z(popularity) | Đóng góp sau khi nhân 2 |
|------------------|----------------|----------------|--------------------------|
| Trường hợp 1 | 44 | +8,21 | +16,4 |
| Trường hợp 4 | 1 | −0,30 | −0,6 |

Hai meme chênh nhau 17 điểm trước khi xét nội dung. Đây là một lý do lớn khiến meme hiếm gần như không vào được 20 gợi ý. Centroid cũng kéo nó xuống: ở trường hợp 4, hạng theo centroid là 2.267.

### Nếu thêm một meme mới vào thư viện

Encode ảnh một lần rồi thêm vector vào M, không cần train lại. Tuy vậy, meme mới chưa có lượt dùng nên popularity bằng 0 và centroid bằng −1. Nó chỉ có thể lên hạng nhờ dual-encoder, và rất khó vào 20 gợi ý.

## 10. Đánh giá

- **CV 5 fold theo bài gốc** (`group_kfold`): các lượt cùng bài gốc nằm chung một fold. Code tự dừng nếu một bài gốc xuất hiện ở cả hai phía.
- **Chọn lồng nhau** (`nested_select`): chọn cấu hình trên 4 fold, chấm trên fold còn lại.
- **Bootstrap** (`paired_bootstrap` trong [metrics.py](../src/metrics.py)): lấy mẫu lại 10.000 lần, lấy phân vị 2,5% và 97,5%. Trên A lấy mẫu theo bài gốc. So hai mô hình trên cùng context. Khoảng chứa 0 thì chưa kết luận được là khác nhau.

## 11. Luật cùng bài gốc (phần mở rộng)

Code: [same_root.py](../src/same_root.py), chạy riêng qua [predict_same_root.py](../src/predict_same_root.py).

1. Tính khoá bài gốc từ chữ và SHA của ảnh.
2. Tìm bài gốc đó trong A, bỏ những lượt có bình luận cha trùng với context mới.
3. Đưa tối đa 10 meme từng dùng dưới bài đó lên đầu, còn lại lấy từ mô hình.

Không cần train. Bài gốc không có trong A thì kết quả giữ nguyên. **Chỉ dùng lúc thi nếu giảng viên đồng ý.**

## 12. Ngày thi

Code: `predict_exam` trong [predict.py](../src/predict.py), chạy bằng [notebook 04](../notebooks/04_ngay_thi.ipynb).

1. Nạp gói thi và so SHA-256 từng file, để tránh dùng nhầm bản hỏng ([exam_bundle.py](../src/exam_bundle.py)).
2. Đọc đề ([exam_input.py](../src/exam_input.py)).
3. **Ghi file dự phòng popularity trước**, để GPU hỏng vẫn có bài nộp.
4. Kiểm tra encoder đúng cấu hình lúc train, kiểm tra ảnh thiếu.
5. Encode context, chấm điểm, ghi `submission.zip`.
6. Kiểm tra file: đủ 20 dòng mỗi context, không trùng ảnh, tên file có trong thư viện ([validate_submission.py](../src/validate_submission.py)).

## 13. Cải tiến loss: InfoNCE + Function + Stance + Target

**Trạng thái:** đã chạy thử với 3 seed, 5 fold của A. Kết quả chưa tốt hơn rõ, nên **mô hình cuối không dùng**.

### Ý tưởng

InfoNCE chỉ biết "meme này đi với context này", không biết lý do. Nhãn function, stance và target cho biết người trả lời muốn làm gì. Vì vậy, thử bắt vector sau adapter phải đoán được cả ba nhãn:

$$\mathcal{L}=\mathcal{L}_{\mathrm{InfoNCE}}+\lambda_f\mathcal{L}_{\mathrm{function}}+\lambda_s\mathcal{L}_{\mathrm{stance}}+\lambda_t\mathcal{L}_{\mathrm{target}}$$

| Loss | Câu hỏi mô hình phải trả lời | Dạng | Số lớp |
|----------------|------------------------------------|------------------------|-----------|
| InfoNCE | Meme nào đi với context này? | Softmax trên meme trong batch | 576 cột |
| Function | Meme dùng để làm gì? (đùa, chế giễu, phản ứng...) | Cross-entropy có trọng số lớp | 8 |
| Stance | Thái độ nào? (trung lập, chế giễu, phản đối, ủng hộ) | Cross-entropy có trọng số lớp | 4 |
| Target | Nhắm vào ai? (người trong context, người đăng...) | Cross-entropy có trọng số lớp | 4 |

Zhang và cộng sự (2022) đã dùng dạng loss này để chọn sticker cho hội thoại tiếng Trung.

### Kiến trúc đầu vào và đầu ra

![Đầu vào và đầu ra khi học đa mục tiêu](figures/hinh_da_muc_tieu.png)

| | Mô hình hiện tại | Khi thêm loss theo nhãn |
|------------------------|--------------------------|--------------------------------|
| Đầu vào khi train | Context, meme đúng | Context, meme đúng, 3 nhãn |
| Đầu vào khi dự đoán | Context | Context, **không có nhãn** |
| Phần được train | 2 adapter và $\tau$: 2.097.153 tham số | Thêm 3 lớp tuyến tính: 32.784 tham số |
| Đầu ra khi train | Bảng điểm 512 × 576 | Thêm bảng 512 × 8, 512 × 4 và 512 × 4 |
| Đầu ra khi dự đoán | 20 meme | 20 meme. Ba lớp phân loại được bỏ đi |

- Mỗi bộ phân loại là một lớp tuyến tính đặt trên vector đã nhân 10. Vector có độ dài 1 nên nếu không phóng to thì softmax quá phẳng.
- **Cách (i):** chỉ đặt bộ phân loại ở phía context. **Cách (ii):** dùng chung cho cả context và meme.
- Nhãn `unclear` bị bỏ khỏi loss phụ, nhưng lượt đó vẫn dùng cho InfoNCE.
- Trọng số lớp tỉ lệ với $1/\sqrt{n}$, với n là số mẫu của lớp, vì nhãn rất lệch.

**Vì sao $\lambda$ phải nhỏ.** Khi đoán ngẫu nhiên, InfoNCE khoảng 6,30, còn ba loss phụ cộng lại là ln 8 + ln 4 + ln 4 = 4,85. Với $\lambda$ = 1, ba loss phụ gần bằng loss chính. Đã thử 0,03; 0,1; 0,3 và 1.

### Kết quả trên A

| Cấu hình | Hit@20 gộp | Chênh với mốc |
|------------------------------------|--------------|--------------------------------|
| Chỉ InfoNCE (mốc) | 0,0497 | |
| Cách (i), $\lambda$ = 1 | 0,0501 | +0,0004 [−0,0009; +0,0017] |
| Cách (ii), $\lambda$ = 0,3 | 0,0503 | +0,0006 [−0,0005; +0,0017] |
| Cách (ii), $\lambda$ = 1 | 0,0504 | +0,0007 [−0,0006; +0,0021] |
| Cổng cosine, cách (ii), $\lambda$ = 0,3 | **0,0505** | +0,0008 [−0,0004; +0,0019] |
| Nhãn xáo trộn, cách (ii), $\lambda$ = 0,3 | 0,0499 | +0,0002 [−0,0006; +0,0010] |

Mốc ở đây là 0,0497, khác 0,0495 của mô hình cuối, vì đây là một lần chạy khác với đúng 5 epoch. Chỉ so các dòng trong cùng bảng này.

Mọi khoảng tin cậy trong bảng đều chứa 0. Dòng nhãn xáo trộn là phép thử đối chứng: nhãn thật chỉ hơn nhãn giả 0,0004.

### Vì sao chưa có tác dụng

| Nhãn | F1 khi đoán lớp lớn nhất | F1 khi đoán từ context | Hit@20 tăng nếu biết nhãn thật |
|--------------|--------------------|--------------------|----------------------|
| Function | 0,092 | 0,165 | +0,0106 |
| Stance | 0,193 | 0,318 | +0,0097 |
| Target | 0,228 | 0,319 | +0,0031 |

Cột cuối so với popularity. Bảng cho thấy hai điều:

- **Nhãn có giá trị,** nhất là function và stance. Nếu biết trước nhãn thật thì gợi ý tốt hơn.
- **Vector context chứa ít thông tin về nhãn.** Encoder đóng băng nên loss phụ không thể thêm thông tin này vào.

Ngoài ra, nhãn function nhiễu: hai người gán cùng một lượt chỉ giống nhau 58,3% (kappa khoảng 0,34). Nhãn target thì lệch: 83,4% lượt cùng một lớp.

## 14. Đa mục tiêu và tối ưu Pareto

### Hai khái niệm cần phân biệt

- **Tối ưu đa mục tiêu** (multi-objective) là tối ưu nhiều đại lượng cùng lúc, khi chúng có thể kéo ngược nhau.
- **Tối ưu Pareto** là cách xử lý khi không có phương án nào tốt nhất ở mọi mục tiêu.

Phương án X **trội hơn** Y nếu X không kém Y ở mọi mục tiêu và tốt hơn ở ít nhất một mục tiêu. Các phương án không bị phương án nào trội hơn tạo thành **đường Pareto**. Trên đường này, muốn cải thiện một mục tiêu thì phải hy sinh mục tiêu khác.

### Pareto khi chọn mô hình

![Đường Pareto giữa hai cách tính Hit@20 trên A, 1 seed](../report/figures/hinh_pareto.png)

Hai mục tiêu là hai cách tính Hit@20 trên A: tính đều (nhạy với meme hiếm) và theo lượt gán (nghiêng về meme phổ biến). "Dành chỗ" nghĩa là giữ một số vị trí trong 20 gợi ý cho riêng dual-encoder.

| Cấu hình | A, đều | A, theo lượt gán | B (tham khảo) |
|--------------------------|--------------|--------------------|----------------|
| Không dành chỗ (đang dùng) | 0,0492 | **0,371** | 0,430 |
| 1 chỗ | 0,0536 | 0,370 | 0,425 |
| 2 chỗ | 0,0540 | 0,367 | 0,425 |
| 4 chỗ | **0,0542** | 0,360 | 0,420 |

Cả bốn đều nằm trên đường Pareto. Mô hình cuối chọn đầu nghiêng về meme phổ biến. Đó là một lựa chọn ưu tiên, không phải phương án tốt nhất tuyệt đối.

**Cách chọn một điểm:** đặt mức giảm cho phép $\varepsilon$ **trước khi** xem kết quả. Sau đó chọn cấu hình có A đều cao nhất, với điều kiện A theo lượt gán không giảm quá $\varepsilon$.

### Pareto khi train: MGDA

Mỗi loss có một gradient, tức một hướng muốn sửa trọng số. MGDA (Sener và Koltun, 2018) tìm bộ trọng số sao cho tổng gradient ngắn nhất:

$$\min_{\alpha}\Big\|\sum_k \alpha_k\nabla\mathcal{L}_k\Big\|^2,\qquad \alpha_k\ge 0,\quad \sum_k\alpha_k=1$$

Nếu nghiệm khác 0, đi ngược hướng đó một bước đủ nhỏ sẽ giảm mọi loss. Nếu bằng 0, mô hình đang ở điểm dừng Pareto.

**Điểm yếu với dự án này:** loss có gradient lớn bị cho trọng số nhỏ. Ví dụ hai gradient vuông góc, dài 3 và 1, thì trọng số là 0,1 và 0,9. Trong lần chạy thật, InfoNCE chỉ còn nhận khoảng 5% tổng trọng số ở epoch 5, dù nó là mục tiêu chính.

| Cách kết hợp loss | InfoNCE có được coi là chính không | Chênh Hit@20 |
|--------------------------|------------------------------|--------------------------------|
| Cộng với $\lambda$ cố định, bản tốt nhất | Có | +0,0007 [−0,0006; +0,0021] |
| Cổng cosine | Có | +0,0008 [−0,0004; +0,0019] |
| MGDA, không chuẩn hoá | Không | **−0,0023 [−0,0044; −0,0003]** |
| MGDA, có chuẩn hoá loss | Không | +0,0002 [−0,0011; +0,0014] |

**Cổng cosine** (Du và cộng sự, 2018) chỉ cộng một loss phụ khi gradient của nó cùng hướng với InfoNCE. Đây là cách hợp nhất với dự án, vì InfoNCE vẫn là mục tiêu chính.

**Các loss có xung đột không?** Gần như không. Cosine giữa gradient của InfoNCE và ba loss phụ chỉ từ 0,01 đến 0,10, tức gần vuông góc. Vì vậy thuật toán xử lý xung đột có rất ít việc để làm.

## 15. Hướng nghiên cứu mở rộng

Xung đột thật của dự án nằm ở kết quả gợi ý: **meme phổ biến và meme hiếm**.

| Mục tiêu nên cân bằng | Cách đo | Hiện tại |
|------------------------------|------------------------------------|------------------|
| Đúng với meme phổ biến | Hit@20 trên A, đáp án gặp từ 12 lần | 0,9633 |
| Đúng với meme hiếm | Hit@20 trên A, đáp án gặp 1–2 lần | 0,0007 |
| Đa dạng | Số meme khác nhau gợi ý cho 200 context của B | 69 |
| Hợp ý định giao tiếp | Tỉ lệ gợi ý cùng function hoặc stance với đáp án | Chưa đo |

Năm hướng, xếp theo thứ tự ưu tiên. **Chưa hướng nào được chạy.**

| Hướng | Đầu vào thay đổi | Đầu ra thay đổi | Cần train lại |
|----------------------------|------------------------------|------------------------------|----------------|
| 1. Chọn cấu hình bằng Pareto | Không đổi | Một đường Pareto và quy tắc chọn | Không |
| 2. Trọng số gộp theo context | Thêm đặc điểm context, ví dụ bài gốc đã gặp chưa | Mỗi context có bộ trọng số riêng | Chỉ phần gộp |
| 3. Câu trả lời làm mục tiêu phụ | Thêm `reply` khi train (44% lượt có) | Không đổi | Adapter |
| 4. Loss function, stance cùng LoRA | Thêm nhãn khi train | Không đổi | Encoder, bằng LoRA |
| 5. Một mô hình, nhiều điểm Pareto | Thêm mức ưu tiên r khi dự đoán | 20 meme thay đổi theo r | Mỗi mục tiêu một adapter |

- **Hướng 1** làm trước vì dùng lại được điểm số đã lưu.
- **Hướng 4** nối tiếp thí nghiệm ở mục 13. Khi encoder được train, vector context có thể chứa nhiều thông tin về nhãn hơn. Cần có kết quả LoRA với riêng InfoNCE trước, để biết phần tăng đến từ đâu. Nên bỏ target vì ít giá trị nhất.
- **Hướng 5** dựa trên PaLoRA (Dimitriadis và cộng sự, 2025). Áp dụng vào dự án, công thức có thể là:

$$f_r(x)=\mathrm{normalize}\Big(x+\sum_k r_k B_kA_kx\Big),\qquad r_k\ge 0,\quad \sum_k r_k=1$$

Người dùng chỉnh r để nhận gợi ý an toàn hoặc mới lạ, không cần train lại.

**Bài học chung:** chỉnh trọng số chỉ di chuyển dọc theo đường Pareto. Luật cùng bài gốc cho thấy thêm thông tin mới có thể đẩy cả đường lên: ở nhóm meme gặp 1–2 lần, Hit@20 tăng từ 0,0007 lên 0,0408, còn nhóm từ 12 lần chỉ giảm từ 0,9633 xuống 0,9501.

### Nguồn đã dùng

Với Zhang và cộng sự cùng Sener và Koltun, phần phương pháp đã được đọc và đối chiếu. Với Du và cộng sự cùng Dimitriadis và cộng sự, mới đối chiếu phần tóm tắt. **Hãy tự đọc lại trước khi nhắc tới các bài này trong buổi vấn đáp.**

- Li và cộng sự (2026), Qwen3-VL-Embedding: arxiv.org/abs/2601.04720
- Bai và cộng sự (2025), Qwen3-VL: arxiv.org/abs/2511.21631
- van den Oord và cộng sự (2018), InfoNCE: arxiv.org/abs/1807.03748
- Zhang và cộng sự (2022), chọn sticker bằng học đa nhiệm: arxiv.org/abs/2209.07697
- Sener và Koltun (2018), MGDA: arxiv.org/abs/1810.04650
- Du và cộng sự (2018), cổng cosine: arxiv.org/abs/1812.02224
- Dimitriadis và cộng sự (2025), PaLoRA: arxiv.org/abs/2407.08056

## 16. Thầy bảo "mở code chỗ..." thì mở đâu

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
| Câu hướng dẫn cho Qwen | `configs/context_ab.yaml` | `query_instruction`, `doc_instruction` |
| Lấy token cuối, chuẩn hoá | `src/qwen_embedder.py` | `_encode_batch` |
| Loss theo nhãn, MGDA, cổng cosine | `outputs/context_ab/exp_multitask/diag_gpu.py` | `train`, `minnorm` |
