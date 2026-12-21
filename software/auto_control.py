"""Task 6 - Mô phỏng bám ArUco ID 7 và dừng theo độ sâu Z trên PC.

Đặt cùng thư mục với aruco.py và aruco_distance.py. Ví dụ ở software/
    python software/auto_control.py --test
    python software/auto_control.py --params "$params" --marker-mm 45 --stop-cm 30

Space giữ dừng, N bắt đầu lượt mới, Q hoặc Esc thoát.
Chưa gửi lệnh HC-05 và chưa kiểm tra vật cản. Z tính từ camera.
"""

import argparse
import math
import time

TARGET_ID = 7
MIN_FRAMES = 3
DEAD_ZONE_RATIO = 0.05
DEFAULT_STOP_CM = 30.0
RELEASE_MARGIN_CM = 3.0
MAX_GAP_S = 0.5
WINDOW = "Task 6 - Auto Control (PC demo)"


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


def draw_command(frame, controller, command, state, z_text):
    import cv2

    h, w = frame.shape[:2]
    for sign in (-1, 1):
        x = round(w * (0.5 + sign * DEAD_ZONE_RATIO))
        cv2.line(frame, (x, 0), (x, h - 1), (0, 165, 255), 1)

    label = f"DEMO  {command}  |  {state}"
    if state in ("CONFIRM_ID", "CHECK_ARRIVAL"):
        count = controller.count if state == "CONFIRM_ID" else controller.arrival_count
        label += f"  {count}/{MIN_FRAMES}"

    view = cv2.copyMakeBorder(frame, 0, 88, 0, 0, cv2.BORDER_CONSTANT, value=(35, 27, 19))
    color = (0, 190, 255) if command == "S" else (110, 255, 140)
    lines = [label, f"ID {TARGET_ID}  |  Z: {z_text}  |  Dung: {controller.stop_cm:g} cm",
             "Space: Dung   N: Luot moi   Q: Thoat"]
    for i, line in enumerate(lines):
        cv2.putText(view, line, (12, h + 24 + i * 26), cv2.FONT_HERSHEY_SIMPLEX,
                    min(0.58, w / 940), color if i == 0 else (230, 230, 230),
                    2 if i == 0 else 1, cv2.LINE_AA)
    return view


