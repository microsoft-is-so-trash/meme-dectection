# Prompt: dựng khung báo cáo cuối kỳ ViMemeRec (markdown)

Cách dùng: mở phiên Claude Code mới tại thư mục gốc repo, dán toàn bộ khối bên dưới. Effort `medium` là đủ.

````text
Bạn là người biên tập báo cáo khoa học cho môn Khoa học dữ liệu. Hãy dựng KHUNG báo cáo cuối kỳ của dự án ViMemeRec thành một file markdown: report/KHUNG_BAO_CAO.md.

Khung này để tôi duyệt bố cục và luận điểm trước khi viết thành văn, rồi mới chuyển sang LaTeX. Vì vậy cần đúng ý, đúng số và chỉ rõ chỗ còn thiếu, chưa cần câu chữ hoàn chỉnh.

<boi_canh>
Bài toán: cho context hội thoại tiếng Việt (root post, parent comment, ảnh), chọn 20 meme từ thư viện 7.034 meme. Chấm bằng Recall@20 trên 100 context ẩn, mỗi context có đúng 1 đáp án.
Người đọc: giảng viên môn học, đã biết đề nhưng chưa biết tôi làm gì. Báo cáo cũng là cơ sở để vấn đáp.
Mô hình trong báo cáo: z(dual-encoder, trung bình 3 seed) + 2 x z(popularity) + 2 x z(centroid). Encoder Qwen3-VL-Embedding-2B đóng băng, chỉ train adapter. Đây cũng là mô hình sẽ đem đi thi.
Tập A: 10.078 lượt dùng sau khi lọc rò rỉ, cross-validation 5 fold theo bài gốc. Tập B: 200 query.
</boi_canh>

<nguon>
Đọc các file sau trước khi viết. Khi hai nguồn lệch nhau, ưu tiên file đứng trước và ghi chỗ lệch vào phần cuối của khung.
1. outputs/context_ab/**/*.md: bảng kết quả gốc do script sinh ra.
2. BAO_CAO_TIEN_DO.md, mục 12-19: nhật ký thí nghiệm, gồm kết quả reranker ở mục 18.
3. BAO_CAO_NHANH_3_HUONG.md: kết luận về 3 hướng cải tiến.
4. KET_QUA_NGHIEM_THU.md: số liệu đã xếp theo từng phần báo cáo. File này viết trước khi reranker chạy xong, nên câu "đang chờ chạy" đã lỗi thời.
5. BAO_CAO_CONTEXT_AB.md: phân tích dữ liệu.
6. configs/context_ab.yaml, src/dual_encoder.py, src/baselines.py, src/rank.py, src/ab_experiment.py: để mô tả phương pháp theo đúng code.
7. Detail_Final_KHDL.pdf, mục 4, 6 và 8 (dùng pdftotext): yêu cầu của đề.
8. tong_hop/main.tex: chỉ dùng phần kiến thức nền và hai bài liên quan (Memes-as-Replies, Reply with Sticker). Mục phương pháp ở đó là kế hoạch cũ, có kNN và OCR.
9. annotation_task143_kiem_tra_cuoi.xlsx: thống kê 200 cặp ViMemeShift. Đây là bản chụp lúc gần như chưa cặp nào được xác nhận, nên mọi số lấy từ đây phải kèm nhãn [CẦN XÁC NHẬN].

Không lấy số hay kiến trúc từ README.md và pipeline_tom_tat.md, vì hai file đó mô tả pipeline khác hoặc kế hoạch cũ. Không dùng số từ dữ liệu giả hay encoder hashing (outputs/fake, outputs/context_ab_cpu).
</nguon>

<cau_truc>
Đầu file: tên đề tài, chỗ trống cho họ tên, mã sinh viên, lớp, giảng viên; rồi "Thông điệp chính" gồm 3-4 câu tóm tắt cả báo cáo.

Sau đó là đúng 6 phần theo đề, giữ tên tiếng Anh kèm tên tiếng Việt:
1. Introduction: bối cảnh, phát biểu bài toán, thách thức, bài liên quan, đóng góp của dự án.
2. Dataset Understanding: cấu trúc dữ liệu, quan sát từ gán nhãn ViMemeShift, phân bố đuôi dài, khác biệt giữa A và B, gộp lượt dùng, lọc rò rỉ.
3. Proposed Method: tổng quan pipeline, biểu diễn context và meme, dual-encoder và loss, popularity và centroid, hàm xếp hạng, loại ảnh trùng, bảng nguồn model (tên, link, giấy phép, đóng băng hay train).
4. Experimental Setup: chia dữ liệu, metric, 4 baseline, tham số, cách chọn trọng số, khoảng tin cậy, môi trường chạy.
5. Results and Analysis: so sánh baseline, ablation từng nguồn điểm, các cải tiến đã thử (chữ trên meme, dành chỗ, seed và tham số, reranker), kết quả theo độ phổ biến, phân tích lỗi.
6. Conclusion: tổng kết, hạn chế, hướng phát triển.

