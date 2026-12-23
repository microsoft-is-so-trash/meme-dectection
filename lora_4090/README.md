# Train LoRA trên RTX 4090 qua SSH

Bản riêng của code LoRA (Cổng 3 trong `KE_HOACH_HUONG_4.md`), chuyển từ Kaggle 2 x T4 sang một RTX 4090. Code gốc của dự án không bị sửa.

**Trạng thái: đã viết, chưa chạy thử lần nào.** Chạy `probe` trước khi train thật. Encode và train tự dừng nếu máy không có GPU từ 20 GB hỗ trợ bf16, nên không thể chạy nhầm trên laptop.

## Các bước

**1. Trên laptop, đứng ở `lora_4090/`:** chép code và dữ liệu (khoảng 350 MB) lên máy 4090.

```bash
bash ssh/push.sh user@host
```

Máy dùng cổng riêng thì thêm `PORT=2222` ở đầu lệnh.

**2. Trên máy 4090:** cài đặt một lần. Cần Python từ 3.11.

```bash
cd lora_4090 && bash ssh/setup.sh
```

**3. Mở `tmux`** để mất kết nối SSH không làm dừng việc đang chạy. Thoát ra bằng `Ctrl-b` rồi `d`, vào lại bằng `tmux attach -t lora`.

```bash
tmux new -s lora
bash ssh/run.sh prepare
bash ssh/run.sh probe
```

`prepare` encode toàn bộ dữ liệu, tạo mốc 3 seed và kế hoạch chia fold. `probe` phải kết thúc bằng dòng `THỬ XONG`, trong đó có đỉnh bộ nhớ và số giờ ước tính.

**4. Train hai fold đầu rồi chấm.** Bị ngắt giữa chừng thì chạy lại đúng lệnh `train`, code tự tiếp tục từ checkpoint gần nhất.

```bash
bash ssh/run.sh train 0 1
bash ssh/run.sh score
```

Chỉ train tiếp fold 2, 3, 4 nếu LoRA dùng riêng hơn mốc 3 seed dùng riêng **và** bản gộp không thấp hơn. Điều kiện này đã chốt trước khi chạy.

**5. Trên laptop:** tải kết quả về `outputs/rtx4090/exp_lora/`.

```bash
bash ssh/pull.sh user@host
```

## Khác gì bản Kaggle

| Phần | Kaggle T4 | Bản này |
|---|---|---|
| Kiểu số | fp16 và GradScaler | bf16, không GradScaler; bước có NaN/inf bị bỏ |
| Số mẫu đưa vào GPU một lúc | 4 | 16, tràn bộ nhớ thì tự giảm nửa |
| Xếp batch | ngẫu nhiên | các context dài nằm gần nhau, ít padding hơn; loss không đổi |
| Bị ngắt giữa chừng | mất phần đang train | train tiếp từ checkpoint, lưu mỗi 20 bước |
| Fold | hai GPU, mỗi GPU một fold | một GPU, lần lượt từng fold |
| Giới hạn giờ | 7 giờ | không giới hạn, đặt bằng `MAX_HOURS` |
| Không có GPU | lùi về CPU | dừng và báo lỗi |

Batch contrastive (128), hạng LoRA (32), learning rate (1e-4), temperature và số epoch (2) giữ nguyên như kế hoạch. Mốc 3 seed được encode lại bằng bf16 để hai bên cùng kiểu số, nên có thể lệch nhẹ so với số trong `BAO_CAO_TIEN_DO.md`.

## Chỉnh tham số

- `CHUNK=8 bash ssh/run.sh train 0`: ít bộ nhớ hơn, chậm hơn. Được phép đổi khi train tiếp.
- `EPOCHS=3`: đổi kết quả, nên phải bắt đầu lượt mới. Code sẽ báo lỗi nếu checkpoint cũ dùng tham số khác.
- `MAX_HOURS=10`: dừng train và chấm điểm trước khi hết giờ thuê máy. Tính riêng cho từng fold.
- Các tham số khác: `.venv/bin/python scripts/train_lora.py train --help`.

## Lỗi thường gặp

- **`Không thấy GPU CUDA` trên máy 4090:** driver không hợp với bản CUDA của torch. `setup.sh` mặc định cài torch 2.14.1 cho CUDA 12.6, dùng được với driver nhánh CUDA 12.x. Driver khác thì chọn bản ở https://pytorch.org/get-started/locally/, xoá `.venv` rồi chạy `TORCH_VERSION=<bản> VISION_VERSION=<bản> TORCH_INDEX=<địa chỉ> bash ssh/setup.sh`.
- **Tràn bộ nhớ dù `mảnh` đã về 1:** có thể có chương trình khác đang dùng GPU, kiểm tra bằng `nvidia-smi`.
- **CPU xử lý ảnh chiếm phần lớn thời gian mỗi bước** (xem dòng `THỬ XONG`): GPU đang phải chờ CPU, nên tăng `CHUNK` không giúp nhanh hơn.

## Chưa có

- Đưa adapter LoRA vào bước dự đoán và tạo file nộp. `src/predict.py` vẫn chỉ dùng encoder đóng băng.
- Train bản cuối trên toàn bộ gói A. Hiện mỗi lượt luôn giữ lại một fold để chấm.
