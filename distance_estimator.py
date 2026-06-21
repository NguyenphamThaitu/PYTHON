# -*- coding: utf-8 -*-
"""
distance_estimator.py
----------------------
Module chịu trách nhiệm "ước lượng khoảng cách" và "xác định hướng" của vật cản
dựa trên kích thước và vị trí của bounding box (khung chữ nhật bao quanh vật thể)
mà model YOLO trả về.

Nguyên lý:
- Camera thường (không phải camera depth) không đo được khoảng cách thực (mét).
- Tuy nhiên, theo nguyên lý phối cảnh (perspective), vật cản ở GẦN ống kính
  sẽ chiếm DIỆN TÍCH LỚN hơn trong khung hình so với vật cản ở XA.
- Do đó, ta dùng tỉ lệ (diện tích bounding box / diện tích khung hình) làm
  một "khoảng cách tương đối" (relative proximity), đủ dùng để cảnh báo
  mức độ nguy hiểm (rất gần / gần / xa) cho người dùng.

Đây là một phương pháp ước lượng đơn giản, phù hợp với đồ án môn học cơ bản.
Trong phần "Hướng phát triển" của báo cáo, có thể đề xuất nâng cấp bằng
camera stereo hoặc cảm biến độ sâu (depth sensor) để đo khoảng cách chính xác hơn.
"""

from config import (
    NEAR_AREA_RATIO,
    MEDIUM_AREA_RATIO,
    LEFT_REGION_RATIO,
    RIGHT_REGION_RATIO,
)


def estimate_proximity(box_area: float, frame_area: float) -> str:
    """
    Ước lượng mức độ gần của vật cản dựa trên tỉ lệ diện tích.

    Tham số:
        box_area (float): diện tích bounding box (pixel^2)
        frame_area (float): diện tích toàn khung hình (pixel^2)

    Trả về:
        str: một trong 3 mức "near" (rất gần), "medium" (gần), "far" (xa)
    """
    ratio = box_area / frame_area

    if ratio >= NEAR_AREA_RATIO:
        return "near"
    elif ratio >= MEDIUM_AREA_RATIO:
        return "medium"
    else:
        return "far"


def estimate_direction(box_center_x: float, frame_width: int) -> str:
    """
    Xác định hướng của vật cản so với người dùng (trái / giữa / phải)
    dựa trên vị trí tâm bounding box theo chiều ngang.

    Tham số:
        box_center_x (float): tọa độ x của tâm bounding box (pixel)
        frame_width (int): độ rộng khung hình (pixel)

    Trả về:
        str: một trong 3 giá trị "left", "center", "right"
    """
    relative_x = box_center_x / frame_width

    if relative_x < LEFT_REGION_RATIO:
        return "left"
    elif relative_x > RIGHT_REGION_RATIO:
        return "right"
    else:
        return "center"


def proximity_to_vietnamese(level: str) -> str:
    """Chuyển mức độ gần (near/medium/far) sang cụm từ tiếng Việt để đọc cảnh báo."""
    mapping = {
        "near": "rất gần, nguy hiểm",
        "medium": "phía trước",
        "far": "ở xa",
    }
    return mapping.get(level, "")


def direction_to_vietnamese(direction: str) -> str:
    """Chuyển hướng (left/center/right) sang cụm từ tiếng Việt để đọc cảnh báo."""
    mapping = {
        "left": "bên trái",
        "center": "phía trước",
        "right": "bên phải",
    }
    return mapping.get(direction, "")
