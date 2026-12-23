---
khoa: Trí tuệ nhân tạo
loai_tai_lieu: Báo cáo cuối kỳ
mon: Khoa học dữ liệu
de_tai: Đề xuất meme trả lời theo ngữ cảnh hội thoại tiếng Việt (ViMemeRec)
ho_ten: Phạm Gia Khánh
msv: B25DCTN064
lop: D25CTTN01-B
giang_vien: TS. Trần Tiến Công
dia_diem: Hà Nội
thoi_gian: Tháng 12/2026
viet_tat:
  - [CI, "Confidence interval: khoảng tin cậy"]
  - [Hit@20, Tỷ lệ context có meme đúng nằm trong 20 gợi ý]
  - [InfoNCE, Hàm mất mát tương phản dùng để train dual-encoder]
  - [kNN, "k-nearest neighbors: k láng giềng gần nhất"]
  - [LoRA, "Low-rank adaptation: tinh chỉnh mô hình bằng một số ít tham số"]
  - [MRR@20, "Mean reciprocal rank: trung bình nghịch đảo thứ hạng của đáp án trong 20 gợi ý"]
  - [OCR, "Optical character recognition: nhận dạng chữ trong ảnh"]
  - [SHA-256, "Mã băm của file ảnh, dùng để nhận ra hai file giống hệt nhau"]
---

# Giới thiệu (Introduction)

## Bối cảnh

Trên mạng xã hội, người dùng thường trả lời nhau bằng meme thay cho chữ. Nghĩa của một meme không nằm trọn trong bức ảnh. Cùng một ảnh có thể để đồng tình, để chế giễu, hoặc chỉ để đùa, tùy vào bài đăng và bình luận đứng trước nó. Vì vậy, một hệ thống gợi ý meme phải đọc cả bài đăng gốc lẫn bình luận đang được trả lời.

## Phát biểu bài toán

Đầu vào là một context hội thoại, gồm bài đăng gốc (root post), bình luận cha (parent comment) và ảnh đi kèm. Hệ thống không được thấy nội dung câu trả lời. Đầu ra là 20 meme khác nhau, chọn từ một thư viện có sẵn.

Kết quả được chấm bằng Recall@20: một context được tính là đúng nếu meme mà người thật đã dùng nằm ở bất kỳ vị trí nào trong 20 gợi ý. Mỗi context chỉ có một đáp án, nên chỉ số này bằng Hit@20. Báo cáo dùng tên Hit@20 trong các bảng.

## Thách thức

Khó khăn lớn nhất đến từ dữ liệu. Khoảng 73% meme trong thư viện chỉ xuất hiện một lần, nên mô hình có rất ít ví dụ để học về chúng. Một context cũng có thể hợp với nhiều meme, nhưng chỉ meme thực tế được tính đúng. Ngoài ra, nhiều context thiếu chữ: 71 trong 200 context đánh giá không có chữ ở bình luận cha.

## Nghiên cứu liên quan

Kohita và Yoshioka (2026) xây dựng bộ dữ liệu 100.000 cặp context và meme để đo khả năng chọn meme trả lời. Họ nhận thấy không mô hình nào vượt ổn định cách luôn chọn meme phổ biến nhất, và thêm thông tin hình ảnh không làm kết quả tốt hơn một cách ổn định. Liang và cộng sự (2024) nghiên cứu việc chọn sticker để trả lời trong hội thoại tiếng Trung. Họ dùng nhãn ý định và mô tả sticker do mô hình ngôn ngữ sinh ra.

Hai kết quả này định hướng cho dự án ở hai điểm. Thứ nhất, độ phổ biến phải là mốc so sánh chính. Thứ hai, việc thêm mô tả meme đáng thử, nhưng cần đo xem nó có giúp thật không.

## Đóng góp của dự án

- Một hệ thống gợi ý chạy được, gộp điểm từ một mô hình nhỏ được train và lịch sử sử dụng meme.
- Một quy trình đánh giá có lọc rò rỉ dữ liệu và có khoảng tin cậy cho mọi so sánh chính.
- Phân tích đóng góp của từng thành phần, kể cả những cải tiến đã thử mà không có tác dụng.
- Một luật mở rộng, dùng lại các meme đã xuất hiện dưới cùng bài gốc.

# Hiểu dữ liệu (Dataset Understanding)

## Cấu trúc dữ liệu

Dữ liệu gồm hai tập. Tập A dùng để train và tra cứu, tập B dùng để đánh giá. Đơn vị cơ bản là một lượt dùng (occurrence): một lần một meme xuất hiện trong một context cụ thể, kèm nhãn do người gán. Dữ liệu thực nhận không có ba trường ocr_text, thread_depth và thread_id.

