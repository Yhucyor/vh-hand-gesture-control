import math

from config import DEAD_ZONE_RATIO, DEFAULT_STOP_CM, MIN_FRAMES, RELEASE_MARGIN_CM


def get_auto_command(error_x, w, count):
    """Chọn hướng sau khi đã kiểm tra khoảng cách trong update()."""
    if (error_x is None or count < MIN_FRAMES or not math.isfinite(error_x)
            or not math.isfinite(w) or w <= 0 or abs(error_x) > w / 2):
        return "S"
    if error_x < -w * DEAD_ZONE_RATIO:
        return "L"
    if error_x > w * DEAD_ZONE_RATIO:
        return "R"
    return "F"


class AutoController:
    def __init__(self, stop_cm=DEFAULT_STOP_CM):
        if not math.isfinite(stop_cm) or stop_cm <= 0:
            raise ValueError("Nguong dung phai la so duong.")
        self.stop_cm = stop_cm
        self.reset()

    def reset(self):
        self.paused = False
        self.arrived = False
        self.near = False
        self.count = 0
        self.arrival_count = 0

    def update(self, error_x, w, z_cm, late=False):
        """Mỗi khung hình trả về một cặp (lệnh, lý do)."""
        if self.paused:
            return "S", "PAUSED"
        if self.arrived:
            return "S", "ARRIVED"

        # Mất dữ liệu thì không dùng lại kết quả của khung hình trước.
        if late or error_x is None or not math.isfinite(error_x) or (
                not math.isfinite(w) or w <= 0 or abs(error_x) > w / 2):
            self.count = self.arrival_count = 0
            return "S", "FRAME_DELAY" if late else "NO_TARGET"
        if z_cm is None or not math.isfinite(z_cm) or z_cm <= 0:
            self.count = self.arrival_count = 0
            return "S", "INVALID_Z"

        # Dừng ngay khi gần, kể cả khi đang lệch trái hoặc phải.
        if z_cm <= self.stop_cm:
            self.near = True
            self.count = 0
            if abs(error_x) > w * DEAD_ZONE_RATIO:
                self.arrival_count = 0
                return "S", "NEAR_OFF_CENTER"
            self.arrival_count += 1
            if self.arrival_count >= MIN_FRAMES:
                self.arrived = True
                return "S", "ARRIVED"
            return "S", "CHECK_ARRIVAL"

        # Tránh lặp F/S khi Z dao động quanh ngưỡng dừng.
        self.arrival_count = 0
        if self.near and z_cm <= self.stop_cm + RELEASE_MARGIN_CM:
            self.count = 0
            return "S", "HOLD_NEAR"

        self.count = min(self.count + 1, MIN_FRAMES)
        command = get_auto_command(error_x, w, self.count)
        if command == "S":
            return "S", "CONFIRM_ID"
        self.near = False
        return command, {"L": "LEFT", "R": "RIGHT", "F": "FORWARD"}[command]
