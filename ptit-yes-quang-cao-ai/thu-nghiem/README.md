# Thư mục làm thử (7/10/2026)

Sản phẩm **giả lập**: bình lọc dầu ăn OILCARE 1,2L. Ảnh trong `anh/` là ảnh vẽ thay cho ảnh BTC đưa; nhãn là nhãn giả để thử quy trình, không phải sản phẩm có thật.

| Thư mục | Nội dung |
|---|---|
| `binh-loc-dau/` | Đề bài mặc định (BRIEF: video 9:16 ≤20s + poster + carousel). `goi-san-xuat.md` = đầu ra BẮT ĐẦU + CHỐT; `video.json` = phần H; `out/` = kết quả script |
| `binh-loc-dau-4x5/` | Cùng nội dung, giả sử BTC yêu cầu "bài đăng nhiều ảnh cho Facebook": chỉ đổi `ratio` thành `4:5` và `outputs` thành `["carousel", "poster"]` |

**Thời gian đo được** (môi trường thử, chưa gồm thao tác tay của người):

| Bước | Thời gian |
|---|---|
| Chatbot viết BẮT ĐẦU + CHỐT (BRIEF, fact sheet, kịch bản, tiểu phẩm, JSON) | ~40 giây |
| Script dựng video 16,8s + poster + 5 slide | 32 giây |
| Script dựng lại bản carousel 4:5 | ~1 giây |
| Canvas thiết kế của Claude: 2 poster (9:16 và 4:5) | 52 giây |

**Chưa thử được ở đây:** giọng đọc thật (môi trường thử chặn mạng nên không có giọng máy; video đang dùng nhạc tạm). Khi tập, bỏ file giọng tự thu vào `giong/` rồi chạy lại.
