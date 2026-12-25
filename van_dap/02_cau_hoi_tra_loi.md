# Câu hỏi vấn đáp và gợi ý trả lời

Che phần trả lời, tự nói thành tiếng, rồi mới so. Câu có dấu ★ là câu dễ bị hỏi xoáy. Trả lời theo thứ tự: **kết luận, lý do, con số**.

## A. Bài toán và dữ liệu

**1. Bài toán của em là gì?**
Cho bài gốc, bình luận cha và ảnh đi kèm, hệ thống gợi ý 20 meme để trả lời. Chấm bằng Recall@20: đúng nếu meme người thật đã dùng nằm trong 20 gợi ý.

**2. Vì sao Recall@20 bằng Hit@20?**
Recall là số đáp án tìm được chia cho tổng số đáp án. Mỗi context chỉ có một đáp án, nên kết quả chỉ có thể là 0 hoặc 1, đúng bằng Hit.

**3. Hệ của em thuộc loại recommender nào?**
Hệ lai. Dual-encoder so nội dung context với ảnh meme, thuộc loại dựa trên nội dung. Popularity và centroid dùng lịch sử sử dụng. Không có lịch sử theo từng người dùng, nên em không dùng matrix factorization kiểu người dùng × món hàng.

**4. Dữ liệu có gì khó?**
Đuôi dài: 73,2% trong 7.034 meme chỉ được dùng một lần. Ngoài ra một context có thể hợp nhiều meme, nhưng chỉ một meme được tính đúng.

**5. Rò rỉ dữ liệu ở đâu, em xử lý thế nào?**
140/200 context của B trùng y hệt context trong A. Em bỏ mọi lượt của A có cùng bài gốc với B, tổng cộng 999 lượt. Khi chuyển từ lọc context trùng sang lọc cả bài gốc, kNN trên B giảm từ 0,135 xuống 0,090, chứng tỏ chỉ lọc context trùng là chưa đủ.

**6. Vì sao dùng SHA-256? Có nhược điểm gì?**
Để hai file giống hệt nhau nhưng khác tên được tính là một meme, và 20 gợi ý không trùng ảnh. Nhược điểm: ảnh bị nén lại sẽ có mã khác, nên vẫn còn bản gần trùng. Em đã thử coi các bản này là mẫu đúng khi train, nhưng chỉ tăng 0,0002, khoảng tin cậy chứa 0.

**7. ★ Sao popularity được 0,425 trên B mà chỉ 0,040 trên A?**
Vì đáp án của B nghiêng về meme phổ biến: 44% là meme dùng từ 12 lần, còn ở A chỉ 3,8%. Khi tính A theo số lượt gán nhãn, popularity lên 0,351, gần với B. Em chưa biết 100 context ẩn giống bên nào, nên báo cáo cả hai.

## B. Gán nhãn

**8. Em gán nhãn những gì?**
200 cặp ViMemeShift. Mỗi cặp là một meme dùng trong hai context. Với mỗi context, nhãn gồm đối tượng, thái độ và chức năng. 104/200 cặp có ít nhất một thay đổi: đối tượng 78, chức năng 44, thái độ 19.

**9. Việc gán nhãn cho em thấy điều gì?**
Ảnh không đủ để biết nghĩa. Ví dụ cặp 9: cùng ảnh mèo cười, ở A là chế giễu người khoe ảnh đẹp trai, ở B là cười theo bài đăng con gà. Vì vậy mô hình phải đọc context.

**10. ★ Ở cặp 115, em thấy ngạc nhiên và tò mò, sao nhãn lại là chế giễu và ủng hộ?**
Đây là câu của riêng em, hãy mở lại cặp đó và chuẩn bị ý của mình. Dữ kiện để dựa vào: hệ thống nhãn không có mục "ngạc nhiên"; ở A lời đáp là "Thk dị giáo"; ở B ảnh gốc có lời rủ "hãy cùng tôi giết quỷ". Nếu thấy nhãn đã nộp chưa đúng, cứ nói thẳng là em muốn sửa và vì sao.