Bảng: Quy mô hai tập dữ liệu
| Mục | Tập A | Tập B |
|---|---|---|
| Vai trò | Train và tra cứu | Đánh giá |
| Số dòng nhãn | 27.146 | 200 |
| Số lượt dùng sau khi gộp | 11.077 | 200 |
| Số meme khác nhau | 7.034 | 127, đều có trong A |
| Số ảnh | 11.205 | 321 |

## Quan sát từ việc gán nhãn ViMemeShift

Mỗi cặp ViMemeShift gồm hai context dùng cùng một ảnh meme. Hai context được gán nhãn độc lập theo ba chiều: đối tượng mà meme hướng tới (target), thái độ (stance) và chức năng (function).

Trong 200 cặp đã nộp, 104 cặp có ít nhất một chiều thay đổi. Đối tượng thay đổi nhiều nhất, thái độ thay đổi ít nhất.

Bảng: Thay đổi giữa hai context trong 200 cặp
| Chiều | Giống | Khác | Chưa rõ |
|---|---|---|---|
| Đối tượng (target) | 122 | 78 | 0 |
| Thái độ (stance) | 174 | 19 | 7 |
| Chức năng (function) | 155 | 44 | 1 |
| Có ít nhất một thay đổi | 90 (không) | 104 (có) | 6 |

Ba ví dụ dưới đây so sánh cảm nhận của người gán nhãn về ảnh với nhãn sau khi xét cả context.

- **Cặp 9, chú mèo cười kèm chữ “HA HA”.** Người gán nhãn thấy meme này mang tính hài hước. Nhãn ở context B giữ nghĩa đó: meme cười theo bài đăng con gà “Cục cục cục”. Ở context A, bình luận cha khoe “cái ảnh đẹp trai của anh” và lời đáp là “Đẹp troai phết”, nên nhãn chuyển thành chế giễu người khoe ảnh. Cả ba chiều đều thay đổi.
- **Cặp 94, nhân vật anime gục ngã vì Google không tìm ra kết quả.** Người gán nhãn thấy ảnh thiên về chế giễu. Tuy vậy, cả hai context đều hỏi tên một bộ anime. Ở A, lời đáp “Duy Anh ra thì bảo tôi nhé” là câu đùa. Ở B, lời đáp “nó ko ra nên tôi mới hỏi chứ” là phản đối. Đối tượng giữ nguyên, còn thái độ và chức năng thay đổi.
- **Cặp 115, mèo Tom mở cửa và gặp các chiến binh mặc giáp.** Người gán nhãn cảm nhận sự ngạc nhiên và tò mò ở cả hai context: ảnh có câu “Sẽ chẳng có cô gái nào thích tôi” và ảnh có lời rủ “hãy cùng tôi giết quỷ”. Nhãn thì khác nhau: ở A, lời đáp “Thk dị giáo” được gán là chế giễu người đăng; ở B, meme được gán là hưởng ứng lời rủ. Cặp này cho thấy nhãn còn phụ thuộc vào cách đọc của người gán.

Ở tập B, chức năng lệch mạnh về gây cười: 128 context là humor, 49 là reaction, 14 là mockery và 9 thuộc các loại khác.

## Phân bố đuôi dài

Hình dưới đây cho thấy phần lớn meme rất hiếm. Có 5.147 meme, tức 73,2% thư viện, chỉ được dùng một lần. Ở đầu kia, 31 meme được dùng từ 12 lần trở lên chỉ chiếm 0,4% thư viện nhưng chiếm 6,7% số lượt dùng. Meme phổ biến nhất có 72 lượt.

![Phân bố số lượt dùng của meme trong tập A](figures/hinh_1_duoi_dai.png)

Khi xem bằng mắt 25 meme được dùng nhiều nhất trong dữ liệu train, khoảng 15 meme là sticker cảm xúc, ví dụ bảng mặt cười hoặc con vật hoạt hình. Loại ảnh này hợp với gần như mọi context, và đây có thể là lý do chúng phổ biến. Trong nhóm này còn có một ảnh quảng cáo bán dữ liệu, tức nội dung rác lọt vào bộ dữ liệu.

## Tập A và tập B có phân bố khác nhau

Nếu luôn gợi ý 20 meme phổ biến nhất, Hit@20 là 0,425 trên B nhưng chỉ 0,040 trên A. Lý do là đáp án của B thường là meme phổ biến hơn nhiều. Trên B, 88 trong 200 context (44%) có đáp án là meme xuất hiện từ 12 lần trở lên trong dữ liệu train. Trên A, tỷ lệ này là 3,8%.

