# Đồ án: Hệ thống phát hiện vật cản hỗ trợ người khiếm thị

Hệ thống dùng webcam của laptop + AI (YOLOv8) để phát hiện vật cản theo thời
gian thực, ước lượng độ gần và hướng của vật cản, rồi cảnh báo cho người dùng
bằng giọng nói tiếng Việt.

## 1. Cấu trúc đồ án

```
obstacle_detector/
├── main.py                 # Chương trình chính, chạy file này
├── config.py                # Toàn bộ thông số cấu hình (camera, model, ngưỡng...)
├── distance_estimator.py    # Module ước lượng khoảng cách & hướng vật cản
├── voice_alert.py           # Module phát cảnh báo bằng giọng nói (TTS)
├── requirements.txt         # Danh sách thư viện cần cài
└── README.md                # File hướng dẫn này
```

## 2. Nguyên lý hoạt động

1. Webcam liên tục chụp từng khung hình (frame).
2. Mỗi khung hình được đưa qua model **YOLOv8n** (model AI object detection,
   được huấn luyện sẵn trên bộ dữ liệu COCO với 80 loại vật thể: người, xe,
   ghế, bàn, chó, mèo...).
3. Với mỗi vật thể phát hiện được, hệ thống:
   - Ước lượng **độ gần** dựa trên tỉ lệ diện tích bounding box / diện tích
     khung hình (vật chiếm diện tích lớn => gần ống kính hơn).
   - Ước lượng **hướng** (trái / giữa / phải) dựa trên vị trí tâm bounding box.
4. Nếu vật cản đủ gần, hệ thống đọc cảnh báo bằng giọng nói, ví dụ:
   *"người phía trước, rất gần, nguy hiểm"*.
5. Đồng thời hiển thị khung hình có vẽ khung nhận diện (màu đỏ/vàng/xanh
   tương ứng mức độ nguy hiểm) để phục vụ demo/báo cáo.

## 3. Cài đặt

Yêu cầu: Python 3.9 trở lên, máy có webcam.

```bash
# 1. Tạo môi trường ảo (khuyến nghị)
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS/Linux

# 2. Cài thư viện
pip install -r requirements.txt
```

Lưu ý:
- Lần đầu chạy, thư viện `ultralytics` sẽ tự động tải file model
  `yolov8n.pt` (~6MB) từ Internet, cần có kết nối mạng.
- Trên Linux, nếu `pyttsx3` báo lỗi không có driver giọng nói, cài thêm:
  `sudo apt-get install espeak`

## 4. Chạy đồ án

```bash
python main.py
```

- Cửa sổ video sẽ hiện lên, có khung nhận diện vật thể.
- Hệ thống tự động đọc cảnh báo khi có vật cản gần.
- Nhấn phím **q** để thoát.

## 5. Tùy chỉnh

Tất cả thông số quan trọng đều nằm trong `config.py`, ví dụ:

| Thông số | Ý nghĩa |
|---|---|
| `CAMERA_INDEX` | Chọn camera (0 nếu chỉ có 1 webcam) |
| `CONFIDENCE_THRESHOLD` | Độ tin cậy tối thiểu để chấp nhận 1 phát hiện |
| `NEAR_AREA_RATIO`, `MEDIUM_AREA_RATIO` | Ngưỡng tỉ lệ diện tích để xác định mức độ gần |
| `ALERT_COOLDOWN_SECONDS` | Thời gian chờ giữa 2 lần cảnh báo cùng loại |
| `LABEL_VI` | Từ điển dịch tên vật thể sang tiếng Việt |
| `INFERENCE_IMG_SIZE` | Kích thước ảnh đưa vào model AI (càng nhỏ càng nhanh) |
| `DETECT_EVERY_N_FRAMES` | Số frame bỏ qua giữa 2 lần chạy AI (tăng để chạy mượt hơn) |

## 6. Xử lý khi FPS thấp / chương trình bị giật, chậm

Nếu chạy `main.py` mà thấy hình ảnh giật, FPS hiển thị thấp (dưới 5-10), hãy
thử lần lượt các cách sau trong `config.py`:

1. **Giảm `INFERENCE_IMG_SIZE`**: đổi từ `320` xuống `256` hoặc `224`. Đây là
   cách hiệu quả nhất vì tốc độ model AI giảm theo bậc 2 so với kích thước ảnh.
2. **Tăng `DETECT_EVERY_N_FRAMES`**: đổi từ `2` lên `3` hoặc `4` để chạy AI ít
   thường xuyên hơn, video hiển thị vẫn mượt vì khung hình vẫn được đọc liên tục.