**11. ★ Em có dùng AI khi làm không?**
Trả lời đúng sự thật. Theo ghi chép của dự án: AI soạn nhãn nháp cho hầu hết các cặp, hỗ trợ viết code và viết báo cáo. Nói tiếp phần em tự làm: những cặp em đã kiểm tra và sửa, những quyết định em đã chọn, và chứng minh em giải thích được code.

## C. Kiến trúc

**12. Vì sao chọn Qwen3-VL-Embedding-2B?**
Nó đưa cả chữ và ảnh vào cùng một không gian vector, có hỗ trợ tiếng Việt, giấy phép Apache-2.0, và chạy vừa GPU T4 ở fp16. Nói rõ: em không so sánh với encoder khác.

**13. Vì sao đóng băng encoder?**
Em chỉ có khoảng 10.000 lượt dùng, trong khi mô hình có khoảng 2 tỷ tham số. Train toàn bộ dễ học vẹt và tốn GPU. Đóng băng còn cho phép lưu sẵn vector, nên mỗi thí nghiệm chạy được trên CPU.

**14. Adapter hoạt động thế nào? Sao B khởi tạo bằng 0?**
f(x) = normalize(x + B A x). A nén 2.048 xuống 256 chiều, B đưa trở lại. B bằng 0 thì ban đầu f(x) = x, tức bắt đầu đúng bằng encoder gốc và chỉ học phần sửa.

**15. ★ B bằng 0 thì gradient có bằng 0 không, làm sao học?**
Không. Gradient của B phụ thuộc A x, mà A khởi tạo ngẫu nhiên nên khác 0. Bước đầu tiên B thay đổi, còn A chưa có gradient. Từ bước sau, B khác 0 nên cả hai cùng học.

**16. Adapter này có phải LoRA không?**
Cùng ý tưởng hạng thấp, nhưng khác vị trí. LoRA chèn vào các lớp bên trong mô hình lớn. Adapter của em chỉ biến đổi vector đầu ra, nên không cần chạy lại encoder khi train.

**17. Vì sao cần hai adapter riêng?**
Context và meme đóng hai vai khác nhau: một bên là câu hỏi, một bên là câu trả lời. Hai adapter cho phép hiệu chỉnh khác nhau. Em chưa đo bản dùng chung một adapter.

## D. Train

**18. Giải thích InfoNCE bằng lời.**
Với một context, mô hình phải chọn đúng meme của nó giữa nhiều meme khác. Loss nhỏ khi meme đúng có điểm cao hơn hẳn các meme sai.

**19. Mẫu sai lấy từ đâu?**
Từ meme của 511 cặp khác trong batch và 64 meme ngẫu nhiên. Meme trong batch nghiêng về meme phổ biến, nên thêm meme ngẫu nhiên để mô hình gặp cả meme hiếm.

**20. Mẫu sai giả là gì?**
Hai context trong batch có thể cùng dùng một meme. Nếu không xử lý, mô hình bị bắt đẩy xa chính đáp án. Em che các cột có cùng mã SHA bằng −∞.

**21. Temperature có tác dụng gì?**
Chia điểm cho τ trước softmax. τ nhỏ làm chênh lệch rõ hơn. Em bắt đầu ở 0,05 và cho mô hình học tiếp. Khi thử 0,02, điểm gộp giảm 0,0059 trên A, vì dual-encoder không học được gì hơn encoder gốc.

**22. Vì sao chỉ 5 epoch?**
Vì 14/15 lượt dừng sớm chọn epoch 4 đến 6. Train lâu hơn thì học vẹt: từ epoch 5 đến 15, Hit@20 trên dữ liệu train tăng từ 0,098 lên 0,721, còn trên dữ liệu mới giảm từ 0,031 xuống 0,019.

**23. ★ 4 epoch tốt hơn, sao em vẫn dùng 5?**
Mức hơn là +0,0017 [+0,0002; +0,0032], tương đương 0,17 context trên 100. Đường điểm theo epoch lên xuống không đều, nên một phần có thể là may rủi. Bản cuối cũng train trên nhiều dữ liệu hơn mỗi fold, nên số epoch tốt nhất chưa chắc giữ nguyên.