Đề bài không cho biết 100 context kiểm tra ẩn giống tập nào hơn. Vì vậy, các so sánh chính trong báo cáo đều được đo trên cả hai tập.

## Chuẩn bị dữ liệu và lọc rò rỉ

Quy trình chuẩn bị gồm ba bước:

1. Gộp các dòng do nhiều người gán cho cùng một lượt dùng.
2. Nhận diện meme bằng mã SHA-256 của file ảnh, để hai file giống hệt nhau được tính là một meme.
3. Bỏ khỏi A mọi lượt có cùng bài gốc với một context của B.

Bước cuối là bắt buộc, vì 140 trong 200 context của B trùng y hệt một context trong A. Nếu không lọc, mô hình chỉ cần tra lại là ra đáp án. Sau khi bỏ 999 lượt, còn 10.078 lượt thuộc 3.090 bài gốc. Ảnh hưởng của việc lọc thấy rõ ở phương pháp kNN: khi chuyển từ lọc context trùng sang lọc cả bài gốc, Hit@20 trên B giảm từ 0,135 xuống 0,090.

# Phương pháp đề xuất (Proposed Method)

## Tổng quan

Hệ thống tính ba nguồn điểm cho mỗi meme trong thư viện, cộng chúng lại, rồi lấy 20 meme cao điểm nhất. Vector của meme được tính sẵn, nên lúc dự đoán chỉ cần encode context mới.

![Pipeline của mô hình cuối](figures/hinh_2_pipeline.png)

## Biểu diễn context và meme

Dự án dùng Qwen3-VL-Embedding-2B (Li và cộng sự, 2026), một mô hình đưa chữ và ảnh vào cùng một không gian vector 2.048 chiều. Mô hình này được giữ nguyên, không train thêm.

Phía context gồm chữ của bài gốc và bình luận cha, kèm tối đa hai ảnh, ưu tiên ảnh của bài gốc. Nếu bình luận cha trùng với bài gốc thì chỉ giữ một bản. Phía meme chỉ dùng ảnh. Nội dung câu trả lời không được đưa vào, vì context kiểm tra không có thông tin này.

Khi kiểm tra encoder, ví dụ chỉ có chữ khớp với kết quả nhà phát hành công bố. Ví dụ có ảnh lệch tối đa 0,037 ở độ phân giải đang dùng, và dự án chưa xác định được nguyên nhân.

## Dual-encoder và hàm mất mát

Dữ liệu chỉ có khoảng 10.000 lượt dùng, nên dự án không train lại toàn bộ encoder. Thay vào đó, mỗi phía (context và meme) có thêm một adapter nhỏ để hiệu chỉnh vector:

f(x) = normalize(x + B A x)

Trong đó A giảm vector từ 2.048 xuống 256 chiều, còn B đưa trở lại 2.048 chiều. B được khởi tạo bằng 0, nên trước khi train, mô hình cho kết quả đúng bằng encoder gốc. Hai adapter có tổng cộng khoảng 2,1 triệu tham số. Điểm dual là cosine giữa vector context và vector meme sau hiệu chỉnh.

Hàm mất mát là InfoNCE hai chiều (van den Oord và cộng sự, 2018). Với mỗi context, mô hình học cách kéo meme đúng lại gần, và đẩy xa các meme khác trong cùng batch cùng 64 meme lấy ngẫu nhiên. Meme trùng SHA-256 với đáp án không bị tính là mẫu sai.

## Popularity và centroid

Hai nguồn điểm còn lại lấy từ lịch sử sử dụng trong dữ liệu train:

- Popularity bằng log(1 + số lượt dùng). Điểm này giống nhau với mọi context.
- Centroid là cosine giữa context mới và trung bình các context từng dùng meme đó. Meme chưa có trong dữ liệu train nhận điểm −1.

## Hàm xếp hạng

Ba nguồn điểm có thang đo khác nhau, nên mỗi nguồn được chuẩn hoá theo từng context trước khi cộng (trừ trung bình rồi chia độ lệch chuẩn, ký hiệu z):

score = z(dual) + 2 × z(popularity) + 2 × z(centroid)

Điểm dual là trung bình của ba lần train với ba seed khác nhau, để kết quả bớt phụ thuộc vào may rủi. Mỗi mã SHA-256 chỉ có một điểm, nên 20 gợi ý không bao giờ trùng ảnh.

## Phần mở rộng: meme cùng bài gốc

