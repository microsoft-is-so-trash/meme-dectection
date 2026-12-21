# Báo cáo phân tích dữ liệu chính thức Context A / Context B

> Ngày lập: 21/12/2026. Nguồn: `context_A.zip` (xuất 05/12) và `context_B_reviewer_batch_139.zip` (xuất 14/12), là file chính thức từ hệ thống annotation.
> Dữ liệu không đưa lên git (`.gitignore` chặn `data/`, `*.zip`, `*.jsonl`). Báo cáo này chỉ ghi số liệu thống kê.

## 1. Cấu trúc hai gói

| | Context A | Context B (batch 139) |
|---|---|---|
| Vai trò | Tập tra cứu chung (pool A) | Query của tài khoản đã verify |
| File | `contexts.jsonl`, `media/` | `contexts.jsonl`, `targets.jsonl`, `media/` |
| Số dòng | 21.098 (`a_id` không trùng) | 200 query (`query_id` không trùng) |
| Trường | `a_id, context{root, root_images, parent, parent_images, reply}, labels, meme` | như A, thay `a_id` bằng `query_id` |
| Nhãn | `target, stance, function, context_requirement, confidence` | như A |
| Ảnh trong `media/` | 9.732 | 321 |
| Meme khác nhau được dùng | 5.903 | 200 |

`targets.jsonl` nối mỗi `query_id` với danh sách `a_ids` là các A đúng. Số A đúng của một query: ít nhất 1, trung vị 6, nhiều nhất 732. Tổng cộng 6.985.

## 2. Kiểm tra trùng tên file

| Kiểm tra | Kết quả |
|---|---|
| Tên file trùng trong A | 0 (9.732 tên / 9.732 file) |
| Tên file trùng trong B | 0 (321 / 321) |
| Tên file trùng giữa A và B | **0** |
| Trùng phần tên khi bỏ đuôi file hoặc khác hoa/thường | 0 |
| Cùng SHA-256 nhưng khác tên, trong A | 0 |
| Cùng SHA-256 nhưng khác tên, trong B | 0 |
| Ảnh có cùng SHA-256 giữa A và B | **247** (tất cả đều khác tên) |
| Đuôi file | .jpg 9.863 · .png 167 · .gif 12 · .webp 11 |

**Kết luận:** không có hai file nào trùng tên, nên gộp hai thư mục `media/` không ghi đè file nào. Tuy nhiên có 247 ảnh giống hệt nhau về nội dung nhưng mang tên khác nhau ở A và B. Vì vậy mọi bước so khớp meme (đánh giá, khử trùng top-20) phải dùng SHA-256, không dùng tên file. Điều này đúng với quy định của Đề §5.4.

## 3. Đối chiếu targets với Context A

- **0 / 6.985** `a_id` trong `targets.jsonl` có trong `context_A/contexts.jsonl`. Không tìm thấy các ID này trong bất kỳ file nào khác trên máy.
- So theo SHA-256, 161 / 200 meme của B có trong thư viện meme của A.
- Số A đúng của một query tăng theo độ phổ biến của meme đó trong A. Có thể đáp án là "các A dùng cùng meme", nhưng điều này **chưa được xác nhận**.

Hệ quả: hiện chưa chấm được B→A theo `a_id`. Cần hỏi bên quản lý hệ thống annotation vì sao ID không khớp. Có thể ID đã được sinh lại khi xuất gói 14/12, hoặc targets tham chiếu tới một pool A đầy đủ hơn.

## 4. Thống kê nhãn Context B (200 query)

| Trường | Phân bố |
|---|---|
| function | humor 128 · reaction 49 · mockery 14 · disagreement 4 · agreement 3 · unclear 1 · information 1 |
| target | entity_in_context 140 · parent_author 49 · post_author 10 · general_audience 1 |
| context_requirement | root_needed 143 · parent_needed 47 · full_thread_needed 6 · image_only 1 · **để trống 3** |
| Thiếu text | reply trống 89 · parent trống 71 |

Nhãn lệch mạnh về humor / entity_in_context / root_needed. Khi đánh giá theo nhóm nhãn cần báo cáo kèm cỡ mẫu.

## 5. Hướng triển khai tiếp theo

1. **Chấm theo meme, không chờ `a_id`.** Dùng 161 query B có meme nằm trong thư viện A (khớp bằng SHA-256) làm tập validation cho bài toán chính: context → meme, Recall@20.
2. Viết `src/adapters/context_ab.py`. Adapter chuyển dữ liệu về schema chung, khử các dòng A bị lặp do nhiều người gán nhãn, tính SHA-256, và map `targets` (khi ID khớp) sang tập SHA đúng.
3. Mở rộng `src/metrics.py` cho trường hợp nhiều đáp án đúng: Hit@20, Recall@20, MRR, kèm khoảng tin cậy bootstrap.
4. Chạy B1 popularity, B2 zero-shot và B3 kNN rồi đến dual-encoder trên 161 query, ghi kết quả thật vào `BAO_CAO_TIEN_DO.md`.
5. Chuẩn bị sẵn file dự phòng popularity top-20 và validator cho ngày thi.
