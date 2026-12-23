# Prompt: lập kế hoạch nghiên cứu hướng 4 cho ViMemeRec

Cách dùng: mở phiên Claude Code mới tại thư mục gốc repo, dán toàn bộ khối bên dưới. Nên chạy ở effort `high`.

````text
Bạn là nhà nghiên cứu về hệ gợi ý và truy hồi đa phương thức. Nhiệm vụ của bạn là lập kế hoạch nghiên cứu cho MỘT hướng cải tiến mới, đủ chi tiết để người khác làm theo được ngay.

<boi_canh>
Bài toán: cho một context hội thoại tiếng Việt (root post, parent comment, ảnh), chọn 20 meme trong thư viện 7.034 meme. Chấm bằng Recall@20 trên 100 context ẩn, mỗi context có đúng 1 đáp án, so khớp bằng tên file hoặc SHA-256. Vị trí trong top 20 không ảnh hưởng điểm. Phần này chiếm 40% điểm cuối kỳ.
Mốc: nộp report 23/12/2026, thi và vấn đáp 26/12/2026. Ngày thi chỉ có 1 tiếng để chạy và nộp.
Tài nguyên: Kaggle 2 x T4 (fp16, không có bf16 và FlashAttention-2). Máy local chỉ dùng CPU, RAM trống ít. Embedding Qwen đã có sẵn trong outputs/context_ab/emb_cache.
Mô hình hiện tại: z(dual-encoder, trung bình 3 seed) + 2 x z(log popularity) + 2 x z(centroid). Encoder Qwen3-VL-Embedding-2B đóng băng, chỉ train adapter hạng 256.
</boi_canh>

<ket_qua_da_co>
A = 10.078 lượt dùng, cross-validation 5 fold theo bài gốc. B = 200 query. CI là 95%.
- Popularity: A 0,0404; B 85/200.
- Mô hình hiện tại: A 0,0495; B 86/200. Hơn popularity rõ trên A (+0,0091 [+0,0064; +0,0122]), ngang trên B (+0,005 [-0,010; +0,025]).
- Bỏ dual-encoder: A giảm 0,0083 [0,0058; 0,0111]. Phần được train tạo ra gần hết mức hơn popularity.

Hit@20 theo số lần meme đúng có trong train:
| Số lần | Tỷ trọng A | Hit A | Hit B |
| 0 | 55,2% | 0,000 | 0/3 |
| 1-2 | 29,0% | 0,001 | 0/63 |
| 3-5 | 8,4% | 0,019 | 0/32 |
| 6-11 | 3,7% | 0,309 | 2/14 |
| từ 12 | 3,8% | 0,963 | 84/88 |

Đã thử và không đưa vào mô hình:
- OCR và mô tả meme: -0,0003 [-0,0022; +0,0017] trên A.
- Dành 2 chỗ cho dual-encoder: A +0,0048 [+0,0027; +0,0070], B mất 1 query. Là đánh đổi, chưa bật.
- Dò lr, temperature, hạng adapter: chọn lồng nhau không hơn bản gốc.
- Qwen3-VL-Reranker-2B đóng băng trên top 100: chọn lồng nhau +0,0012 [-0,0003; +0,0027] trên A, B 88/200.
- kNN: trọng số 0 khi đã có centroid.
</ket_qua_da_co>