**24. Vì sao dùng 3 seed nếu điểm không tăng rõ?**
Trên A chỉ +0,0003, khoảng tin cậy chứa 0. Em dùng để kết quả bớt phụ thuộc vào một lần khởi tạo.

## E. Xếp hạng

**25. Vì sao phải chuẩn hoá z?**
Cosine nằm trong khoảng −1 đến 1, còn log số lượt lên tới 3,91. Cộng thẳng thì popularity lấn át. Chuẩn hoá theo từng context đưa các nguồn về cùng thang.

**26. Popularity giống nhau với mọi context, vậy nó giúp gì?**
Nó là thông tin nền: meme nào có khả năng được dùng cao. Bỏ nó đi, B giảm từ 0,430 xuống 0,100.

**27. ★ Trọng số 2 và 2 lấy ở đâu? Có nhìn B khi chọn không?**
Chọn bằng lưới trên A với CV 5 fold. Em chọn theo hai cách tính trung bình: đều thì ra (1, 2), theo số lượt gán nhãn thì ra (2, 2). Cả hai đều đã được chấm trên B, được 0,415 và 0,430, và bản cuối dùng (2, 2). Vì vậy con số trên B có thể hơi lạc quan. Em coi B là tập tham khảo, không phải tập kiểm tra hoàn toàn mới.

**28. Vì sao bỏ kNN?**
Khi dò trọng số trên A, kNN nhận trọng số 0 ở cả hai cách chọn, tức không thêm được gì khi đã có centroid.

**29. Centroid gần như không giúp, sao còn giữ?**
Bỏ centroid làm A giảm 0,0008 [−0,0015; −0,0002]: nhỏ nhưng khoảng tin cậy không chứa 0. Nó không cần train và gần như không tốn thời gian.

## F. Kết quả và đánh giá

**30. ★ Mô hình phức tạp mà trên B chỉ hơn popularity 1 câu. Vậy có ích gì?**
Trên B, em chưa kết luận được là tốt hơn. Trên A thì hơn rõ: +0,0091 [+0,0064; +0,0122], khoảng 23%, và gần hết phần tăng đến từ dual-encoder. B nghiêng về meme phổ biến nên popularity đã rất mạnh. Nghiên cứu của Kohita và Yoshioka (2026) cũng thấy popularity rất khó vượt.

**31. ★ Điểm trên A chỉ 0,05, có phải quá thấp?**
Thấp, nhưng mốc ngẫu nhiên là 0,0028, tức mô hình cao hơn khoảng 17 lần. Phần lớn đáp án ở A là meme rất hiếm, nhiều meme chưa xuất hiện trong phần train.

**32. Khoảng tin cậy bootstrap tính thế nào?**
Lấy mẫu có hoàn lại 10.000 lần, mỗi lần tính lại điểm, rồi lấy phân vị 2,5% và 97,5%. Trên A lấy mẫu theo bài gốc, vì các lượt cùng bài không độc lập.

**33. Vì sao so sánh từng cặp?**
Hai mô hình chạy trên cùng context, nên độ khó của context ảnh hưởng cả hai như nhau. Lấy hiệu trên từng context loại bớt phần dao động đó.

**34. Chọn lồng nhau là gì?**
Chọn cấu hình trên 4 fold, chấm trên fold thứ 5, lặp lại cho đủ. Nếu chọn và chấm trên cùng dữ liệu, con số sẽ đẹp giả vì đã thử nhiều lần.

**35. ★ Reranker hơn cả trên A lẫn B, sao không dùng?**
Trên B thêm 2 câu. Trên A, tính đúng cách là +0,0012 [−0,0003; +0,0027], chứa 0. Trước khi chạy em đã đặt điều kiện là khoảng tin cậy trên A phải nằm trên 0, nên em giữ đúng điều kiện. Reranker cũng xếp đáp án ở hạng trung vị 36, còn mô hình hiện tại là 20.

