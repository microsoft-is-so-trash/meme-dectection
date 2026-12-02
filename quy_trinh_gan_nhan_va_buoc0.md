# Quy trình đã thực hiện – ViMemeRec (Giai đoạn 1 + Bước 0)

Cập nhật: 02/12/2026

## 1. Bối cảnh bài thi

| Phần | Nội dung | Trọng số |
|---|---|---|
| Giai đoạn 1 – Annotation & Verification | Kiểm tra, xác nhận nhãn 200 cặp ViMemeShift (hạn 11/12/2026) | 30% |
| Giai đoạn 2 – Model Development | Xây recommender từ dataset occurrence (cấp sau verification) | – |
| Giai đoạn 3 – Hidden Challenge | Top-20 meme cho 100 context ẩn, chấm Recall@20 | 40% |
| Giai đoạn 4 – Oral Defense | Báo cáo 6 phần + vấn đáp | 30% |

Mỗi cặp có 5 bước: **Giả thuyết ảnh → Context A → Context B → Meme shift (tự suy) → Giải thích**.
Mỗi occurrence có 5 nhãn chính: `is_meme`, `target`, `stance`, `function`, `context_requirement` + độ tin (1–3) + bằng chứng.

## 2. Bước 0 – Chuẩn bị cho Giai đoạn 2

- Script EDA: [`src/eda.py`](../src/eda.py) – tự dò tên cột, tính SHA-256 từ ảnh, thống kê long-tail, độ đầy đủ trường, cấu trúc thread, mô phỏng split theo thread.
  ```
  python src/eda.py --data data/raw --img-dir data/raw/memes --out outputs/eda
  ```
- Đã chạy thử trên dữ liệu giả; chờ dataset thật.
- Hướng triển khai: code đẩy lên **Kaggle** (dataset code + dataset dữ liệu + dataset cache), chạy GPU, tải kết quả về bằng Kaggle CLI. Chưa dựng.

## 3. Công cụ gán nhãn (Meme Lab)

- Trang: `http://aicontest.ptit.edu.vn:12006/label-meme/?task=132`
- Người dùng tự đăng nhập; Claude không nhập mật khẩu.
- API đọc được sau khi đăng nhập:
  - `GET /label-meme/api/tasks/132` → danh sách 200 cặp (id 25432–25631)
  - `GET /label-meme/api/assignments/{id}` → input (root/parent/reply A/B, tên ảnh = SHA-256), nhãn Luna, bản nháp, confirmations
  - `POST /label-meme/api/assignments/{id}/save` với `{step, data, confirm, revision, ...}` + header `X-CSRF-Token`
  - Ảnh: `/label-meme/media/{sha256}.{ext}`

## 4. Quy trình gán nhãn nháp 200 cặp

1. Đọc chữ của từng cặp qua API (root, parent, reply của A và B, nhãn Luna).
2. Xem ảnh meme + ảnh root/parent theo nhóm 5–7 cặp trên một trang tạm trong browser pane.
3. Gán nhãn cho Context A, Context B và viết giải thích bước 5.
4. Lưu bằng API với **`confirm: false`** (chỉ lưu nháp).
5. Kiểm tra lại toàn bộ: không cặp nào thiếu trường, 0 cặp nộp.

Không làm: bước 1 (Giả thuyết ảnh, vẫn là nháp Luna), ô "Vì sao cần phần context này?".
Giải thích của cặp 51–200 sinh theo mẫu từ nhãn → nên viết lại bằng lời của bạn.

### Quy ước đã dùng (cần bạn chốt)

| Tình huống | Nhãn |
|---|---|
| Reply chỉ đáp comment cha | target = `parent_author` |
| Reply góp meme theo lời rủ ("đưa meme ra đây", cuộc chiến ảnh) | `neutral` / `humor` (không phải mock) |
| Chỉ có emoji/ảnh cười | `reaction`; có thêm câu đùa → `humor` |
| Bob ôm mặt | `reaction` |
| "Thằng đăng bài bị gay" | `post_author` / `mock` / `mockery` |
| UNO reverse, "Tử hình", nhân vật cầm súng/kiếm | `oppose` / `humor` |
| Chúc sinh nhật | `post_author` / `support` / `other` |
| Ảnh lưới chim tím | `humor`, độ tin thấp (chưa rõ nghĩa) |

### Lỗi đáng chú ý của Luna

- Cặp 1: Luna gọi chú chó là "con ngựa" (bước 1) và mô tả ảnh root (husky) như thể là meme (Context A).
- Luna hay gắn `mock/mockery` cho reply chỉ góp meme, và để `entity_in_context` khi reply thực ra đáp comment cha.
- Nhãn của mình khác Luna ở phần lớn các cặp (39/50 cặp đầu).

### Cặp cần xem đặc biệt

- **79**: cả hai occurrence là quảng cáo spam → nên chọn skip.
- **131**: meme là ảnh chụp lại chính bài gốc → cân nhắc skip / is_meme.
- **32B**: ảnh cặp đôi không liên quan bài gốc → đang để unclear.

## 5. Kiểm chứng trên mạng và file Excel

- Tra nghĩa các mẫu meme lặp nhiều lần. Có nguồn: facepalm, emoji cười ra nước mắt, mèo cười 😹, UNO reverse, Gigachad. Không tìm được nguồn: lưới chim tím, Brian Griffin cầm kính. Meme chữ tiếng Việt dùng một lần thì không có nguồn để đối chiếu.
- Kết quả: **41 cặp "Mẫu đã kiểm chứng"**, **159 cặp "Chưa chắc chắn"**.
- "Đã kiểm chứng" chỉ là nghĩa chung của mẫu meme; nhãn theo ngữ cảnh vẫn cần bạn duyệt.
- File: [`outputs/ViMemeShift_200_nhan_nhap.xlsx`](../outputs/ViMemeShift_200_nhan_nhap.xlsx)
  - Sheet "Nhãn 200 cặp": chữ A/B, nhãn A/B, giải thích, nhãn Luna, khác Luna, shift, trạng thái (xanh/vàng) + lý do + nguồn, link ảnh.
  - Sheet "Tóm tắt": thống kê và danh sách mẫu đã tra.
- Tạo lại file: `python tools/build_label_excel.py <rows.json> <out.xlsx>` ([script](../tools/build_label_excel.py)).

## 6. Việc bạn cần tự làm

1. Đổi mật khẩu tài khoản Meme Lab (đã bị dán vào chat).
2. Chốt các quy ước ở mục 4.
3. Review các cặp tô vàng trước, sửa nhãn nếu cần, sửa bước 1 cặp 1.
4. Tự bấm "Xác nhận" đủ 5 bước cho mỗi cặp (đã có 2 bước xác nhận ở cặp 1). Không dồn hết vào một ngày.
5. Khi có dataset Giai đoạn 2: chạy `src/eda.py` và chuyển sang Bước 1 (split theo thread).

## 7. Ghi chú cho báo cáo (Dataset Understanding)

- Cùng một meme đổi function theo ngữ cảnh rất thường gặp: emoji cười là `reaction` khi đứng một mình, thành `humor` khi kèm câu đùa.
- Nhiều reply chỉ là "góp meme" theo lời rủ → ngữ cảnh root quyết định nhiều hơn nội dung ảnh.
- Tên file ảnh chính là SHA-256 → loại trùng ảnh dễ dàng khi lấy Top-20.