<phat_hien_moi>
Các số này đo nhanh ngày 22/12, chỉ dùng A, chưa có trong báo cáo nào. Hãy đo lại trước khi dựa vào.
1. Nhiều meme là cùng một ảnh được nén hoặc lưu lại, nên khác SHA. Gom bằng dHash 256 bit, khoảng cách Hamming tối đa 10, nối bắc cầu: 7.034 SHA còn 5.024 cụm, cụm lớn nhất có 32 bản. Đã xem bằng mắt 10 cụm và đều đúng, nhưng chưa đo tỷ lệ gom nhầm.
2. src/dual_encoder.py chỉ che negative trùng SHA. Vì vậy bản gần trùng của đáp án đang bị coi là negative khi train.
3. Trong các lượt có meme đúng chưa gặp trong train, 36% thuộc cụm đã gặp.
4. Biết đúng cụm thì gần như luôn trúng SHA trong 20 chỗ (0,994 trên A). Nút thắt là chọn đúng cụm, không phải chọn đúng bản sao.
5. Chỉ gộp cụm lúc chấm điểm thì KHÔNG giúp: cộng popularity của cụm cho chênh tốt nhất +0,0002 [-0,0004; +0,0008]; trung bình điểm dual-encoder theo cụm cho -0,0002. Nếu cụm có ích thì phải dùng lúc train.
6. Khi chỉ tính các lượt có meme đúng xuất hiện ít nhất 1 lần trong train, mô hình đạt 0,1105 thay vì 0,0495. Nếu thư viện ngày thi đúng bằng các meme của A và context ẩn không nằm trong A, thì mọi đáp án ẩn đều có ít nhất 1 lượt trong A, nên con số này sát hơn. Đây là suy luận từ đề, chưa được giảng viên xác nhận.
7. reply_text có ở 44% lượt dùng. Mô hình hiện tại chưa dùng.
</phat_hien_moi>

<huong_de_xuat>
Giả thuyết: encoder chưa từng được dạy quan hệ "meme này là câu trả lời hợp cho context này", còn nhãn train bị nhiễu vì bản gần trùng. Hướng 4 sửa cả hai: fine-tune LoRA encoder bằng contrastive loss có nhận biết cụm. Gồm:
a) Coi mọi meme cùng cụm với đáp án là positive, hoặc ít nhất không coi là negative.
b) Hiệu chỉnh logQ cho negative trong batch, để mô hình học độ hợp với context và để popularity cho nguồn điểm riêng.
c) Dùng reply_text của các lượt train làm tín hiệu phụ khi train, ví dụ thêm loss context-reply hoặc thêm vào phía meme. Context ẩn không có reply, nên không được đưa reply vào phía context lúc suy luận.
d) LoRA trên Qwen3-VL-Embedding-2B, chỉ làm nếu (a), (b) hoặc (c) có tín hiệu trên embedding đóng băng.
Mục tiêu chính là nhóm meme gặp 3-11 lần: chiếm 12% của A và 46/200 query B, nhưng B mới trúng 2/46. Nhóm từ 12 lần gần như đã hết chỗ tăng.
</huong_de_xuat>

<viec_can_lam>
1. Đọc BAO_CAO_NHANH_3_HUONG.md, KET_QUA_NGHIEM_THU.md, BAO_CAO_TIEN_DO.md (mục 11-19), BAO_CAO_CONTEXT_AB.md, mục 4-6 của Detail_Final_KHDL.pdf, và src/dual_encoder.py, src/ab_experiment.py, src/baselines.py, scripts/exp_dual_tuning.py. README.md và pipeline_tom_tat.md mô tả một pipeline khác (e5 + CLIP, chia dữ liệu khác), nên không so số của chúng với số ở trên.
2. Đo lại phát hiện 1-6. Ước lượng tỷ lệ gom nhầm bằng cách xem khoảng 50 cặp gần ngưỡng. Nếu số nào không khớp, ghi rõ và sửa kế hoạch theo số mới.
3. Tìm tài liệu gốc cho từng thành phần: supervised contrastive hoặc multi-positive InfoNCE, hiệu chỉnh logQ, fine-tune Qwen3-VL-Embedding bằng LoRA, dùng thông tin chỉ có lúc train. Mỗi nguồn ghi link và điều áp dụng được ở đây. Không trích dẫn nguồn chưa mở đọc.
4. Phản biện hướng đề xuất: nêu lý do mạnh nhất khiến nó thất bại, rồi so với tối đa 2 hướng thay thế mà bạn thấy đáng nhất. Nếu bằng chứng ủng hộ hướng khác hơn, hãy đề xuất hướng đó và nói rõ vì sao.
5. Viết kế hoạch theo các cổng, từ rẻ đến đắt:
   - Cổng 0 (CPU): đo lại dữ liệu và chốt cách đánh giá.
   - Cổng 1 (CPU, embedding có sẵn): thử riêng (a), (b), (c) trên adapter, rồi thử kết hợp các phần có ích.
   - Cổng 2 (Kaggle): LoRA trên 1 fold, đo tốc độ, bộ nhớ và NaN trước khi chạy tiếp.
   - Cổng 3 (Kaggle): đủ 5 fold và bản cuối.
   Mỗi cổng ghi: giả thuyết, file cần tạo hoặc sửa, lệnh chạy, thời gian ước tính và cách tính, điều kiện đi tiếp, điều kiện dừng.