def run_camera(args):
    import cv2
    if __package__:
        from . import aruco, aruco_distance
    else:
        import aruco
        import aruco_distance

    matrix, dist, size = aruco_distance.load_params(args.params)
    if len(size) != 2 or any(not math.isfinite(n) or n <= 0 for n in size):
        raise ValueError("Kich thuoc anh hieu chuan khong hop le.")
    controller = AutoController(args.stop_cm)
    detector = aruco.create_detector()
    cam = cv2.VideoCapture(args.camera)
    last_result = None
    previous = None
    opened = False
    try:
        if not cam.isOpened():
            raise SystemExit("S - Khong mo duoc camera. Hay dong cua so Task 5.")
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
        print(f"PC DEMO | ID {TARGET_ID} | Canh {args.marker_mm:g} mm | Dung {args.stop_cm:g} cm")
        while True:
            start = time.monotonic()
            ok, frame = cam.read()
            if not ok or frame is None:
                raise SystemExit("S - Khong doc duoc camera.")
            h, w = frame.shape[:2]
            if (w, h) != size:
                raise SystemExit(f"S - Camera {w}x{h} khac anh hieu chuan {size}.")

            corners, ids = aruco.detect_aruco(frame, detector)
            points = aruco.find_target(corners, ids, TARGET_ID)
            error_x = z_cm = None
            if points is not None:
                cx, _ = aruco.get_center(points)
                error_x = aruco.get_offset(cx, w)
                try:
                    z_cm = aruco_distance.solve_z_cm(points, args.marker_mm, matrix, dist)
                except (cv2.error, ValueError):
                    z_cm = None

            now = time.monotonic()
            late = now - (previous if previous is not None else start) > MAX_GAP_S
            previous = now
            command, state = controller.update(error_x, w, z_cm, late)
            z_text = f"{z_cm:.1f} cm" if z_cm is not None and math.isfinite(z_cm) and z_cm > 0 else "--"
            if (command, state) != last_result:
                print(f"{command} | {state} | Z: {z_text}", flush=True)
                last_result = (command, state)

            aruco.draw_aruco(frame, corners, ids, points)
            view = draw_command(frame, controller, command, state, z_text)
            cv2.imshow(WINDOW, view)
            opened = True
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27) or cv2.getWindowProperty(
                    WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == ord(" "):
                controller.paused = True
            elif key in (ord("n"), ord("N")):
                controller.reset()
                last_result = None
    finally:
        cam.release()
        if opened:
            cv2.destroyAllWindows()
        print("S | END - Da dung mo phong.")


def run_test():
    # Thử theo chuỗi khung hình liên tiếp. Không cần webcam hoặc file .npz.
    controller = AutoController(stop_cm=30)
    total = 0

    def check(x, z, expected, late=False):
        nonlocal total
        result = controller.update(x, 640, z, late)
        if result != expected:
            raise AssertionError(f"Test {total+1}: x={x}, z={z}, can {expected}, nhan {result}")
        total += 1

    def confirm():
        check(0, 50, ("S", "CONFIRM_ID"))
        check(0, 50, ("S", "CONFIRM_ID"))
        check(0, 50, ("F", "FORWARD"))

    check(None, None, ("S", "NO_TARGET"))
    confirm()
    check(-33, 50, ("L", "LEFT"))
    check(-32, 50, ("F", "FORWARD"))
    check(32, 50, ("F", "FORWARD"))
    check(33, 50, ("R", "RIGHT"))
    check(None, None, ("S", "NO_TARGET"))
    confirm()
    check(0, 50, ("S", "FRAME_DELAY"), late=True)
    confirm()
    for z in (None, 0, -1, math.nan, math.inf):
        check(0, z, ("S", "INVALID_Z"))
    confirm()
    check(-45, 27, ("S", "NEAR_OFF_CENTER"))
    check(0, 33, ("S", "HOLD_NEAR"))
    confirm()
    check(0, 30, ("S", "CHECK_ARRIVAL"))
    check(0, 31, ("S", "HOLD_NEAR"))
    check(0, 29, ("S", "CHECK_ARRIVAL"))
    check(None, None, ("S", "NO_TARGET"))
    check(0, 29, ("S", "CHECK_ARRIVAL"))
    check(0, 29, ("S", "CHECK_ARRIVAL"))
    check(0, 30, ("S", "ARRIVED"))
    check(None, None, ("S", "ARRIVED"))
    check(0, 70, ("S", "ARRIVED"))
    controller.reset()
    confirm()
    controller.paused = True
    check(0, 60, ("S", "PAUSED"))
    controller.reset()
    confirm()
    print(f"OK - {total}/{total} (mo phong Task 6)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Task 6 - Demo tren PC, khong gui lenh toi xe.")
    parser.add_argument("--test", action="store_true", help="Thu logic khong dung camera")
    parser.add_argument("--params", help="Duong dan file .npz tu Task 4")
    parser.add_argument("--marker-mm", type=float, help="Canh ngoai vien den cua ma, tinh bang mm")
    parser.add_argument("--stop-cm", type=float, default=DEFAULT_STOP_CM, help="Nguong dung theo Z (cm)")
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()

    if args.test:
        run_test()
    else:
        if not args.params or args.marker_mm is None:
            parser.error("Can --params va --marker-mm. Vi du: --params camera_params.npz --marker-mm 45")
        if not math.isfinite(args.marker_mm) or args.marker_mm <= 0:
            parser.error("--marker-mm phai la so duong.")
        if not math.isfinite(args.stop_cm) or args.stop_cm <= 0:
            parser.error("--stop-cm phai la so duong.")
        try:
            run_camera(args)
        except (OSError, KeyError, ValueError, TypeError) as exc:
            raise SystemExit(f"S - Kiem tra file hieu chuan va tham so: {exc}") from exc