3. **Kiểm tra GPU**: khi chạy, terminal sẽ in ra dòng `[INFO] Phát hiện GPU...`
   hoặc `...sẽ dùng CPU`. Nếu máy có GPU NVIDIA nhưng vẫn báo dùng CPU, có thể
   PyTorch bạn cài là bản CPU-only. Cài lại bản hỗ trợ GPU theo hướng dẫn tại
   https://pytorch.org/get-started/locally/ (chọn đúng phiên bản CUDA của máy).
4. **Đóng các ứng dụng nặng khác** đang chạy song song (Chrome nhiều tab, IDE
   nặng...) để dành tài nguyên CPU cho chương trình.
5. Nếu máy quá yếu, có thể đổi `MODEL_NAME` trong `config.py` thử các model nhỏ
   hơn nữa (YOLOv8n đã là nhỏ nhất trong dòng YOLOv8, khó giảm thêm; lúc này
   ưu tiên giải pháp 1 và 2).

## 7. Cài giọng tiếng Việt offline (để cảnh báo nghe chuẩn hơn)

`pyttsx3` không tự có giọng tiếng Việt — nó dùng giọng do hệ điều hành cung
cấp. Mặc định, hệ thống sẽ tự dò xem máy có giọng tiếng Việt nào không (xem
`voice_alert.py`), nhưng nếu máy chưa cài, bạn cần cài thêm:

**Windows 10/11:**
1. Vào `Settings > Time & Language > Language & region`.
2. Bấm `Add a language`, chọn `Tiếng Việt`, cài đặt.
3. Vào `Settings > Time & Language > Speech`, kiểm tra mục giọng đọc đã có
   `Vietnamese` hay chưa; nếu chưa, bấm vào để tải voice pack (cần Internet
   một lần để tải, sau đó dùng offline được).
4. Chạy lại `python list_voices.py` (file đi kèm) để xác nhận giọng tiếng
   Việt đã xuất hiện và lấy đúng `id` của giọng đó.
5. (Tùy chọn) copy `id` đó vào `PREFERRED_VOICE_ID` trong `config.py` để ép
   hệ thống luôn dùng đúng giọng này.

**macOS:**
1. Vào `System Settings > Accessibility > Spoken Content`.
2. Chọn `System Voice > Manage Voices`, tìm `Vietnamese`, tải về.
3. Chạy `python list_voices.py` để kiểm tra và lấy `id`.

**Linux (espeak):**
- Chạy `espeak --voices` để xem có dòng `vi` (Vietnamese) hay không.
- Lưu ý: giọng tiếng Việt của espeak vẫn nghe khá "robot", không thật sự tự
  nhiên như Windows/macOS, vì espeak là synthesizer dạng formant đơn giản.

**Lưu ý quan trọng:** dù cài giọng tiếng Việt offline, chất lượng vẫn không
tự nhiên bằng các dịch vụ TTS thần kinh (neural TTS) như Google TTS hay
Microsoft Edge TTS — nhưng các dịch vụ đó cần kết nối Internet khi đọc. Nếu
sau này muốn nâng cấp chất lượng giọng và có Internet ổn định, có thể đề xuất
trong báo cáo hướng phát triển: tích hợp Edge-TTS hoặc gTTS thay cho pyttsx3.

## 8. Hạn chế và hướng phát triển (gợi ý viết báo cáo)

**Hạn chế:**
- Ước lượng khoảng cách dựa trên diện tích bounding box là tương đối, không
  chính xác bằng đơn vị mét, và phụ thuộc vào kích thước thật của vật thể
  (ví dụ một chiếc ô tô ở xa vẫn có thể to hơn một cái ghế ở gần).
- Chỉ phát hiện được 80 loại vật thể có trong bộ dữ liệu COCO mà YOLOv8n được
  huấn luyện, có thể chưa nhận diện một số vật cản đặc thù (ví dụ: hố ga, bậc
  thang nhỏ, dây điện...).
- Hiệu năng (FPS) phụ thuộc vào cấu hình laptop (CPU/GPU).

**Hướng phát triển:**
- Dùng camera stereo hoặc cảm biến độ sâu (depth sensor, LiDAR) để đo
  khoảng cách thực tế chính xác hơn.
- Kết hợp thêm cảm biến siêu âm/hồng ngoại để bổ trợ cho các vật cản ở thấp
  (vỉa hè, bậc thang) mà camera khó phát hiện.
- Huấn luyện lại (fine-tune) model trên bộ dữ liệu riêng, bổ sung các loại
  vật cản đặc thù tại Việt Nam.
- Đóng gói thành thiết bị đeo được (wearable) chạy trên Raspberry Pi/Jetson
  Nano, tích hợp tai nghe xương (bone conduction) để không che tai người dùng.
