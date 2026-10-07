# Kiểm thử chế độ Veo 3.1 với model Sonnet

- `veo.json`, `video.json`: nguyên văn phần V3, V4 Sonnet trả về cho lệnh `CHỐT VEO` (đề bình giữ nhiệt). Chỉ thêm `"tts": false` vào `video.json` để thử không giọng.
- Clip `anh/veo.mp4` khi thử là clip GIẢ LẬP (ảnh test màu) do API giả lập tạo, vì môi trường thử không gọi được Google. Không đưa clip giả vào repo.
- Chạy thật: `python ../../scripts/veo_extend.py . --dung-video` (cần GEMINI_API_KEY đã bật thanh toán) hoặc làm tay trong Flow rồi chạy `make_video.py`.
