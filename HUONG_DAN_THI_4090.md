# Hướng dẫn thi thử và thi thật với RTX 4090 qua SSH

> Lập ngày 25/12/2026, theo code đang có trong repo. Lịch ghi trong repo: thi và vấn đáp ngày 26/12.
> **Đã thử:** các lệnh tạo file nộp, train adapter, lập kế hoạch LoRA và script đổi đề chạy được trên dữ liệu giả, bằng CPU.
> **Chưa thử:** mọi thứ trên máy 4090 thật (SSH, tốc độ, Qwen trên GPU, train LoRA). Chỗ ghi `____` là để bạn điền khi thi thử.

**Mục lục:** [0. Quyết định chính](#0-quyết-định-chính) · [1. Thi thử và train trên 4090](#1-thi-thử-và-train-trên-4090) · [2. Tóm tắt ngày thi](#2-tóm-tắt-ngày-thi-in-trang-này) · [3. Khi nhận tài liệu](#3-khi-nhận-tài-liệu-trong-giờ-thi) · [4. Xử lý lỗi](#4-xử-lý-lỗi) · [Phụ lục: `doi_de.py`](#phụ-lục-doi_depy)

> **Trên `khanh-desktop` có gói làm sẵn `ban_05_rtx4090/`.** Hãy dùng gói đó và `HUONG_DAN_CHAY_4090.md` bên trong làm quy trình chính. File này dùng để tham khảo, cho phần train và cho `doi_de.py`. Đừng trộn lệnh của hai bản.

---

## 0. Quyết định chính

1. **Thi thật dùng mô hình 3 seed đã nghiệm thu, không train trong 1 tiếng thi.** Đề chỉ phát 100 context không có đáp án, nên không có gì mới để train. Việc duy nhất cần GPU là encode 100 context.
2. **Trong buổi thi thử, làm bài trước, train sau.** Hai việc cùng tranh một GPU. Nộp thử xong mới bật train.
3. **Train trên 4090 để làm hai việc:** kiểm tra tái lập được mô hình cuối, và chạy thí nghiệm LoRA còn dang dở.
4. **LoRA không dùng cho ngày thi**, kể cả khi điểm tốt. Code dự đoán chưa nạp được encoder LoRA, và báo cáo đã nộp mô tả encoder đóng băng.
5. **Luôn có ba đường nộp:** 4090, rồi Kaggle T4 (`notebooks/05_ngay_thi_cung_bai_goc.ipynb`), rồi file popularity tạo trên laptop.

### Hỏi giảng viên trước giờ thi

| Câu hỏi | Nếu không được, hoặc không hỏi được |
|---|---|
| Có được dùng GPU từ xa qua SSH hoặc Kaggle trong phòng thi không? | Chạy trên laptop, xem mục 1.6 |
| Có được dùng luật "cùng bài gốc" không? | Nộp bản **tắt luật** |
| Được nộp mấy lần, tính lần cuối hay lần cao nhất? | Coi như chỉ được nộp một lần |

---

## 1. Thi thử và train trên 4090

**Thứ tự ưu tiên nếu ít thời gian:** 1.1 → 1.2 → 1.3 → 1.4 là bắt buộc. 1.5 (tái lập) nên làm. 1.7 (LoRA) chỉ làm khi mọi thứ khác đã xong.

### 1.1 Kết nối SSH

**Server:** `llm@100.114.115.50` (người dùng `llm`, cổng SSH mặc định 22).

Địa chỉ này thuộc dải 100.64.0.0/10, thường là địa chỉ **Tailscale**, không phải IP công khai. Nếu đúng vậy, laptop phải bật Tailscale và đăng nhập đúng mạng thì mới SSH được, kể cả khi dùng wifi trường hay 4G. Kiểm tra trên laptop:

```bash
tailscale status | grep 100.114.115.50
```

Kết nối lần đầu:

```bash
ssh llm@100.114.115.50
```

Để các lệnh sau dùng được tên ngắn `may4090`, thêm vào `~/.ssh/config` trên laptop:

```text
Host may4090
    HostName 100.114.115.50
    User llm
    ServerAliveInterval 30
    ServerAliveCountMax 4
```

Nếu máy cho đăng nhập bằng mật khẩu, chép khoá lên để sau này không phải gõ:

```bash
ssh-copy-id may4090
```

Kiểm tra GPU, dung lượng đĩa và Python:

```bash
ssh may4090 'nvidia-smi; df -h ~; python3 --version; which tmux'
```

Cần thấy: RTX 4090, **không có tiến trình nào khác chiếm GPU**, đĩa trống khoảng 40 GB (ước lượng), Python từ 3.10, có `tmux`.

**Thử kết nối bằng 4G của điện thoại ngay hôm nay.** Bật Tailscale trước rồi mới thử; wifi trường có thể chặn hoặc làm chậm kết nối.

Nếu tài khoản `llm` có người khác dùng chung: báo họ giờ thi để giữ GPU trống, và chỉ tắt tiến trình do chính bạn chạy.

### 1.2 Cài môi trường và chép gói thi

Trên laptop, trong thư mục repo. Gói này đã có sẵn code, trọng số và 200 context B để diễn tập:

```bash
ls -lh outputs/kaggle_upload/vimemerec-cung-bai-goc.zip
```

Nếu chưa có file, tạo bằng `python scripts/make_kaggle_same_root.py`. Rồi chép lên:

```bash
scp outputs/kaggle_upload/vimemerec-cung-bai-goc.zip may4090:~/
```

Từ đây là các lệnh gõ **trên máy 4090** (sau khi `ssh may4090`). Mở `tmux` trước, để mất mạng thì lệnh vẫn chạy:

```bash
tmux new -A -s thi
```

```bash
python3 -m venv ~/venv && source ~/venv/bin/activate
python -m zipfile -e ~/vimemerec-cung-bai-goc.zip ~/thi
cd ~/thi
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
pip install openpyxl -r requirements-kaggle.txt "transformers==5.20.2" "peft==0.22.0"
```

- Server có driver 555.42.06 (CUDA 12.5), nên phải cài torch bản `cu126`. Bản mặc định của PyPI dùng CUDA 13, driver này quá cũ để chạy.
- `torch` và `torchvision` phải ghi riêng: `requirements-kaggle.txt` không có vì Kaggle cài sẵn. Thiếu `torchvision` thì lỗi ngay khi đọc ảnh.
- Giữ đúng `transformers==5.20.2`, là bản đã dùng để encode gói A/B.

Kiểm tra GPU rồi tải model:

```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

```bash
python -c "from huggingface_hub import snapshot_download as d; print(d('Qwen/Qwen3-VL-Embedding-2B'))"
```

Đường dẫn in ra phải kết thúc bằng `9f2f7e710d6d81056aa5c0a4f04764fec6bb7bda`. Khác nghĩa là model trên Hugging Face đã đổi: vẫn làm tiếp 1.3, nhưng chỉ dùng khi diễn tập đạt.

**Không đổi `dtype` sang `bfloat16`** dù 4090 hỗ trợ. Vector của thư viện được tạo bằng `float16`, đổi là chương trình dừng với lỗi `encoder khác`.

### 1.3 Kiểm tra máy 4090 cho đúng kết quả cũ

```bash
cd ~/thi && source ~/venv/bin/activate && export HF_HUB_OFFLINE=1
python scripts/check_predict_same_root.py --config configs/context_ab.yaml --bundle same_root_bundle --b-dir check_B --check-dir check_B --out ~/ra/dien_tap --cache-dir ~/ra/emb_dien_tap --tolerance 2
```

| Dòng cần nhìn | Mốc |
|---|---|
| 0 chỗ (tắt luật) | 86/200, lệch tối đa 2 |
| 10 chỗ (bật luật) | 88/200, lệch tối đa 2 |
| cosine thấp nhất | từ 0,99 |
| Dòng cuối | `DIỄN TẬP ĐẠT` |

Không đạt thì **không dùng 4090 để thi**, chuyển sang Kaggle.

### 1.4 Thi thử có bấm giờ (60 phút)

Trên laptop, tạo một "đề" giống thật từ 200 context B, không kèm đáp án:

```bash
mkdir -p ~/thi_thu && cd ~/thi_thu && python3 -m zipfile -e DUONG_DAN_REPO/outputs/kaggle_upload/vimemerec-cung-bai-goc.zip goi
mkdir -p de && cp -r goi/check_B/contexts.jsonl goi/check_B/media de/ && python3 -m zipfile -c de_thi.zip de/
```

Lưu script ở [phụ lục](#phụ-lục-doi_depy) thành `~/thi/doi_de.py` trên máy 4090. Bấm giờ rồi làm đúng bảng ở [mục 2](#2-tóm-tắt-ngày-thi-in-trang-này), từ T + 0.

Chấm bài thi thử, trên máy 4090 (`cd ~/thi`):

```bash
python - ~/ra/tat_luat/submission.zip ~/ra/bat_luat/submission.zip <<'PY'
import csv, io, json, sys, zipfile
dap_an = json.load(open("check_B/truth.json"))
for file in sys.argv[1:]:
    rows = csv.DictReader(io.StringIO(zipfile.ZipFile(file).read("submission.csv").decode("utf-8")))
    trung = {r["context_id"] for r in rows if r["meme_filename"] in dap_an[r["context_id"]]}
    print(f"{file}: trúng {len(trung)}/{len(dap_an)}")
PY
```

Phải ra khoảng 86 và 88. Đây là bài kiểm tra **quy trình**: B đã được chấm nhiều lần, đừng coi đó là dự đoán điểm thi.

**Ghi lại thời gian thật:**

| Bước | Dự kiến | Lần 1 | Lần 2 |
|---|---|---|---|
| Tải đề về laptop, giải nén, xem | 5 phút | `____` | `____` |
| Chép đề lên 4090 | 3 phút | `____` | `____` |
| Đổi định dạng, nhìn mẫu | 4 phút | `____` | `____` |
| Tạo hai file nộp | 2 phút | `____` | `____` |
| Tải về, kiểm tra, nộp | 5 phút | `____` | `____` |

**Tập ba sự cố:** rút mạng khi đang chạy rồi `ssh` lại và gõ `tmux attach -t thi`; giả vờ 4090 chết và chuyển sang Kaggle; tạo file popularity trên laptop.

### 1.5 Train lại mô hình cuối (sau khi nộp thử xong)

Mục đích: chứng minh mã nguồn tái lập được kết quả, cũng là câu dễ bị hỏi khi vấn đáp. Kết quả ghi vào thư mục riêng `outputs/thu_4090`, **không đè bản đã nghiệm thu**.

Trên laptop, trong thư mục repo:

```bash
tar cf ~/train_4090.tar src scripts configs data/context_A data/context_B outputs/context_ab/exp_dual
```

```bash
scp ~/train_4090.tar may4090:~/
```

Trên máy 4090, trong `tmux`:

```bash
mkdir -p ~/train && tar xf ~/train_4090.tar -C ~/train && cd ~/train
source ~/venv/bin/activate && export HF_HUB_OFFLINE=1
mkdir -p logs && sed 's#outputs/context_ab#outputs/thu_4090#' configs/context_ab.yaml > configs/thu_4090.yaml
grep out_dir configs/thu_4090.yaml
```

Dòng cuối phải in ra `outputs/thu_4090`. Chạy lần lượt:

```bash
python -m src.encode --config configs/thu_4090.yaml 2>&1 | tee logs/1_encode.txt
```

```bash
python scripts/save_final_model.py --config configs/thu_4090.yaml 2>&1 | tee logs/2_train.txt
```

```bash
python -m src.predict_same_root build --config configs/thu_4090.yaml 2>&1 | tee logs/3_goi.txt
```

```bash
python scripts/check_predict_same_root.py --config configs/thu_4090.yaml --bundle outputs/thu_4090/same_root_bundle --b-dir ~/thi/check_B --check-dir ~/thi/check_B --out outputs/thu_4090/check --cache-dir outputs/thu_4090/emb_check --tolerance 2 2>&1 | tee logs/4_kiem_tra.txt
```

| Bước | Mốc đã đo trên máy khác | Trên 4090 |
|---|---|---|
| 1. Encode toàn bộ A và B | 34 phút trên một T4 | `____` |
| 2. Train 3 seed, mỗi seed 5 epoch | RTX 2060: 135 lượt train hết khoảng 2 phút | `____` |
| 4. Số câu trúng | 86 và 88 trên 200 | `____` |

**Dù kết quả là gì, ngày thi vẫn dùng gói trong `~/thi`.** Nếu lệch quá 2 câu, ghi lại để tìm nguyên nhân, đừng chọn bản có điểm cao hơn trên B.

### 1.6 Kiểm tra laptop làm được đường dự phòng

Trên laptop, dùng môi trường Python đã chạy các thí nghiệm trước:

```bash
cd ~/thi_thu/goi && python -m src.predict_same_root run --config configs/context_ab.yaml --bundle same_root_bundle --test-dir ../de --slots 0 --out ../ra
```

- Dòng `File dự phòng HỢP LỆ: ...` hiện ra **trước khi** nạp model. File đó nộp được ngay cả khi phần sau báo lỗi.
- Nếu laptop chạy hết bằng RTX 2060 thì bạn có thêm một đường đầy đủ không cần mạng. Chưa đo, vì card này ít bộ nhớ.

### 1.7 Thí nghiệm LoRA (tuỳ chọn, chạy qua đêm)

Chỉ làm khi 1.1–1.6 đã xong **và** còn đủ giờ. Cần bước 1 của mục 1.5 chạy xong. Trên 4090, trong `~/train`:

```bash
mkdir -p outputs/thu_4090/exp_cluster_loss outputs/thu_4090/exp_lora
cp -r outputs/context_ab/exp_dual outputs/thu_4090/
python scripts/train_lora.py plan --config configs/thu_4090.yaml --plan outputs/thu_4090/exp_lora/plan.npz
```

Phải tạo `exp_cluster_loss` trước: trên máy mới, lệnh `plan` dừng với `FileNotFoundError` nếu thiếu thư mục này.

**Đo trước 3 bước:**

```bash
python scripts/train_lora.py train --config configs/thu_4090.yaml --plan outputs/thu_4090/exp_lora/plan.npz --fold 0 --out outputs/thu_4090/exp_lora --chunk 16 --probe 3
```

Dòng `THỬ XONG` cho biết bộ nhớ đỉnh, `mảnh` và số giờ ước tính cho một fold. Nếu tràn bộ nhớ, script tự giảm `chunk`.

- Báo `fp16 không ổn định`: dừng, để sau kỳ thi.
- Số giờ ước tính × 2 fold vượt thời gian còn lại đến **T − 90 phút**: không chạy.

**Chạy thật.** Đặt `--max-hours` bằng nửa số giờ bạn có:

```bash
for f in 0 1; do python scripts/train_lora.py train --config configs/thu_4090.yaml --plan outputs/thu_4090/exp_lora/plan.npz --fold $f --out outputs/thu_4090/exp_lora --chunk 16 --epochs 2 --max-hours 3 2>&1 | tee logs/lora_f$f.txt; done
```

Bấm `Ctrl-b` rồi `d` để thoát `tmux` mà không dừng lệnh. Chấm điểm khi xong:

```bash
python scripts/exp_lora.py --config configs/thu_4090.yaml
```

Điều kiện đã chốt trước: chỉ chạy tiếp ba fold còn lại nếu LoRA dùng riêng hơn adapter 3 seed dùng riêng, **và** bản gộp không thấp hơn. Khi vấn đáp, chỉ nói những gì đã chạy: hai fold là kết quả thăm dò.

### 1.8 Chốt trước khi đi ngủ

- [ ] `DIỄN TẬP ĐẠT` trên 4090, và cả trên Kaggle
- [ ] Đã thi thử trọn vẹn một lần, dưới 40 phút
- [ ] `~/thi/doi_de.py` có trên 4090 và trên laptop
- [ ] Laptop đã bật Tailscale, SSH được tới `llm@100.114.115.50` bằng 4G
- [ ] Máy 4090 không hết hạn thuê, không hết tiền trước giờ thi xong
- [ ] Kết quả train đã tải về laptop:

```bash
scp -r may4090:~/train/logs may4090:~/train/outputs/thu_4090/final ~/thi_thu/
```

---

## 2. Tóm tắt ngày thi (in trang này)

**T là lúc nhận đề. Hạn nộp là T + 60.** Các mốc là dự kiến, sửa lại theo số đo ở mục 1.4.

### Mang theo
Laptop và sạc · điện thoại có 4G và dây cáp · **bản cứng báo cáo** · trang này đã in · mật khẩu AI Challenge, Kaggle · `van_dap/03_to_ghi_nho.md`

### Trước giờ thi

| Mốc | Việc | Xong |
|---|---|---|
| T − 90 | Dừng train LoRA nếu còn chạy (`tmux attach`, `Ctrl-c`). `nvidia-smi` phải thấy GPU trống | ☐ |
| T − 75 | Trên 4090, chạy lại lệnh mục 1.3 với `--cache-dir ~/ra/emb_sang_nay`. Phải thấy `DIỄN TẬP ĐẠT` | ☐ |
| T − 60 | Mở phiên Kaggle dự phòng, chạy ô 1 và ô 2 của notebook 05, giữ phiên mở | ☐ |
| T − 30 | Bật Tailscale, `ssh may4090` (= `llm@100.114.115.50`), mở `tmux attach -t thi`. Đăng nhập AI Challenge, tìm nút nộp | ☐ |

### Trong giờ thi

| Mốc | Việc | Lệnh |
|---|---|---|
| T + 0 | Tải đề, **giữ nguyên bản gốc**, giải nén ra `de/`, đọc theo [mục 3](#3-khi-nhận-tài-liệu-trong-giờ-thi) | |
| T + 5 | Chép đề lên 4090 | ① |
| T + 8 | Đổi định dạng, **nhìn tận mắt** 3 context | ② |
| T + 12 | Tạo bản tắt luật, rồi bản bật luật | ③ |
| T + 16 | Tải về, kiểm tra, nộp | ④ |
| **T + 25** | **4090 chưa ra file: chuyển sang Kaggle** | ⑥ |
| **T + 40** | **Vẫn chưa có file mô hình: nộp file popularity** | ⑤ |
| T + 50 | Không sửa gì nữa. Chụp màn hình xác nhận đã nộp | |

① Laptop:

```bash
scp de_thi.zip may4090:~/
```

② Trên 4090:

```bash
cd ~/thi && source ~/venv/bin/activate && export HF_HUB_OFFLINE=1
rm -rf ~/de ~/de_chuan && python -m zipfile -e ~/de_thi.zip ~/de && find ~/de -type f | head -20
```

```bash
python doi_de.py ~/de ~/de_chuan
```

③ Trên 4090. Bản tắt luật chạy trước vì luôn nộp được:

```bash
python -m src.predict_same_root run --config configs/context_ab.yaml --bundle same_root_bundle --test-dir ~/de_chuan --cache-dir ~/ra/emb_de --slots 0 --out ~/ra/tat_luat
```

```bash
python -m src.predict_same_root run --config configs/context_ab.yaml --bundle same_root_bundle --test-dir ~/de_chuan --cache-dir ~/ra/emb_de --out ~/ra/bat_luat
```

Mỗi lệnh phải kết thúc bằng `HỢP LỆ: .../submission.zip`. Chương trình đã tự kiểm tra: đủ 20 dòng mỗi context, thứ hạng 1–20, tên file có trong thư viện, không trùng ảnh.

④ Laptop. Đặt mỗi bản vào thư mục riêng, vì cả hai đều tên `submission.zip`:

```bash
mkdir -p nop/tat_luat nop/bat_luat && scp may4090:~/ra/tat_luat/submission.zip nop/tat_luat/ && scp may4090:~/ra/bat_luat/submission.zip nop/bat_luat/
```

```bash
for b in tat_luat bat_luat; do python3 -m zipfile -e nop/$b/submission.zip nop/$b && wc -l nop/$b/submission.csv && head -3 nop/$b/submission.csv; done
```

Phải thấy **2.001 dòng** (100 × 20 và dòng tiêu đề; thi thử với 200 context thì là 4.001) và `context_id` viết **y hệt** trong đề.

⑤ File popularity: `~/ra/tat_luat/du_phong_popularity/submission.zip` trên 4090. Nếu mất 4090, tạo trên laptop: chạy `doi_de.py` trên laptop, rồi chạy lệnh mục 1.6 với `--test-dir` là thư mục vừa tạo.

⑥ Trên Kaggle: tải `de_thi.zip` lên thành dataset **Private**, gắn vào phiên đang mở. Thêm một ô, dán `%%writefile /tmp/doi_de.py` rồi nội dung script ở phụ lục. Thêm ô nữa: `!pip install -q openpyxl; python /tmp/doi_de.py <thư mục đề trong /kaggle/input> /tmp/de_chuan`. Đặt `TEST_DIR = "/tmp/de_chuan"` rồi chạy ô 3, 4, 5. Tập trước bước này trong buổi thi thử.

### Nộp file nào

| Tình huống | File |
|---|---|
| Giảng viên **cho phép** luật cùng bài gốc | `bat_luat/submission.zip` |
| Không cho phép, hoặc chưa hỏi được | `tat_luat/submission.zip` |
| Mô hình không chạy được | file popularity |

Trên B, bật luật trúng 88 và tắt luật trúng 86 trên 200, nên chọn bản nào cũng không chênh nhiều. Đúng luật quan trọng hơn.

### Sau khi nộp
1. Giữ lại đề gốc, `submission.zip` đã nộp và ảnh chụp xác nhận.
2. Đọc `van_dap/03_to_ghi_nho.md` 5 phút trước khi vào vấn đáp.
3. Tải kết quả về rồi xoá đề và dữ liệu trên 4090 nếu là máy thuê hoặc máy dùng chung.

---

## 3. Khi nhận tài liệu trong giờ thi

### 3.1 Năm phút đầu: chưa chạy gì, chỉ đọc

1. **Đọc hết thông báo và README kèm theo.** Tìm điểm khác so với `Detail_Final_KHDL.pdf`: hạn nộp, tên file, tên cột, số lần nộp.
2. **Đếm:** có đủ 100 context không, có thư mục ảnh không.
3. **Mở file context, xem 2 dòng đầu** để biết tên trường.
4. **Phân loại từng file** theo bảng dưới.

| Nhận được | Làm gì |
|---|---|
| File context (`.jsonl`, `.json`, `.csv`, `.xlsx`) | Đổi bằng `doi_de.py`, mục 3.2 |
| Thư mục ảnh | Để nguyên tên và vị trí, chép lên cùng file context |
| File mẫu `submission.csv` | So tiêu đề cột và cách viết `context_id`. Khác đề cũ thì theo **mẫu mới** |
| Thư viện meme mới | Hỏi ngay: thư viện có thay gói A không? Gói thi chỉ biết 7.034 meme của A, nên nếu đổi thì file nộp có thể chứa meme không hợp lệ |
| Dữ liệu có nhãn hoặc đáp án | Hỏi giảng viên trước khi dùng. Đề §5.3 cấm dùng đáp án của bộ test. Không train lại trong giờ thi: encode lại toàn bộ A mất 34 phút trên T4 |
| Chỉ có link hoặc tài khoản | Tải về máy ngay, phòng khi mạng chậm |

### 3.2 Đổi định dạng và kiểm tra

Chạy lệnh ② ở mục 2. Script in ra **cột nào của đề được dùng làm gì**, vài con số và 3 context đầu. Kiểm tra lần lượt:

| Nhìn | Đúng khi | Nếu sai |
|---|---|---|
| Số context | 100 | Chọn nhầm file, truyền thẳng đường dẫn file context |
| `root_text`, `parent_text` | Đúng bài gốc và bình luận cha, không đảo | Sửa `COT` trong `doi_de.py` |
| `root_image`, `parent_image` | Có tên cột, trừ khi đề không có ảnh | Sửa `COT` |
| Ảnh không được dùng | Gần 0 | **Tên cột ảnh bị nhận sai.** Sửa `COT` |
| Ảnh thiếu | 0 | Chép lại thư mục ảnh |
| Context rỗng | 0 hoặc rất ít | Sửa `COT` |
| `context_id` | Giống hệt đề, còn số 0 ở đầu | Không mở rồi lưu lại file bằng Excel |

**Vì sao không bỏ qua bước này:** nếu cột ảnh có tên lạ, code dự đoán vẫn chạy và vẫn báo `HỢP LỆ`, nhưng bỏ hết ảnh mà không cảnh báo.

**Cách sửa `COT`:** script in danh sách `Các cột trong đề`. Chép đúng tên cột vào đầu danh sách tương ứng, ví dụ đề đặt tên `anh_bai_dang`:

```text
"root_image": ["anh_bai_dang", "root_image", ...
```

### 3.3 Không được làm

- Không đổi tên, nén lại hay sửa ảnh, cả ảnh đề lẫn ảnh meme.
- Không sửa tay `submission.csv` bằng Excel.
- Không dùng lệnh ở mục 4 của `README.md`: phần đó tả hệ thống cũ (e5 + CLIP), và thư mục `tools/` không còn trong repo.
- Không đưa đề lên nơi công khai. Dataset Kaggle phải để **Private**.
- Không đổi mô hình, trọng số hay số chỗ vì "nhìn kết quả thấy lạ". Danh sách giống nhau giữa các context là bình thường: mô hình nghiêng về meme phổ biến.

---

## 4. Xử lý lỗi

| Thông báo hoặc hiện tượng | Cách xử lý |
|---|---|
| SSH treo hoặc bị từ chối | Xem Tailscale trên laptop còn bật không (`tailscale status`), rồi đổi sang 4G. Sau 3 phút không được thì chuyển Kaggle |
| Đứt mạng giữa chừng | `ssh may4090`, rồi `tmux attach -t thi`. Lệnh vẫn đang chạy |
| `torch.cuda.is_available()` là `False`, báo driver quá cũ | Cài torch cho CUDA cũ hơn: `pip install --force-reinstall torch torchvision --index-url https://download.pytorch.org/whl/cu126`, rồi chạy lại mục 1.3 |
| `No module named 'torchvision'` | `pip install torchvision` |
| `CUDA out of memory` | `nvidia-smi` xem ai chiếm GPU, tắt lệnh train của mình. Encoder tự giảm batch khi tràn |
| `encoder khác` | Có người đã sửa phần `encoder` trong config. Giải nén lại gói thi |
| `khác với lúc đóng gói` | File chép bị hỏng. `scp` lại gói thi |
| `định dạng đề chưa hỗ trợ` | Chưa chạy `doi_de.py`, hoặc `--test-dir` đang trỏ vào đề gốc |
| `thiếu N ảnh` | Chép lại ảnh. Đề thiếu thật thì thêm `--allow-missing-images` vào cả hai lệnh ③ |
| Ảnh hỏng, PIL không mở được | `doi_de.py` in tên ảnh hỏng và tự bỏ ảnh đó. Chạy lại ② và ③ |
| `context_id bị trùng` | Hỏi giảng viên, không tự đổi mã |
| Hugging Face báo không tìm thấy file khi offline | `unset HF_HUB_OFFLINE`, chạy lại lệnh tải model ở mục 1.2 |

---

## Phụ lục: `doi_de.py`

Đọc `.jsonl`, `.json`, `.csv`, `.xlsx`, kể cả trường lồng nhau. Đã thử với năm dạng đề giả: JSON lồng theo cây ở Đề §5.1, JSONL kiểu gói B, CSV, Excel, và đề có ảnh hỏng. Kết quả là `contexts.jsonl` mà cả notebook 05 lẫn lệnh ③ đều đọc được. Đường dẫn ảnh ghi tuyệt đối, nên **chạy trên máy nào thì dùng trên máy đó**.

```python
"""Đổi đề thi sang dạng pipeline đọc được. Chạy: python doi_de.py <thư mục đề hoặc file> <thư mục ra>"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
from PIL import Image

# Tên cột có thể gặp, ưu tiên từ trái sang. Không phân biệt hoa/thường, dấu cách, dấu chấm, gạch dưới.
COT = {
    "context_id": ["context_id", "query_id", "id"],
    "root_text": ["root_text", "context.root", "root_post.text", "root.text", "context.root_post.text", "context.root.text", "root_post", "root"],
    "root_image": ["root_image", "root_images", "context.root_images", "root_post.image", "root_post.images", "root.image", "root.images",
                   "context.root_post.image", "context.root.image", "context.root_image"],
    "parent_text": ["parent_text", "context.parent", "parent_comment.text", "parent.text", "context.parent_comment.text",
                    "context.parent.text", "parent_comment", "parent"],
    "parent_image": ["parent_image", "parent_images", "context.parent_images", "parent_comment.image", "parent_comment.images",
                     "parent.image", "parent.images", "context.parent_comment.image", "context.parent.image", "context.parent_image"],
}
DUOI_ANH = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}


def doc(path):
    if path.suffix == ".jsonl":
        return pd.json_normalize([json.loads(d) for d in path.read_text(encoding="utf-8-sig").splitlines() if d.strip()])
    if path.suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):  # {"contexts": [...]} hoặc {"CTX_001": {...}}
            lists = [v for v in data.values() if isinstance(v, list)]
            data = lists[0] if lists else [{"context_id": k, **v} for k, v in data.items()]
        return pd.json_normalize(data)
    if path.suffix == ".csv":
        return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return pd.read_excel(path, dtype=str, keep_default_na=False)


def chu(value):
    return value if isinstance(value, str) else "" if value is None or value != value else str(value)


def ds_anh(value):
    if isinstance(value, str) and value.strip().startswith("["):
        value = json.loads(value.replace("'", '"'))
    if isinstance(value, str):
        value = re.split(r"[;|\n]", value)
    return [v.strip() for v in value if v and v.strip()] if isinstance(value, list) else []


def mo_duoc(path):
    try:
        with Image.open(path) as im:
            im.convert("RGB")
        return True
    except Exception as loi:
        print(f"ẢNH HỎNG, bỏ qua: {path} ({loi})")
        return False


nguon, ra = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
files = [nguon] if nguon.is_file() else [f for f in sorted(nguon.rglob("*")) if f.suffix in {".jsonl", ".json", ".csv", ".xlsx"}
                                         and "submission" not in f.name.lower() and not f.name.startswith(".")]
if len(files) != 1:
    sys.exit(f"Cần đúng 1 file context, thấy {[str(f) for f in files]}. Truyền thẳng đường dẫn file.")
goc = nguon if nguon.is_dir() else nguon.parent
bang = doc(files[0])
gon = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())  # noqa: E731
co = {gon(c): c for c in bang.columns}
chon = {ten: next((co[gon(c)] for c in ds if gon(c) in co), None) for ten, ds in COT.items()}
print("File:", files[0], "\nCác cột trong đề:", list(bang.columns), "\nĐANG DÙNG:")
for ten, cot in chon.items():
    print(f"  {ten:12} <- {cot or 'KHÔNG TÌM THẤY'}")
if not chon["context_id"] or not chon["root_text"]:
    sys.exit("Thiếu cột bắt buộc: sửa COT ở đầu file.")

anh_co = [p for p in goc.rglob("*") if p.suffix.lower() in DUOI_ANH]
theo_ten = {p.name: p for p in anh_co}
thieu, da_dung, dong = set(), set(), []
for _, r in bang.iterrows():
    o = {"context_id": chu(r[chon["context_id"]])}
    for ben in ("root", "parent"):
        cot = chon[f"{ben}_text"]
        o[f"{ben}_text"] = chu(r[cot]) if cot else ""
        o[f"{ben}_image"] = []
        for p in ds_anh(r[chon[f"{ben}_image"]]) if chon[f"{ben}_image"] else []:
            that = files[0].parent / p
            that = that if that.is_file() else theo_ten.get(Path(p).name)
            if that is None:
                thieu.add(p)
                continue
            da_dung.add(that.resolve())
            if mo_duoc(that):
                o[f"{ben}_image"].append(str(that.resolve()))
    dong.append(o)

ra.mkdir(parents=True, exist_ok=True)
(ra / "contexts.jsonl").write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in dong) + "\n", encoding="utf-8")
print(f"\nSố context: {len(dong)} (đề ghi 100), mã khác nhau: {len({o['context_id'] for o in dong})}")
print(f"Có ảnh bài gốc: {sum(bool(o['root_image']) for o in dong)} | có parent: {sum(bool(o['parent_text'] or o['parent_image']) for o in dong)}")
print(f"Context rỗng: {sum(not any(o[k] for k in o if k != 'context_id') for o in dong)}")
print(f"Ảnh thiếu: {len(thieu)} {sorted(thieu)[:5]}")
print(f"Ảnh trong đề không được dùng: {len({p.resolve() for p in anh_co} - da_dung)}/{len(anh_co)}")
for o in dong[:3]:
    print(json.dumps(o, ensure_ascii=False, indent=2))
print("Đã ghi", ra / "contexts.jsonl")
```
