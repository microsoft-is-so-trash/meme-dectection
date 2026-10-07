# Kiểm thử đường Flow (Veo 3.1) với model Sonnet

- `video.json`: phần H Sonnet trả về cho lệnh CHỐT (đề bình giữ nhiệt), có khóa `background`. Chỉ thêm `"tts": false` để thử không giọng.
- Đã thử 3 trường hợp với `make_video.py`:
  1. `anh/` chưa có clip → tự dựng từ ảnh (17,2 giây).
  2. Có clip 22 giây tên kiểu Flow tải về (`Use_the_attached_product_photo_as_the.mp4`, không đổi tên) → tự nhận clip, phát x1,11, video 19,9 giây.
  3. Có clip nhưng chạy `--anh` → dựng từ ảnh, số `image` chỉ đếm ảnh tĩnh.
- Clip khi thử là clip GIẢ LẬP tạo bằng ffmpeg từ ảnh 1, vì môi trường thử không vào được Flow. Không đưa clip giả vào repo.
- Chạy thật: làm Bước 0–7 trong `FLOW-VEO-3.1.md`, bỏ clip tải về vào `anh/`, rồi `python ../../scripts/make_video.py .`
