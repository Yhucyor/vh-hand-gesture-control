import math

import cv2

from config import MODEL_PATH
from .gesture import FINGERS, cal_angle, get_hand_pattern


def create_detector():
    import mediapipe as mp

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Thieu model {MODEL_PATH}")
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)


def hand_detector(frame, detector, timestamp_ms):
    import mediapipe as mp

    img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Đóng gói ảnh thành kiểu MediaPipe để sử dụng.
    img_mediapipe = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=img_rgb,
    )

    result = detector.detect_for_video(
        img_mediapipe,
        timestamp_ms
    )
    return result


def draw_hand(frame, points, details):
    pixels = [(int(x), int(y)) for x, y in points]
    xs, ys = zip(*pixels)
    cv2.rectangle(frame, (min(xs)-16, min(ys)-16), (max(xs)+16, max(ys)+16),
                  (220, 95, 255), 2)
    for chain in ((0, 1, 2, 3, 4), (0, 5, 9, 13, 17, 0), *FINGERS):
        for a, b in zip(chain, chain[1:]):
            cv2.line(frame, pixels[a], pixels[b], (245, 245, 245), 2, cv2.LINE_AA)
    for i, (x, y) in enumerate(pixels):
        cv2.circle(frame, (x, y), 4, (30, 40, 255), -1)
        if details:
            cv2.putText(frame, str(i), (x+4, y-5), cv2.FONT_HERSHEY_SIMPLEX,
                        0.4, (0, 255, 255), 1, cv2.LINE_AA)


def show_angles(frame, points, pattern):
    def angle(a, b, c):
        value = cal_angle(points[a], points[b], points[c])
        return "--" if value is None else f"{value:.0f}"

    rows = [f"Cai    IP {angle(2, 3, 4)}"]
    for name, (a, b, c, d) in zip(("Tro", "Giua", "Ap ut", "Ut"), FINGERS):
        rows.append(f"{name:<6} PIP {angle(a, b, c)}   DIP {angle(b, c, d)}")
    for i, row in enumerate(rows):
        state = {1: "Duoi", 0: "Gap", None: "?"}[pattern[i]]
        line = row + "   " + state
        for color, thickness in [((10, 10, 10), 3), ((0, 245, 255), 1)]:
            cv2.putText(frame, line, (10, 23 + i * 21), cv2.FONT_HERSHEY_SIMPLEX,
                        0.46, color, thickness, cv2.LINE_AA)


def read_manual(frame, detector, timestamp, details):
    h, w = frame.shape[:2]
    hands = hand_detector(frame, detector, timestamp).hand_landmarks
    pattern = None
    for hand in hands:
        points = [(p.x * w, p.y * h) for p in hand]
        if len(points) != 21 or not all(math.isfinite(x) and math.isfinite(y) for x, y in points):
            continue
        draw_hand(frame, points, details)
        if len(hands) == 1:
            pattern = get_hand_pattern(hand, w, h)
            if details:
                show_angles(frame, points, pattern)

    bits = "-----" if pattern is None else "".join("?" if v is None else str(v) for v in pattern)
    info = f"Hands {len(hands)}   |   Pattern {bits}   |   I: Chi tiet"
    return {"hands": len(hands), "pattern": pattern}, info