**36. Dự đoán điểm thi bao nhiêu?**
Em không biết đề giống A hay B. Nếu giống B thì khoảng 43%. Chỉ riêng việc đề có 100 context đã tạo dao động khoảng ±10 điểm phần trăm. Nếu giống A thì thấp hơn nhiều, khoảng 5%.

## G. Phân tích lỗi

**37. Mô hình sai ở đâu?**
Ở meme hiếm. Đáp án dùng từ 12 lần thì trúng 95,5% trên B, còn đáp án dùng 0 đến 5 lần thì trúng 0/98.

**38. Vì sao meme hiếm khó đến vậy?**
Popularity và centroid đều kéo nó xuống. Trường hợp 4: dual-encoder xếp đáp án hạng 60, nhưng meme chỉ dùng một lần nên hạng cuối là 1.127.

**39. ★ Mô hình có thật sự đọc context không?**
Có nhưng ít. Với 200 context của B, mô hình chỉ gợi ý 69 meme khác nhau, trong đó 10 meme có mặt ở ít nhất 90% context. Đây là hạn chế em đã ghi trong báo cáo.

**40. Sao không cho meme hiếm thêm chỗ?**
Em đã thử dành 2 trong 20 vị trí cho dual-encoder: A tăng 0,0048, nhưng B mất một context. Đây là đánh đổi giữa meme hiếm và meme phổ biến, nên bản cuối không dùng.

## H. Luật cùng bài gốc

**41. ★ Luật này có phải gian lận không?**
Nó chỉ dùng tập A đã được phát. Em loại các lượt có context trùng y hệt, vì đó là tra lại đáp án. Tuy vậy luật chỉ có ích khi bài gốc của đề có trong A, nên em báo cáo tách riêng và hỏi thầy trước khi dùng.

**42. Vì sao luật đơn giản này hơn mọi cải tiến mô hình?**
Người bình luận dưới cùng một bài hay dùng lại meme của nhau, kể cả meme hiếm. Trên A, điểm tăng từ 0,0495 lên 0,0801. Chỉ 54% lượt dùng của A có ứng viên như vậy.

## I. Nếu có thêm thời gian

**43. Em sẽ làm gì tiếp?**
Chạy xong LoRA để encoder hiểu kiểu dùng meme tiếng Việt. Tách sticker cảm xúc khỏi meme có nội dung riêng. Đo riêng đóng góp của ảnh và chữ trong context.

**44. Đưa vào thực tế cần thêm gì?**
Lọc nội dung rác và nhạy cảm (thư viện có cả ảnh quảng cáo), cập nhật độ phổ biến theo thời gian, và đo bằng lượt người dùng chọn thật.

## J. Kiến trúc Qwen, loss, gộp điểm và đa mục tiêu

**45. ★ Ảnh đi vào Qwen như thế nào?**
Ảnh được cắt thành ô 16 × 16 pixel, qua 24 lớp vision encoder. Merger gộp mỗi 2 × 2 ô thành một token 2.048 chiều. Token ảnh nằm chung chuỗi với token chữ và đi qua 28 lớp Qwen3. Một ảnh tối đa 392 token.

**46. Vì sao lấy token cuối làm vector đại diện?**
Trong Qwen3, mỗi token chỉ nhìn được các token đứng trước. Chỉ token cuối đã đọc hết câu hướng dẫn, ảnh và chữ.

**47. ★ Em có prompt cho Qwen như chatbot không?**
Không. Prompt của em là một câu hướng dẫn cố định, và Qwen trả về vector chứ không sinh chữ. Có hai câu: một cho context, một cho meme.

**48. ★ Trong hình không gian embedding, cái gì kéo và cái gì đẩy?**
Gradient của InfoNCE. Đạo hàm theo điểm của meme đúng là (p − 1)/τ, luôn âm, nên điểm tăng, tức là kéo lại. Với meme sai là p/τ, luôn dương, nên điểm giảm, tức là đẩy ra. Meme sai càng dễ nhầm thì bị đẩy càng mạnh.

**49. ★ Qwen đóng băng thì các chấm trong hình di chuyển kiểu gì?**
Vector gốc từ Qwen đứng yên. Chấm trong hình là vector sau adapter, và train làm thay đổi adapter. Ví dụ ở trường hợp 1, meme đúng từ hạng 4.371 lên hạng 4 sau khi train.

