import time
import threading
import queue as _queue
import cv2
import torch
from ultralytics import YOLO

from config import (
    CAMERA_INDEX,
    FRAME_WIDTH,
    FRAME_HEIGHT,
    MODEL_NAME,
    CONFIDENCE_THRESHOLD,
    INFERENCE_IMG_SIZE,
    LABEL_VI,
)
from distance_estimator import (
    estimate_proximity,
    estimate_direction,
    proximity_to_vietnamese,
    direction_to_vietnamese,
)
from voice_alert import VoiceAlertManager


class AsyncDetector:
    """
    Chạy YOLO inference trên thread nền để không block luồng hiển thị video.

    - submit_frame(): gửi frame mới nhất để xử lý; nếu thread vẫn đang bận,
      frame cũ chưa kịp xử lý bị bỏ — luôn ưu tiên frame mới nhất.
    - get_latest_detections(): trả về kết quả detection gần nhất (thread-safe).
    """

    def __init__(self, model, device: str):
        self._model = model
        self._device = device
        self._frame_queue = _queue.Queue(maxsize=1)
        self._detections_lock = threading.Lock()
        self._latest_detections = []
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def submit_frame(self, frame):
        """Gửi frame mới. Bỏ frame cũ nếu chưa kịp xử lý để không bị trễ."""
        try:
            self._frame_queue.get_nowait()
        except _queue.Empty:
            pass
        self._frame_queue.put(frame.copy())

    def get_latest_detections(self):
        with self._detections_lock:
            return list(self._latest_detections)

    def _run(self):
        while True:
            frame = self._frame_queue.get()
            detections = _detect_objects(self._model, frame, self._device)
            with self._detections_lock:
                self._latest_detections = detections


def translate_label(label_en: str) -> str:
    return LABEL_VI.get(label_en, label_en)


def get_box_color(proximity: str):
    if proximity == "near":
        return (0, 0, 255)
    elif proximity == "medium":
        return (0, 255, 255)
    else:
        return (0, 255, 0)


def get_device() -> str:
    if torch.cuda.is_available():
        print(f"[INFO] Phát hiện GPU: {torch.cuda.get_device_name(0)} -> dùng GPU.")
        return "cuda"
    print("[INFO] Không có GPU -> dùng CPU.")
    return "cpu"


def _detect_objects(model, frame, device: str):
    """Chạy YOLO trên 1 frame, trả về list dict mô tả từng vật thể."""
    results = model(
        frame,
        conf=CONFIDENCE_THRESHOLD,
        imgsz=INFERENCE_IMG_SIZE,
        device=device,
        verbose=False,
    )[0]

    detections = []
    for box in results.boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        class_id = int(box.cls[0])
        label_en = model.names[class_id]
        confidence = float(box.conf[0])
        detections.append({
            "box": (x1, y1, x2, y2),
            "label_en": label_en,
            "confidence": confidence,
        })
    return detections


def process_detections(detections, frame, frame_width, frame_height, voice_alert):
    """Ước lượng khoảng cách/hướng, phát cảnh báo, vẽ bounding box."""
    frame_area = frame_width * frame_height

    for det in detections:
        x1, y1, x2, y2 = det["box"]
        label_en = det["label_en"]
        confidence = det["confidence"]

        box_area = (x2 - x1) * (y2 - y1)
        box_center_x = (x1 + x2) / 2

        proximity = estimate_proximity(box_area, frame_area)
        direction = estimate_direction(box_center_x, frame_width)

        if proximity in ("near", "medium"):
            label_vi = translate_label(label_en)
            proximity_vi = proximity_to_vietnamese(proximity)
            direction_vi = direction_to_vietnamese(direction)

            message = f"{label_vi} {direction_vi}, {proximity_vi}"
            alert_key = f"{label_en}_{direction}"

            # near -> urgent=True: cảnh báo ngay, giọng ngắt cảnh báo cũ nếu đang nói
            voice_alert.maybe_alert(alert_key, message, urgent=(proximity == "near"))

        color = get_box_color(proximity)
        cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)

        display_text = f"{label_en} {confidence:.2f} [{proximity}/{direction}]"
        cv2.putText(
            frame, display_text,
            (int(x1), max(int(y1) - 10, 15)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2,
        )


def main():
    device = get_device()

    print("[INFO] Đang tải model YOLOv8...")
    model = YOLO(MODEL_NAME)

    print("[INFO] Đang khởi tạo webcam...")
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        print("[LỖI] Không thể mở webcam. Kiểm tra CAMERA_INDEX trong config.py")
        return

    voice_alert = VoiceAlertManager()
    detector = AsyncDetector(model, device)

    voice_alert.maybe_alert("system_start", "Hệ thống đã sẵn sàng", urgent=False)
    print("[INFO] Hệ thống đang chạy. Nhấn 'q' để thoát.")

    prev_time = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[LỖI] Không đọc được frame từ webcam.")
            break

        frame_height, frame_width = frame.shape[:2]

        # Gửi frame mới nhất cho detector thread (không block)
        detector.submit_frame(frame)

        # Lấy kết quả detection mới nhất để cảnh báo + vẽ ngay
        detections = detector.get_latest_detections()
        process_detections(detections, frame, frame_width, frame_height, voice_alert)

        current_time = time.time()
        fps = 1.0 / (current_time - prev_time) if current_time != prev_time else 0.0
        prev_time = current_time
        cv2.putText(
            frame,
            f"FPS: {fps:.1f}  |  Device: {device}",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2,
        )

        cv2.imshow("He thong phat hien vat can cho nguoi mu - Nhan 'q' de thoat", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("[INFO] Người dùng yêu cầu thoát.")
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
