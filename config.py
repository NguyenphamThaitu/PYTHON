# -*- coding: utf-8 -*-
"""
config.py
---------
File chứa các thông số cấu hình chung cho toàn bộ đồ án.
Việc tách cấu hình ra file riêng giúp dễ chỉnh sửa, dễ trình bày trong báo cáo
(phần "Thiết kế hệ thống / Tham số hệ thống").
"""

# ===================== CẤU HÌNH CAMERA =====================
CAMERA_INDEX = 0          # 0 = webcam mặc định của laptop. Nếu có nhiều camera, thử 1, 2...
FRAME_WIDTH = 640         # Độ rộng khung hình xử lý (giảm để tăng tốc độ xử lý)
FRAME_HEIGHT = 480        # Độ cao khung hình xử lý

# ===================== CẤU HÌNH MODEL AI =====================
# YOLOv8n (nano) là bản nhẹ nhất, phù hợp chạy real-time trên CPU laptop.
# Khi chạy lần đầu, thư viện ultralytics sẽ tự động tải file model này (~6MB).
MODEL_NAME = "yolov8n.pt"

# Ngưỡng tin cậy: chỉ chấp nhận vật thể được phát hiện với độ tin cậy >= giá trị này
CONFIDENCE_THRESHOLD = 0.45

# ===================== CẤU HÌNH TỐI ƯU HIỆU NĂNG (FPS) =====================
# Kích thước ảnh đưa vào model YOLO để suy luận (inference).
# Đây là yếu tố ảnh hưởng MẠNH NHẤT đến tốc độ xử lý: ảnh nhỏ hơn -> chạy nhanh
# hơn rất nhiều (giảm theo bậc 2), nhưng có thể bỏ lỡ vật thể nhỏ/ở xa.
# Trên CPU laptop thường: 320 chạy mượt, 416 vừa phải, 640 khá chậm (>1s/frame
# với máy yếu). Nên bắt đầu với 320 rồi tăng dần nếu máy còn dư hiệu năng.
INFERENCE_IMG_SIZE = 320

# Bỏ qua N-1 frame, chỉ chạy AI trên 1/N frame thực tế đọc được từ webcam.
# Ví dụ DETECT_EVERY_N_FRAMES = 2 nghĩa là: cứ 2 frame thì xử lý AI 1 lần,
# frame còn lại dùng lại kết quả của lần phát hiện gần nhất (chỉ để hiển thị).
# Cách này giúp video hiển thị mượt hơn dù model AI chạy chậm hơn FPS camera.
DETECT_EVERY_N_FRAMES = 2

# ===================== CẤU HÌNH ƯỚC LƯỢNG KHOẢNG CÁCH =====================
# Hệ thống không dùng camera depth, nên ta ước lượng "độ gần" dựa trên
# tỉ lệ diện tích bounding box so với diện tích khung hình.
# Vật cản chiếm tỉ lệ diện tích khung hình càng lớn => được coi là càng gần.
NEAR_AREA_RATIO = 0.18      # >= ngưỡng này => "rất gần" (nguy hiểm, cần cảnh báo gấp)
MEDIUM_AREA_RATIO = 0.07    # >= ngưỡng này (và < NEAR) => "gần"
# Nhỏ hơn MEDIUM_AREA_RATIO => "xa" (chỉ thông báo nhẹ hoặc bỏ qua)

# ===================== CẤU HÌNH VÙNG HƯỚNG (TRÁI / GIỮA / PHẢI) =====================
# Chia khung hình theo chiều ngang thành 3 vùng để xác định hướng vật cản
# so với người dùng, giúp đưa ra cảnh báo định hướng (trái/giữa/phải).
LEFT_REGION_RATIO = 1 / 3
RIGHT_REGION_RATIO = 2 / 3

# ===================== CẤU HÌNH CẢNH BÁO BẰNG GIỌNG NÓI =====================
# Khoảng thời gian tối thiểu (giây) giữa 2 lần đọc cảnh báo cho CÙNG một loại vật cản.
ALERT_COOLDOWN_SECONDS = 3.0   # vật ở mức "medium" (gần vừa)
NEAR_COOLDOWN_SECONDS  = 1.0   # vật ở mức "near" (rất gần/nguy hiểm) — cần cảnh báo nhanh hơn

# Tốc độ đọc (words per minute) của giọng nói tổng hợp (TTS)
TTS_RATE = 170
TTS_VOLUME = 1.0

# Tốc độ cho SAPI (Windows OneCore voices): thang -10 đến 10, 0 = bình thường, 1 = hơi nhanh
TTS_SAPI_RATE = 1

# ID của giọng đọc muốn dùng (offline, lấy từ pyttsx3).
# Mặc định để None -> hệ thống sẽ TỰ ĐỘNG dò giọng tiếng Việt có sẵn trên máy.
# Nếu bạn đã chạy "python list_voices.py" và tìm thấy giọng mong muốn, copy
# giá trị "id" của giọng đó vào đây để ép hệ thống luôn dùng đúng giọng ấy.
# Ví dụ trên Windows (nếu đã cài Vietnamese voice pack), giá trị có thể giống:
#   PREFERRED_VOICE_ID = r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_VI-VN_AN_11.0"
PREFERRED_VOICE_ID = None

# ===================== DANH SÁCH NHÃN ƯU TIÊN (TÙY CHỌN) =====================
# YOLOv8n mặc định được train trên bộ dữ liệu COCO (80 loại vật thể).
# Ta dịch một số nhãn phổ biến sang tiếng Việt để đọc cảnh báo tự nhiên hơn.
LABEL_VI = {
    "person": "người",
    "bicycle": "xe đạp",
    "car": "ô tô",
    "motorcycle": "xe máy",
    "bus": "xe buýt",
    "truck": "xe tải",
    "traffic light": "đèn giao thông",
    "fire hydrant": "trụ cứu hỏa",
    "stop sign": "biển báo dừng",
    "bench": "ghế băng",
    "chair": "ghế",
    "couch": "ghế sofa",
    "potted plant": "chậu cây",
    "dining table": "bàn",
    "tv": "màn hình tivi",
    "laptop": "laptop",
    "door": "cửa",
    "backpack": "cặp balo",
    "handbag": "túi xách",
    "suitcase": "vali",
    "dog": "con chó",
    "cat": "con mèo",
    "bottle": "chai nước",
    "stairs": "cầu thang",
}