**50. Các mẫu sai có thật sự là sai không?**
Chưa chắc. Dữ liệu chỉ ghi meme đã được dùng, không ghi meme nào không hợp. Em che được meme trùng SHA, nhưng một meme khác cũng hợp với context vẫn bị coi là sai.

**51. ★ Loss cải tiến của em là gì? Có tốt hơn không?**
Em cộng thêm ba cross-entropy để đoán function, stance và target. Bản tốt nhất tăng 0,0008 [−0,0004; +0,0019], khoảng tin cậy chứa 0, nên em không dùng trong mô hình cuối.

**52. ★ Vì sao thêm nhãn mà không giúp?**
Nhãn có giá trị: biết trước function thật thì Hit@20 của popularity tăng 0,0106. Nhưng vector context chỉ đoán được function với F1 là 0,165. Encoder đóng băng nên loss phụ không thêm được thông tin này.

**53. Lúc dự đoán không có nhãn thì các loss kia làm gì?**
Không làm gì. Chúng chỉ tác động tới adapter khi train. Ba bộ phân loại được bỏ đi, đầu ra vẫn là 20 meme.

**54. ★ Tối ưu Pareto là gì? Em dùng ở đâu?**
Một phương án nằm trên đường Pareto nếu không phương án nào khác trội hơn nó. Em dùng ở hai chỗ. Khi chọn mô hình, để thấy sự đánh đổi giữa meme phổ biến và meme hiếm. Khi train, em thử MGDA nhưng kết quả kém hơn.

**55. ★ Vì sao MGDA kém hơn?**
MGDA coi mọi loss ngang nhau và cho loss có gradient lớn trọng số nhỏ. InfoNCE chỉ còn khoảng 5% tổng trọng số ở epoch 5, nên Hit@20 giảm 0,0023 [−0,0044; −0,0003]. Khi chuẩn hoá loss thì kết quả ngang mốc.

**56. Nếu phát triển tiếp phần đa mục tiêu, em làm gì trước?**
Quét trọng số gộp và số chỗ dành riêng để vẽ đường Pareto trên A, vì không cần train lại. Sau đó mới thử loss function và stance cùng LoRA, khi encoder được train.

**57. ★ Giải thích hàm gộp điểm của em.**
Mỗi context có ba điểm cho từng meme: dual, popularity và centroid. Em chuẩn hoá z từng nguồn theo context để đưa về cùng thang, rồi cộng với trọng số 1, 2, 2 và lấy 20 meme cao nhất. Trọng số được chọn bằng lưới 112 bộ trên A.

**58. ★ Popularity và centroid cùng trọng số 2, vậy chúng quan trọng như nhau à?**
Không. Bỏ popularity thì A giảm 0,0240, còn bỏ centroid chỉ giảm 0,0008. Phần lớn meme chỉ dùng một lần, nên meme phổ biến có z rất cao: dùng 44 lần thì z là 8,21, dùng một lần thì z là −0,30.

**59. ★ Mục tiêu của hàm loss trong dự án là gì?**
Làm cho context gần với meme đúng hơn các meme khác trong không gian vector. Nhờ vậy, khi có context mới, meme hợp có điểm dual cao hơn. Loss chỉ sửa hai adapter và τ, không sửa Qwen và không chọn trọng số gộp.

**60. ★ Sao không train trực tiếp bằng Recall@20?**
Recall@20 chỉ có trúng hoặc trượt. Thay đổi nhỏ trong điểm số thường không làm nó đổi, nên không có gradient để train. Em dùng InfoNCE làm mục tiêu thay thế, rồi vẫn đánh giá bằng Recall@20 trên dữ liệu chưa train.

## Tự luyện

Lượt 1: trả lời hết các câu ★. Lượt 2: mở code và chỉ vào từng dòng của `ResidualAdapter`, `info_nce_loss`, `fuse`. Lượt 3: nhờ một người hỏi ngẫu nhiên 10 câu, mỗi câu trả lời dưới 1 phút.