Khi phân tích tập A, dự án nhận thấy nhiều người dùng lại cùng một meme dưới một bài đăng, kể cả meme rất hiếm trong toàn thư viện. Từ đó có một luật đơn giản. Nếu bài gốc của context mới đã có trong A, tối đa 10 meme từng dùng dưới bài đó được đưa lên đầu danh sách, xếp theo số lượt dùng. Các vị trí còn lại lấy từ hàm xếp hạng ở trên.

Bài gốc được nhận diện bằng chữ và mã SHA-256 của ảnh. Những lượt có context trùng y hệt context mới bị loại, vì dùng chúng là tra lại đáp án chứ không phải gợi ý. Nếu bài gốc chưa có trong A thì kết quả giữ nguyên. Luật này không cần train.

Phần mở rộng được báo cáo tách riêng ở mục 5.6. Các kết quả khác trong báo cáo không dùng luật này.

## Nguồn mô hình

Bảng: Các mô hình pretrained đã dùng
| Mô hình | Giấy phép | Vai trò |
|---|---|---|
| Qwen3-VL-Embedding-2B | Apache-2.0 | Encoder chính |
| Qwen3-VL-4B-Instruct | Apache-2.0 | Đọc chữ và mô tả meme (chỉ thí nghiệm) |
| Qwen3-VL-Reranker-2B | Apache-2.0 | Xếp lại ứng viên (chỉ thí nghiệm) |

Cả ba mô hình lấy từ trang Qwen trên Hugging Face và đều được giữ nguyên trọng số. Phần do dự án tự train là hai adapter của dual-encoder.

# Thiết lập thực nghiệm (Experimental Setup)

## Chia dữ liệu

Trên A, dự án dùng cross-validation 5 fold. Mọi lượt dùng thuộc cùng một bài gốc nằm trong cùng một fold, nên phần đánh giá luôn là hội thoại mới. Trên B, mô hình được train bằng toàn bộ A đã lọc, rồi chấm trên 200 context.

## Chỉ số và khoảng tin cậy

Chỉ số chính là Hit@20, so khớp bằng SHA-256. MRR@20 là chỉ số phụ, cho biết đáp án đứng cao hay thấp trong 20 gợi ý.

Trên A có hai cách tính trung bình. Cách "đều" coi mọi lượt dùng như nhau và là cách tính mặc định. Cách "theo lượt gán" nhân mỗi lượt với số người đã gán nhãn cho nó, nên nghiêng về meme phổ biến và gần với B hơn.

Khoảng tin cậy 95% được tính bằng bootstrap với 10.000 lần lấy mẫu. Trên A, việc lấy mẫu làm theo bài gốc, vì các lượt cùng bài không độc lập với nhau. Hai mô hình được so sánh từng cặp trên cùng tập context. Khi khoảng tin cậy của chênh lệch chứa 0, báo cáo kết luận là chưa thấy khác biệt rõ.

## Các baseline

- Popularity: luôn gợi ý 20 meme được dùng nhiều nhất.
- Zero-shot: cosine giữa vector context và vector meme của encoder gốc, không train.
- Centroid: nguồn điểm centroid dùng một mình.
- kNN: 50 context gần nhất bỏ phiếu cho meme của chúng.

## Tham số và cách chọn

Tham số và trọng số gộp chỉ được chọn trên A. Khi so nhiều cấu hình, dự án dùng cách chọn lồng nhau: chọn trên bốn fold rồi chấm trên fold còn lại. Cách này tránh việc báo cáo một con số đẹp chỉ vì đã thử nhiều lần.

Số epoch được ước lượng bằng dừng sớm trên 15% bài gốc tách ra từ phần train. Ở 14 trong 15 lượt train, epoch tốt nhất nằm trong khoảng 4 đến 6. Bản cuối được train cố định 5 epoch.

Bảng: Tham số của dual-encoder
| Tham số | Giá trị |
|---|---|
| Hạng của adapter | 256 |
| Learning rate | 0,001 |
| Weight decay | 0,0001 |
| Temperature ban đầu | 0,05 (được học tiếp) |
| Batch size | 512 |
| Số meme ngẫu nhiên làm mẫu sai | 64 |
| Số epoch của bản cuối | 5 |
| Seed | 0, 1, 2 |

## Môi trường chạy

Bước encode chạy trên Kaggle với GPU Tesla T4, độ chính xác fp16, hết 2.014 giây cho toàn bộ dữ liệu. Phiên bản phần mềm là Python 3.13, PyTorch 2.11.0 và Transformers 5.20.2. Từ vector đã lưu, các bước train adapter và chấm điểm chạy được trên CPU.

