# Báo cáo phân tích dữ liệu chính thức Context A / Context B

> Cập nhật 21/12/2026 theo gói `context_A.zip` mới (pool A đầy đủ) và `context_B_reviewer_batch_139.zip` (xuất 14/12, không đổi). Bản trước dùng gói A xuất 05/12 (21.098 dòng, 9.732 ảnh), trong đó không có `a_id` nào của targets.
> Dữ liệu không đưa lên git (`.gitignore` chặn `data/`, `*.zip`, `*.jsonl`). Báo cáo này chỉ ghi số liệu thống kê.

## 1. Cấu trúc hai gói

| | Context A | Context B (batch 139) |
|---|---|---|
| Vai trò | Tập tra cứu chung (pool A) | Query của tài khoản đã verify |
| File | `contexts.jsonl`, `media/`, `README.txt` | `contexts.jsonl`, `targets.jsonl`, `media/`, `README.txt` |
| Số dòng | 27.146 (`a_id` không trùng) | 200 query (`query_id` không trùng) |
| Trường | `a_id, context{root, root_images, parent, parent_images, reply}, labels, meme` | như A, thay `a_id` bằng `query_id` |
| Nhãn | `target, stance, function, context_requirement, confidence` | như A |
| Ảnh trong `media/` | 11.205 | 321 |
| Meme khác nhau được dùng | 7.034 | 127 |

Theo `README.txt` của A, gói giữ các dòng trùng occurrence (nhiều người gán nhãn cùng một ngữ cảnh), và các `a_id` cùng occurrence được xem là đáp án tương đương.

`targets.jsonl` nối mỗi `query_id` với danh sách `a_ids` là các A đúng. Số A đúng của một query: ít nhất 1, trung vị 6, nhiều nhất 732. Tổng cộng 6.985 lượt, gồm 4.919 `a_id` khác nhau.

## 2. Kiểm tra trùng tên file

| Kiểm tra | Kết quả |
|---|---|
| Tên file trùng trong A | 0 (11.205 tên / 11.205 file) |
| Tên file trùng trong B | 0 (321 / 321) |
| Tên file trùng giữa A và B | **287**, cả 287 đều cùng SHA-256 (cùng một ảnh) |
| Trùng phần tên khi bỏ đuôi file hoặc khác hoa/thường, ngoài 287 file trên | 0 |
| Cùng SHA-256 nhưng khác tên, trong A | 0 |
| Cùng SHA-256 nhưng khác tên, trong B | 0 |
| Cùng SHA-256 nhưng khác tên, giữa A và B | **0** |
| Đuôi file | .jpg 11.327 · .png 176 · .gif 12 · .webp 11 |

**Kết luận:** gộp hai thư mục `media/` an toàn: 287 file trùng tên là cùng một ảnh, ghi đè không làm mất dữ liệu. Trong gói mới, tên file và SHA-256 khớp một-một. Dù vậy, các bước so khớp meme (đánh giá, khử trùng top-20) vẫn nên dùng SHA-256 theo Đề §5.4 vì các gói sau có thể không giữ được tính chất này.

## 3. Đối chiếu targets với Context A

- **6.985 / 6.985** `a_id` trong `targets.jsonl` có trong `context_A/contexts.jsonl`. Vấn đề ID không khớp ở bản báo cáo trước là do gói A cũ thiếu dòng, đã được giải quyết.
- So theo SHA-256, **127 / 127** meme của B có trong thư viện meme của A.
- Với cả 200 query, tập A đúng là **tập con** của các A dùng cùng meme với query. Hai tập bằng nhau ở 37 query. Vậy đáp án **không** đơn giản là "mọi A dùng cùng meme": targets chọn lọc thêm theo ngữ cảnh/occurrence.

Hệ quả: chấm được B→A trực tiếp theo `a_id`. Chấm theo meme (SHA-256) vẫn dùng được như một thước đo dễ hơn, vì mọi A đúng đều có cùng meme với query.

## 4. Thống kê nhãn Context B (200 query)

| Trường | Phân bố |
|---|---|
| function | humor 128 · reaction 49 · mockery 14 · disagreement 4 · agreement 3 · unclear 1 · information 1 |
| target | entity_in_context 140 · parent_author 49 · post_author 10 · general_audience 1 |
| context_requirement | root_needed 143 · parent_needed 47 · full_thread_needed 6 · image_only 1 · **để trống 3** |
| Thiếu text | reply trống 89 · parent trống 71 |

Nhãn lệch mạnh về humor / entity_in_context / root_needed. Khi đánh giá theo nhóm nhãn cần báo cáo kèm cỡ mẫu.

## 5. Hướng triển khai tiếp theo

1. **Chấm trên đủ 200 query B.** Bài toán chính context → meme đánh giá bằng Recall@20 theo meme (SHA-256). Bổ sung chấm B→A theo `a_id` với các `a_id` cùng occurrence xem là tương đương.
2. Viết `src/adapters/context_ab.py`. Adapter chuyển dữ liệu về schema chung, nhóm các dòng A trùng occurrence, tính SHA-256, và map `targets` sang tập `a_id` đúng và tập SHA đúng.
3. Mở rộng `src/metrics.py` cho trường hợp nhiều đáp án đúng: Hit@20, Recall@20, MRR, kèm khoảng tin cậy bootstrap.
4. Chạy B1 popularity, B2 zero-shot và B3 kNN rồi đến dual-encoder trên 200 query, ghi kết quả thật vào `BAO_CAO_TIEN_DO.md`.
5. Chuẩn bị sẵn file dự phòng popularity top-20 và validator cho ngày thi.