Cuối file, thêm hai mục phục vụ việc viết, không thuộc báo cáo:
- "Việc còn thiếu": bảng gồm việc, thuộc phần nào, có bắt buộc theo đề không, làm bằng cách nào.
- "Chỗ lệch giữa các nguồn": để trống nếu không có.
</cau_truc>

<mau_moi_muc>
Áp dụng mẫu này cho MỌI mục con (1.1, 1.2, ...), không chỉ mục đầu. Bỏ dòng "Bảng/hình" nếu mục đó không cần.

### 5.1 So sánh với baseline
**Luận điểm:** Mô hình hơn popularity rõ trên A nhưng chỉ ngang trên B.
**Ý cần viết:**
- Trên A: 0,0495 so với 0,0404, chênh +0,0091 [+0,0064; +0,0122].
- Trên B: 86/200 so với 85/200, khoảng tin cậy của chênh lệch chứa 0.
**Bảng/hình:** Bảng 3, Hit@20 của các phương pháp trên A và B.
**Nguồn:** outputs/context_ab/exp_dual/final_eval.md
**Trạng thái:** đủ dữ liệu
</mau_moi_muc>

<quy_tac_noi_dung>
- Mỗi con số phải tìm thấy trong file ghi ở dòng "Nguồn". Số nào chưa có thì ghi [CẦN BỔ SUNG: cần gì], vì báo cáo sẽ bị hỏi lại khi vấn đáp.
- Luôn báo cáo cả A và B. Khi nói phương pháp này hơn phương pháp kia, kèm khoảng tin cậy 95% của chênh lệch. Nếu khoảng đó chứa 0 thì viết "chưa thấy khác biệt rõ".
- Nêu thẳng các kết quả không cải thiện và các hạn chế: B đã được chấm nhiều lần, B chỉ có 200 query, mô hình gần như không gợi ý được meme hiếm.
- Tách điều đã đo với cách giải thích. Cách giải thích chưa kiểm chứng thì ghi "có thể do".
- Phân tích lỗi: chỉ lập sẵn khung 8 ca (3 đúng, 5 sai), mỗi ca gồm context tóm tắt, đáp án, gợi ý của mô hình, lý do. Để [CẦN BỔ SUNG] vì chưa chọn ca nào.
- Bài liên quan: chỉ ghi điều có trong tong_hop/main.tex. Không thêm tài liệu tham khảo từ trí nhớ.
- Không chép nguyên văn bài đăng hay tên người dùng trong dữ liệu.
</quy_tac_noi_dung>

<dinh_dang>
- Markdown thuần: tiêu đề, gạch đầu dòng, bảng đơn giản. Không dùng HTML, cú pháp LaTeX, ảnh nhúng hay emoji.
- Công thức viết bằng chữ trong khối code, ví dụ: score = z(dual) + 2*z(pop) + 2*z(centroid).
- Hình chưa có thì ghi một dòng: [HÌNH 1: sơ đồ pipeline, từ context tới top 20].
- Các bảng kết quả chính ở phần 5 thì điền số luôn. Đánh số bảng và hình liên tục.
- Tiếng Việt, câu ngắn, dễ hiểu. Giải thích thuật ngữ ở lần dùng đầu. Số thập phân dùng dấu phẩy.
- Mỗi mục con có 2-5 ý. Cả file khoảng 1.800-2.500 từ, không tính bảng.
</dinh_dang>

<pham_vi>
Chỉ tạo report/KHUNG_BAO_CAO.md. Không sửa code hay tài liệu có sẵn, không chạy thí nghiệm, không tạo file LaTeX, Word hay PDF. Nếu gặp chỗ chưa rõ, ghi vào "Việc còn thiếu" rồi làm tiếp, không dừng lại hỏi.
</pham_vi>

Khi xong, trả lời trong chat bằng 5-8 dòng: bố cục đã dựng, phần nào đủ dữ liệu, phần nào còn thiếu, và những quyết định cần tôi duyệt trước khi viết thành văn.
````