# Kết quả và phân tích (Results and Analysis)

## So sánh với baseline

Trên A, mô hình cuối đạt 0,0495, so với 0,0404 của popularity. Chênh lệch là +0,0091 với khoảng tin cậy [+0,0064; +0,0122], tương đương tăng khoảng 23%. Trên B, mô hình trúng 86 trong 200 context, còn popularity trúng 85. Chênh lệch +0,005 [−0,010; +0,025] chưa đủ để nói mô hình tốt hơn.

Bảng: Hit@20 của các phương pháp, kèm khoảng tin cậy 95%
| Phương pháp | A, đều | A, theo lượt gán | B |
|---|---|---|---|
| Popularity | 0,040 [0,035; 0,046] | 0,351 | 0,425 [0,355; 0,495] |
| Zero-shot | 0,024 [0,020; 0,028] | 0,022 | 0,015 [0,000; 0,035] |
| Centroid | 0,037 [0,033; 0,042] | 0,230 | 0,230 [0,175; 0,290] |
| kNN | 0,024 [0,021; 0,029] | 0,068 | 0,090 [0,050; 0,130] |
| Dual-encoder, 1 seed | 0,031 [0,026; 0,037] | 0,046 | 0,045 [0,020; 0,075] |
| Gộp điểm, 1 seed | 0,049 [0,044; 0,055] | 0,370 | 0,430 [0,360; 0,500] |
| **Gộp điểm, 3 seed (mô hình cuối)** | **0,050 [0,044; 0,056]** | **0,373** | **0,430 [0,360; 0,495]** |

Việc train có tác dụng rõ. So với encoder gốc, dual-encoder 1 seed tăng 0,0075 [+0,0034; +0,0119] trên A và 0,030 [+0,005; +0,060] trên B. Tuy vậy, khi đứng một mình, không nguồn điểm nào hơn được popularity.

MRR@20 của mô hình cuối trên B là 0,155, thấp hơn một chút so với 0,160 của popularity. Điều này không ảnh hưởng đến điểm thi, vì Recall@20 không xét vị trí trong 20 gợi ý.

## Đóng góp của từng nguồn điểm

Bảng dưới đây bỏ từng nguồn điểm và giữ nguyên trọng số của các nguồn còn lại.

Bảng: Kết quả khi bỏ từng nguồn điểm
| Cấu hình | A | Chênh trên A | B | Chênh trên B |
|---|---|---|---|---|
| Đủ ba nguồn | 0,0495 | mốc | 0,430 | mốc |
| Bỏ dual-encoder | 0,0412 | −0,0083 [−0,0111; −0,0058] | 0,415 | −0,015 [−0,035; 0,000] |
| Bỏ centroid | 0,0487 | −0,0008 [−0,0015; −0,0002] | 0,430 | 0,000 [−0,015; +0,015] |
| Bỏ popularity | 0,0255 | −0,0240 [−0,0294; −0,0188] | 0,100 | −0,330 [−0,400; −0,260] |

Popularity là nền của hệ thống: bỏ nó đi thì kết quả giảm mạnh nhất trên cả hai tập. Dual-encoder tạo ra gần hết phần tăng thêm trên A. Không có nó, mô hình chỉ còn 0,0412, gần bằng popularity. Centroid đóng góp rất ít.

## Các cải tiến đã thử

Dự án đã thử nhiều hướng để cải thiện mô hình gộp. Kết quả được tóm tắt trong bảng sau.

Bảng: Các cải tiến đã thử
| Hướng | Chênh trên A | Chênh trên B | Quyết định |
|---|---|---|---|
| Thêm chữ và mô tả meme (a) | −0,0003 [−0,0022; +0,0017] | +0,005 [0,000; +0,015] | Không dùng |
| Dành 2 chỗ cho dual-encoder (a) | +0,0048 [+0,0027; +0,0070] | −0,005 [−0,015; 0,000] | Không dùng |
| Trung bình 3 seed (a) | +0,0003 [−0,0009; +0,0015] | 0,000 [−0,015; +0,015] | Dùng |
| Dò tham số (a) | −0,0002 [−0,0015; +0,0012] | +0,005 [0,000; +0,015] | Không dùng |
| Reranker (b) | +0,0012 [−0,0003; +0,0027] | +0,010 [0,000; +0,025] | Không dùng |
| Bản gần trùng là mẫu đúng (b) | +0,0002 [−0,0007; +0,0011] | Không chấm | Không dùng |
| Hiệu chỉnh logQ (b) | +0,0006 [−0,0010; +0,0023] | Không chấm | Không dùng |
| 4 epoch thay vì 5 (c) | +0,0017 [+0,0002; +0,0032] | Không chấm | Giữ 5 epoch |
| Chống học vẹt, 9 cấu hình (c) | +0,0009 [−0,0004; +0,0022] | Không chấm | Không dùng |