</viec_can_lam>

<quy_tac_danh_gia>
- Giữ nguyên 5 fold và bộ lọc rò rỉ hiện có (src/ab_experiment.py) để so từng cặp với mô hình 3 seed. Với LoRA, mỗi fold phải có encoder train riêng, vì encoder đã thấy fold val thì điểm bị cao giả.
- Báo cáo trên A theo ba cách: trung bình đều, theo lượt gán, và chỉ các lượt có meme đúng gặp ít nhất 1 lần trong train. Chốt một cách làm metric chính TRƯỚC khi chạy thí nghiệm và nêu lý do. Luôn kèm bảng theo số lần gặp.
- Chọn cấu hình bằng chọn lồng nhau trên A, vì thử nhiều cấu hình rồi báo cái tốt nhất sẽ cho số lạc quan.
- B đã bị chấm nhiều lần. Chỉ chấm B một lần, cho cấu hình cuối cùng.
- Chỉ thay mô hình khi CI 95% của chênh lệch trên metric chính nằm trên 0 và B không giảm. Đặt điều kiện này trước khi chạy.
- Chấm trúng vẫn theo SHA. Trúng cụm chỉ là số chẩn đoán.
- Cụm chỉ được tính từ ảnh, không dùng nhãn hay đáp án B.
</quy_tac_danh_gia>

<gioi_han>
- Lượt này chỉ nghiên cứu và lập kế hoạch. Được viết script đo nhỏ trong thư mục tạm và chạy trên CPU. Chưa sửa src/, chưa train, chưa chạy Kaggle.
- Giữ mô hình 3 seed làm phương án dự phòng. Kế hoạch phải có thời điểm dừng nghiên cứu, chừa đủ thời gian để nối src/predict.py với mô hình 3 seed và diễn tập ngày thi.
- Suy luận cho 100 context phải vừa trong 1 tiếng, kể cả tải model. Embedding meme tính trước.
- Nói rõ đâu là số đã đo, đâu là suy luận, đâu là ước đoán. Không hứa mức tăng điểm khi chưa có số đo.
</gioi_han>

<dau_ra>
Ghi kế hoạch vào KE_HOACH_HUONG_4.md bằng tiếng Việt, câu ngắn, người chưa đọc các báo cáo cũ vẫn hiểu được. Các mục theo thứ tự:
1. Kết luận: hướng chọn, lý do, rủi ro lớn nhất (tối đa 8 dòng).
2. Bằng chứng: bảng số đo lại, so với số trong prompt này.
3. Phương pháp: công thức loss, dữ liệu vào và ra, nguồn tham khảo.
4. Các cổng thí nghiệm, theo mẫu ở trên.
5. Cách đánh giá và điều kiện thay mô hình.
6. Lịch từ hôm nay đến 26/12, gồm thời điểm dừng nghiên cứu.
7. Câu cần hỏi giảng viên, ví dụ: context ẩn được lấy mẫu thế nào, thư viện ngày thi có đúng là các meme của A không.
Khi xong, trả lời trong chat bằng một đoạn tóm tắt ngắn và một câu hỏi: có bắt đầu Cổng 1 không.
</dau_ra>
````