Mốc so sánh: (a) mô hình gộp 1 seed; (b) mô hình gộp 3 seed, dừng sớm; (c) mô hình gộp 3 seed, train đủ 5 epoch. Các hướng dò tham số, reranker, 4 epoch và chống học vẹt dùng cách chọn lồng nhau.

**Thêm chữ và mô tả meme.** Qwen3-VL-4B-Instruct đọc chữ và viết mô tả cho cả 7.034 meme, nhưng kết quả không tốt hơn. Có thể do mô tả quá chung: 89% câu mô tả tình huống dùng có từ "hài hước", nên khó phân biệt meme này với meme khác.

**Dành chỗ cho dual-encoder.** Dành 2 trong 20 vị trí cho dual-encoder giúp tăng rõ trên A nhưng làm mất một context trên B. Đây là sự đánh đổi giữa meme hiếm và meme phổ biến, nên bản cuối không dùng.

**Reranker.** Mô hình này đọc cùng lúc context và từng meme để xếp lại 100 ứng viên. Nó xếp đáp án ở hạng trung vị 36 trên A và 31 trên B, trong khi mô hình hiện tại là 20 và 5. Kết quả không đạt điều kiện đặt ra trước khi chạy, là khoảng tin cậy trên A phải nằm trên 0.

**Loss mới.** Thư viện có nhiều bản lưu lại của cùng một ảnh, với mã SHA-256 khác nhau. Dự án thử coi các bản này là mẫu đúng, theo cách của Khosla và cộng sự (2020), và thử hiệu chỉnh theo độ phổ biến, theo Khrylchenko và cộng sự (2025). Cả hai đều chưa tạo ra khác biệt rõ.

**Học vẹt.** Khi train dài hơn, dual-encoder bắt đầu nhớ dữ liệu train. Đo trên 4 fold với 1 seed, từ epoch 5 đến epoch 15, Hit@20 trên dữ liệu đã train tăng từ 0,098 lên 0,721, còn trên dữ liệu mới giảm từ 0,031 xuống 0,019. Dropout, weight decay, trung bình trọng số và giảm dần learning rate không cho kết quả tốt hơn việc chỉ train ít đi một epoch. Mức hơn của 4 epoch so với 5 epoch rất nhỏ, khoảng 0,17 context trên 100, nên bản cuối giữ nguyên 5 epoch.

## Kết quả theo độ phổ biến của đáp án

Hình dưới đây cho thấy hạn chế lớn nhất của mô hình. Khi đáp án là meme xuất hiện từ 12 lần trở lên, mô hình trúng 96,3% trên A và 95,5% trên B. Khi đáp án xuất hiện từ 0 đến 5 lần, mô hình trượt cả 98 context của B.

![Hit@20 của mô hình cuối theo số lần meme đúng có trong phần train](figures/hinh_3_do_pho_bien.png)

Danh sách gợi ý cũng ít thay đổi theo context. Với 200 context của B, mô hình chỉ dùng 69 meme khác nhau. Trong đó có 10 meme xuất hiện ở ít nhất 90% context và chiếm khoảng một nửa số vị trí. Nói cách khác, context mới chỉ ảnh hưởng đến một phần nhỏ của danh sách.

## Phân tích lỗi

Bảng: Kết quả của mô hình cuối trên B theo nhóm context
| Nhóm | Số context | Đáp án dùng từ 12 lần | Trúng | Hit@20 |
|---|---|---|---|---|
| Humor | 128 | 39% | 51 | 0,398 [0,312; 0,484] |
| Reaction | 49 | 69% | 32 | 0,653 [0,510; 0,776] |
| Mockery | 14 | 0% | 0 | 0,000 |
| Chức năng khác | 9 | 44% | 3 | 0,333 [0,000; 0,667] |
| Bài gốc có chữ | 116 | 47% | 56 | 0,483 [0,388; 0,569] |
| Bài gốc không có chữ | 84 | 39% | 30 | 0,357 [0,250; 0,464] |

Kết quả từng nhóm đi theo độ phổ biến của đáp án. Nhóm reaction trúng nhiều nhất vì 69% đáp án là meme phổ biến. Nhóm mockery không trúng context nào, vì không đáp án nào thuộc loại phổ biến. Context có chữ ở bài gốc trúng nhiều hơn, nhưng popularity cũng chênh tương tự giữa hai nhóm, nên chưa thể nói là nhờ chữ.

Tám trường hợp dưới đây được chọn có chủ đích để minh hoạ từng loại đúng và sai, không phải mẫu ngẫu nhiên. Hạng là vị trí của đáp án trong 7.034 meme; mô hình trúng khi hạng không quá 20.

Bảng: Hạng của đáp án trong tám trường hợp điển hình
| Trường hợp | Loại | Số lần dùng | Mô hình cuối | Popularity | Dual-encoder |
|---|---|---|---|---|---|
| 1 | Đúng, meme phổ biến | 44 | 1 | 2 | 4 |
| 2 | Đúng, popularity sai | 11 | 14 | 27 | 31 |
| 3 | Đúng, khớp chủ đề | 16 | 3 | 13 | 2 |
| 4 | Sai, meme hiếm | 1 | 1.127 | 1.695 | 60 |
| 5 | Sai, popularity đúng | 12 | 48 | 20 | 6.890 |
| 6 | Sai, context thiếu chữ | 7 | 68 | 78 | 1.568 |
| 7 | Sai, gợi ý vẫn hợp lý | 4 | 317 | 252 | 5.034 |
| 8 | Sai, hiểu nhầm ý định | 4 | 378 | 187 | 3.234 |

**Trường hợp 1.** Bài đăng là một tin gây cười về cuộc cãi nhau xem con bò trên lon nước là đực hay cái. Đáp án là bảng sticker cười chảy nước mắt. Meme này vừa phổ biến vừa hợp không khí, nên mô hình xếp đầu tiên.

**Trường hợp 2.** Bài đăng có hai ảnh soi gương và hỏi màu nào đẹp hơn. Đáp án là một bảng sticker mặt cười ít phổ biến hơn. Điểm từ context kéo nó từ hạng 27 lên 14. Trên B chỉ có hai trường hợp mà mô hình đúng còn popularity sai.

**Trường hợp 3.** Ảnh quân sự kèm chữ nói đàm phán bế tắc, và bài nhắc tới chiến tranh thế giới. Đáp án là tượng Nữ thần Tự do giữa đoàn khí cầu chiến tranh. Dual-encoder xếp nó hạng 2, có thể nhờ chủ đề chiến tranh chung giữa hai ảnh.

**Trường hợp 4.** Bài đăng là ảnh chuột cầm súng, đòi mọi người đưa ảnh mập nhất trong máy. Đáp án là ảnh một con chuột khác thách "vào đây mà ăn". Dual-encoder xếp khá cao, nhưng meme chỉ được dùng một lần nên popularity và centroid kéo xuống hạng 1.127.

**Trường hợp 5.** Bài đăng là một trang truyện tranh căng thẳng, không kèm chữ. Đáp án là bảng sticker mèo xanh đổ mồ hôi. Popularity đủ để trúng, nhưng dual-encoder xếp đáp án gần cuối và đẩy nó ra khỏi 20 gợi ý. Trên B chỉ có một trường hợp như vậy.

**Trường hợp 6.** Ảnh phi hành gia cầm tấm bảng nói không thấy Chúa trên này, và chữ chỉ nằm trong ảnh. Đáp án là ảnh một người đội mũ thần tài. Muốn chọn đúng, mô hình phải đọc được chữ trong ảnh rồi nối ý "Chúa" với "thần".

**Trường hợp 7.** Bài đăng ghép tranh vẽ với ảnh núi khói có hình dễ liên tưởng, kèm chú thích đùa. Đáp án là một tấm biển bị che chữ thành câu đùa. Các sticker cười mà mô hình gợi ý vẫn hợp, nhưng chỉ meme thực tế được tính đúng.

**Trường hợp 8.** Bài đăng hỏi chiều cao, và bình luận cha trả lời bằng một con số vô lý. Đáp án là ảnh con chó nhìn đầy nghi ngờ, mang nhãn mockery. Người trả lời đang chế giễu, còn mô hình chỉ gợi ý các sticker cười chung chung.

Nhìn chung, mô hình trúng khi đáp án là sticker phổ biến, và trượt khi câu trả lời là một câu đùa riêng cho context đó.

## Phần mở rộng: meme cùng bài gốc

Trên A, luật này nâng Hit@20 từ 0,0495 lên 0,0801, mức tăng lớn nhất trong các hướng đã thử. Trên B, số context trúng tăng từ 86 lên 88. Chênh lệch +0,010 [0,000; +0,025] chưa đủ để kết luận là tốt hơn.

Bảng: Kết quả của luật dùng meme cùng bài gốc
| Số vị trí tối đa | A | Chênh trên A | B |
|---|---|---|---|
| 0 (mô hình cuối) | 0,0495 | mốc | 86/200 |
| 1 | 0,0643 | +0,0148 [+0,0105; +0,0195] | Không chấm |
| 5 | 0,0763 | +0,0268 [+0,0193; +0,0357] | Không chấm |
| **10 (được chọn)** | **0,0801** | **+0,0306 [+0,0221; +0,0409]** | **88/200** |

Luật giúp được cả meme hiếm. Với đáp án xuất hiện 1 đến 2 lần, Hit@20 trên A tăng từ 0,0007 lên 0,0408. Đổi lại, nhóm từ 12 lần giảm nhẹ, từ 0,9633 xuống 0,9501.

Lợi ích này có điều kiện. Chỉ 54% lượt dùng của A có meme khác context dưới cùng bài gốc. Nhóm này tăng từ 0,0390 lên 0,0952, còn nhóm còn lại không thay đổi. Vì vậy, 0,0801 không phải là dự đoán cho 100 context kiểm tra, khi chưa biết bài gốc của chúng có nằm trong A hay không.

# Kết luận (Conclusion)

## Tổng kết

Dự án xây dựng một hệ thống gợi ý meme gộp ba nguồn điểm: dual-encoder được train, độ phổ biến và độ giống với các context cũ. Trên tập A, hệ thống hơn cách luôn chọn meme phổ biến nhất 0,0091 về Hit@20, và phần được train tạo ra gần hết mức tăng đó. Trên tập B, chưa thấy khác biệt rõ giữa hai cách.

Khi bài gốc đã từng xuất hiện trong dữ liệu, dùng lại các meme dưới bài đó giúp nhiều hơn mọi cải tiến mô hình đã thử.

## Hạn chế

- Tập B chỉ có 200 context và đã được chấm nhiều lần trong quá trình làm, nên không còn là tập kiểm tra hoàn toàn mới.
- Mô hình gần như không gợi ý đúng meme hiếm, và danh sách gợi ý khá giống nhau giữa các context.
- Luật cùng bài gốc chỉ có tác dụng khi bài gốc đã có trong A. Các mức số vị trí được đưa ra sau khi đã xem một lượt đo thử trên A.
- Thí nghiệm về chữ trên meme, dành chỗ và dò tham số chỉ chạy một seed. Đóng góp riêng của ảnh và chữ trong context chưa được đo.

## Hướng phát triển

- Tinh chỉnh encoder bằng LoRA (đã có code, chưa có kết quả).
- Tách sticker cảm xúc khỏi meme có nội dung riêng, vì hai loại này cần cách gợi ý khác nhau.
- Dùng nội dung câu trả lời, có ở 44% lượt dùng của A, làm tín hiệu phụ khi train.
- Dùng nhãn target, stance và function để giải thích gợi ý.

# Tài liệu tham khảo

- Khosla, P., Teterwak, P., Wang, C., Sarna, A., Tian, Y., Isola, P., Maschinot, A., Liu, C., & Krishnan, D. (2020). *Supervised contrastive learning*. arXiv. https://arxiv.org/abs/2004.11362
- Khrylchenko, K., Baikalov, V., Makeev, S., Matveev, A., & Liamaev, S. (2025). *Correcting the LogQ correction: Revisiting sampled softmax for large-scale retrieval*. arXiv. https://arxiv.org/abs/2507.09331
- Kohita, R., & Yoshioka, S. (2026). *Memes-as-replies: Can models select humorous manga panel responses?* arXiv. https://arxiv.org/abs/2602.15842
- Li, M., Zhang, Y., Long, D., Chen, K., Song, S., Bai, S., Yang, Z., Xie, P., Yang, A., Liu, D., Zhou, J., & Lin, J. (2026). *Qwen3-VL-Embedding and Qwen3-VL-Reranker: A unified framework for state-of-the-art multimodal retrieval and ranking*. arXiv. https://arxiv.org/abs/2601.04720
- Liang, B., Wang, B., Bai, Z., Lang, Q., Sun, M., Hou, K., Zhou, L., Xu, R., & Wong, K.-F. (2024). *Reply with sticker: New dataset and model for sticker retrieval*. arXiv. https://arxiv.org/abs/2403.05427
- van den Oord, A., Li, Y., & Vinyals, O. (2018). *Representation learning with contrastive predictive coding*. arXiv. https://arxiv.org/abs/1807.03748
