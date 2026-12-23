"""Task 7 - Điều khiển bằng cử chỉ và bám ArUco trong cùng một cửa sổ.

Từ Project_Guester, chạy
    python software/main.py --test
    python software/main.py --params "$params" --marker-mm 45 --stop-cm 30

M hoặc A chọn chế độ và giữ dừng. N bắt đầu lượt mới, Space dừng, Q thoát.
Chỉ mô phỏng trên PC. Chưa có cảm biến vật cản hoặc kết nối HC-05.
"""

import argparse
import math
import time
from contextlib import ExitStack
from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "models" / "hand_landmarker.task"
WINDOW = "Project Guester - MANUAL / AUTO"


def project_module(name):
    # Hỗ trợ cả software/ và software/src/, kể cả khi chạy python -m software.main.
    for folder in (ROOT, ROOT / "src"):
        if (folder / (name + ".py")).is_file():
            prefix = (__package__ + ".") if __package__ else ""
            if folder != ROOT:
                prefix += "src."
            return import_module(prefix + name)
    raise SystemExit(f"Thieu {name}.py trong {ROOT} hoac {ROOT / 'src'}.")


auto_control = project_module("auto_control")
MIN_FRAMES = auto_control.MIN_FRAMES
FINGERS = ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))
GESTURES = {
    (0, 0, 0, 0, 0): ("S", "FIST"),
    (0, 1, 0, 0, 0): ("L", "LEFT"),
    (0, 1, 1, 0, 0): ("R", "RIGHT"),
    (0, 1, 1, 1, 0): ("B", "BACKWARD"),
    (0, 1, 1, 1, 1): ("F", "FORWARD"),
}


# 1. MANUAL - giữ các ngưỡng góc và tỉ lệ trong bản nhận diện tay ban đầu.
def create_detector():
    import mediapipe as mp

    if not MODEL.is_file():
        raise FileNotFoundError(f"Thieu model {MODEL}")
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2,
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)


def hand_detector(frame, detector, timestamp_ms):
    import cv2
    import mediapipe as mp

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    return detector.detect_for_video(image, timestamp_ms)


def cal_angle(a, b, c):
    ba = (a[0] - b[0], a[1] - b[1])
    bc = (c[0] - b[0], c[1] - b[1])
    len_ba, len_bc = math.hypot(*ba), math.hypot(*bc)
    if min(len_ba, len_bc) < 1e-6:
        return None
    cosine = (ba[0] * bc[0] + ba[1] * bc[1]) / (len_ba * len_bc)
    if not math.isfinite(cosine):
        return None
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def get_index_state(points, indices):
    mcp, pip, dip, tip = [points[i] for i in indices]
    pip_angle = cal_angle(mcp, pip, dip)
    dip_angle = cal_angle(pip, dip, tip)
    if pip_angle is None or dip_angle is None:
        return None
    length = math.dist(mcp, pip) + math.dist(pip, dip) + math.dist(dip, tip)
    ratio = math.dist(mcp, tip) / length
    if pip_angle >= 160 and dip_angle >= 150 and ratio >= 0.85:
        return 1
    if ratio <= 0.70 and (pip_angle <= 140 or dip_angle <= 140):
        return 0
    return None


def get_thumb_state(points):
    palm_width = math.dist(points[5], points[17])
    angle = cal_angle(points[2], points[3], points[4])
    if palm_width < 1e-6 or angle is None:
        return None
    ratio = math.dist(points[4], points[17]) / palm_width
    return int(ratio >= 1.35 and angle >= 150)


def get_hand_pattern(points):
    thumb = get_thumb_state(points)
    fingers = tuple(get_index_state(points, finger) for finger in FINGERS)
    return (thumb,) + fingers


def recognize_gesture(pattern):
    if pattern is None or None in pattern:
        return "S", "UNCLEAR"
    return GESTURES.get(pattern, ("S", "UNKNOWN_GESTURE"))


def draw_hand(frame, points, details):
    import cv2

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
    import cv2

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
            pattern = get_hand_pattern(points)
            if details:
                show_angles(frame, points, pattern)

    bits = "-----" if pattern is None else "".join("?" if v is None else str(v) for v in pattern)
    info = f"Hands {len(hands)}   |   Pattern {bits}   |   I: Chi tiet"
    return {"hands": len(hands), "pattern": pattern}, info


# 2. AUTO - dùng lại nhận diện, đo Z và bộ điều khiển của Task 6.
def read_auto(frame, detector, aruco, distance, params, marker_mm, stop_cm):
    import cv2

    h, w = frame.shape[:2]
    matrix, dist, size = params
    if (w, h) != size:
        return {"problem": "SIZE_MISMATCH"}, f"Camera {w}x{h}   |   Can {size[0]}x{size[1]}"

    corners, ids = aruco.detect_aruco(frame, detector)
    points = aruco.find_target(corners, ids, auto_control.TARGET_ID)
    error_x = z_cm = None
    if points is not None:
        cx, _ = aruco.get_center(points)
        error_x = aruco.get_offset(cx, w)
        try:
            z_cm = distance.solve_z_cm(points, marker_mm, matrix, dist)
        except (cv2.error, ValueError):
            z_cm = None

    aruco.draw_aruco(frame, corners, ids, points)
    for side in (-1, 1):
        x = round(w * (0.5 + side * auto_control.DEAD_ZONE_RATIO))
        cv2.line(frame, (x, 0), (x, h - 1), (0, 165, 255), 1)
    z = f"{z_cm:.1f} cm" if z_cm is not None and math.isfinite(z_cm) and z_cm > 0 else "--"
    info = f"ID {auto_control.TARGET_ID}   |   Z: {z}   |   Dung: {stop_cm:g} cm"
    return {"error_x": error_x, "z_cm": z_cm}, info


# 3. Mỗi khung hình chỉ có một chế độ được phép đưa ra lệnh.
class DriveController:
    def __init__(self, stop_cm=auto_control.DEFAULT_STOP_CM):
        self.auto = auto_control.AutoController(stop_cm)
        self.mode = "MANUAL"
        self.reset()

    def reset(self, enabled=False):
        self.enabled = enabled
        self.last_gesture = None
        self.count = 0
        self.auto.reset()

    def handle_key(self, key):
        if key in ("m", "a"):
            self.mode = "MANUAL" if key == "m" else "AUTO"
            self.reset()  # Xóa lệnh và bộ đếm của chế độ trước.
        elif key == " ":
            self.reset()
        elif key == "n":
            self.reset(enabled=True)

    def update(self, w, *, hands=0, pattern=None, error_x=None, z_cm=None,
               late=False, problem=None):
        if problem:
            self.reset()
            return "S", problem
        if not self.enabled:
            return "S", "PAUSED - N: Bat dau"

        if self.mode == "AUTO":
            return self.auto.update(error_x, w, z_cm, late)

        if late:
            command, reason = "S", "FRAME_DELAY"
        elif hands == 0:
            command, reason = "S", "NO_HAND"
        elif hands != 1:
            command, reason = "S", "MULTIPLE_HANDS"
        else:
            command, reason = recognize_gesture(pattern)

        # Dừng ngay, chỉ xác nhận lệnh di chuyển sau 3 khung hình giống nhau.
        if command == "S":
            self.last_gesture = None
            self.count = 0
            return command, reason
        if command != self.last_gesture:
            self.last_gesture = command
            self.count = 0
        self.count = min(self.count + 1, MIN_FRAMES)
        if self.count < MIN_FRAMES:
            return "S", "CONFIRM_GESTURE"
        return command, reason


def draw_panel(frame, mode, command, reason, info, fps):
    import cv2

    h, w = frame.shape[:2]
    view = cv2.copyMakeBorder(frame, 0, 116, 0, 0, cv2.BORDER_CONSTANT, value=(35, 26, 19))
    accent = (255, 210, 100) if mode == "MANUAL" else (80, 235, 175)
    color = (70, 190, 255) if command == "S" else (120, 255, 145)
    status = "ARRIVED - Giu dung, N: Luot moi" if reason == "ARRIVED" else reason
    lines = [
        (f"PC DEMO  /  {mode}", accent),
        (f"{command}   |   {status}", color),
        (info, (235, 235, 235)),
        ("M Manual   A Auto   N Bat dau   Space Dung   Q Thoat", (190, 190, 190)),
    ]
    for i, (text, ink) in enumerate(lines):
        scale = (0.59, 0.64, 0.53, 0.49)[i]
        width = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)[0][0]
        scale *= min(1, (w-30) / max(width, 1))
        cv2.putText(view, text, (13, h + 23 + i * 27), cv2.FONT_HERSHEY_SIMPLEX,
                    scale, ink, 2 if i == 1 else 1, cv2.LINE_AA)
    fps_text = f"{fps:.0f} FPS"
    width = cv2.getTextSize(fps_text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)[0][0]
    if w >= 360:
        cv2.putText(view, fps_text, (w-width-15, h+23), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, accent, 1, cv2.LINE_AA)
    return view


def run_camera(args):
    import cv2

    drive = DriveController(args.stop_cm)
    params = None
    if args.params:
        aruco = project_module("aruco")
        distance = project_module("aruco_distance")
        matrix, dist, size = distance.load_params(args.params)
        if len(size) != 2 or any(not math.isfinite(n) or n <= 0 for n in size):
            raise ValueError("Kich thuoc anh hieu chuan khong hop le.")
        params = matrix, dist, size
        marker_detector = aruco.create_detector()
        print(f"AUTO | ID {auto_control.TARGET_ID} | Canh {args.marker_mm:g} mm | Dung {args.stop_cm:g} cm")
    else:
        print("Chua bat AUTO. Chay lai voi --params va --marker-mm de dung ca hai che do.")

    with ExitStack() as resources:
        try:
            hand_model = resources.enter_context(create_detector())
        except (ImportError, OSError, RuntimeError, ValueError, AttributeError) as exc:
            hand_model = None
            print(f"MANUAL khong kha dung: {exc}")
            if params is None:
                raise SystemExit("S - Kiem tra MediaPipe va file models/hand_landmarker.task.")

        cam = cv2.VideoCapture(args.camera)
        resources.callback(cam.release)
        if not cam.isOpened():
            raise SystemExit("S - Khong mo duoc webcam. Hay dong cac cua so camera khac.")
        req_w, req_h = params[2] if params else (640, 480)
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, req_w)
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, req_h)
        resources.callback(cv2.destroyAllWindows)
        print("PC DEMO | M: Manual | A: Auto | N: Bat dau | Space: Dung | Q: Thoat")

        road = None
        if args.road_camera is not None:
            vision = project_module("obstacle")
            floor, avoid = vision.Floor(), vision.Avoid()
            road_age, hand_age = vision.Freshness(), vision.Freshness()
            road = cv2.VideoCapture(args.road_camera)
            resources.callback(road.release)
            if not road.isOpened():
                raise SystemExit("S - Khong mo duoc camera duong")
            road.set(cv2.CAP_PROP_FRAME_WIDTH, req_w)
            road.set(cv2.CAP_PROP_FRAME_HEIGHT, req_h)
            print("C: lay mau san trong | N: bat dau | Camera duong khong lat anh")

        details = False
        previous = last_output = None
        start = time.monotonic()
        timestamp = -1
        while True:
            fresh = True
            if road is not None:
                ok, raw = road.read()
                if not ok or raw is None or not raw.size:
                    raise SystemExit("S - Mat camera duong")
                fresh = road_age.check(raw, time.monotonic(), auto_control.MAX_GAP_S)
                scores = floor.measure(raw)
                view_road = raw.copy()
                if scores is not None:
                    floor.draw(view_road, scores)
                cv2.imshow("Road - C sample floor", view_road)
            # AUTO uses the unmirrored road camera. MANUAL keeps the hand webcam.
            if road is not None and drive.mode == "AUTO":
                frame = raw.copy()
            else:
                ok, frame = cam.read()
            if not ok or frame is None or not frame.size:
                raise SystemExit("S - Khong doc duoc khung hinh.")
            if drive.mode == "MANUAL":
                # Chỉ lật ảnh ở MANUAL. AUTO cần đúng chiều chữ và mã ArUco.
                if road is not None:
                    fresh &= hand_age.check(frame, time.monotonic(), auto_control.MAX_GAP_S)
                frame = cv2.flip(frame, 1)
                if hand_model is None:
                    data = {"problem": "NO_HAND_MODEL"}
                    info = "Kiem tra MediaPipe va models/hand_landmarker.task"
                else:
                    timestamp = max(timestamp + 1, int((time.monotonic() - start) * 1000))
                    data, info = read_manual(frame, hand_model, timestamp, details)
            elif params is None:
                data = {"problem": "NO_CALIBRATION"}
                info = "Chay lai voi --params va --marker-mm"
            else:
                data, info = read_auto(frame, marker_detector, aruco, distance,
                                       params, args.marker_mm, args.stop_cm)

            now = time.monotonic()
            elapsed = now - (start if previous is None else previous)
            previous = now
            fps = 1.0 / elapsed if elapsed > 0 else 0.0
            command, reason = drive.update(frame.shape[1], **data, late=elapsed > auto_control.MAX_GAP_S)
            if road is not None:
                # No movement until the floor is calibrated and both inputs are fresh.
                if not fresh or elapsed > auto_control.MAX_GAP_S or scores is None:
                    drive.reset()
                    avoid.reset()
                    command = "S"
                    reason = "CHECK FLOOR - C" if scores is None else "STALE - N"
                else:
                    command, reason = avoid.update(command, reason, floor.guard(scores), now)
            output = drive.mode, command, reason
            if output != last_output:
                print(" | ".join((*output, info)), flush=True)
                last_output = output
            view = draw_panel(frame, *output, info, fps)
            cv2.imshow(WINDOW, view)

            code = cv2.waitKey(1) & 0xFF
            key = chr(code).lower()
            if key in ("q", "\x1b") or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if road is not None and key in ("c", "m", "a", " ", "n"):
                avoid.reset()
                if key == "c":
                    drive.reset()
                    print("FLOOR OK - N" if floor.calibrate(raw) else "BAD FLOOR - C")
                    continue
            if key == "i":
                details = not details
            else:
                drive.handle_key(key)


def run_test():
    """Kiểm tra chuyển chế độ và chọn lệnh, không mở camera."""
    drive = DriveController(stop_cm=30)
    fist, left, right, back, forward = list(GESTURES)
    total = 0

    def check(command, reason=None, **data):
        nonlocal total
        got, why = drive.update(640, **data)
        if got != command or (reason and why != reason):
            raise AssertionError(f"Test {total+1} | {drive.mode}: can {command} {reason}, nhan {got} {why}")
        total += 1

    def confirm(command, **data):
        check("S", **data)
        check("S", **data)
        check(command, **data)

    # MANUAL không được nhận lệnh từ ArUco.
    check("S", hands=1, pattern=forward)
    drive.handle_key("n")
    check("S", "NO_HAND", error_x=0, z_cm=60)
    for pattern, command in [(left, "L"), (right, "R"), (back, "B"), (forward, "F")]:
        confirm(command, hands=1, pattern=pattern)
    check("S", "FIST", hands=1, pattern=fist)
    check("S", "MULTIPLE_HANDS", hands=2, pattern=left)
    check("S", "UNCLEAR", hands=1, pattern=(0, 1, None, 1, 1))
    check("S", "UNKNOWN_GESTURE", hands=1, pattern=(1, 1, 1, 1, 1))
    check("S", "FRAME_DELAY", hands=1, pattern=left, late=True)
    confirm("L", hands=1, pattern=left)
    drive.handle_key(" ")
    check("S", hands=1, pattern=left)
    drive.handle_key("n")
    confirm("F", hands=1, pattern=forward)

    # AUTO bắt đầu lại từ S và bỏ qua cử chỉ.
    drive.handle_key("a")
    check("S", problem="NO_CALIBRATION", reason="NO_CALIBRATION")
    check("S", error_x=0, z_cm=55)
    drive.handle_key("n")
    check("S", "NO_TARGET", hands=1, pattern=forward)
    confirm("F", error_x=0, z_cm=55, hands=1, pattern=back)
    check("L", error_x=-50, z_cm=45)
    check("R", error_x=50, z_cm=45)
    check("S", "FRAME_DELAY", error_x=0, z_cm=50, late=True)
    check("S", "INVALID_Z", error_x=0, z_cm=None)
    check("S", "NEAR_OFF_CENTER", error_x=80, z_cm=25)
    check("S", "CHECK_ARRIVAL", error_x=0, z_cm=28)
    check("S", "CHECK_ARRIVAL", error_x=0, z_cm=28)
    check("S", "ARRIVED", error_x=0, z_cm=28)
    check("S", "ARRIVED", error_x=0, z_cm=70)
    drive.handle_key("n")
    confirm("F", error_x=0, z_cm=60)
    check("S", "NO_TARGET")
    check("S", "SIZE_MISMATCH", problem="SIZE_MISMATCH")
    check("S", error_x=0, z_cm=60)
    drive.handle_key("n")
    confirm("L", error_x=-60, z_cm=50)
    drive.handle_key(" ")
    check("S", error_x=-60, z_cm=50)
    drive.handle_key("n")
    confirm("R", error_x=60, z_cm=50)

    # Quay về MANUAL không kế thừa lệnh cũ.
    drive.handle_key("m")
    check("S", hands=1, pattern=forward)
    drive.handle_key("n")
    confirm("F", hands=1, pattern=forward)
    check("S", "NO_HAND")
    check("S", "NO_HAND_MODEL", problem="NO_HAND_MODEL")
    print(f"OK - {total}/{total} (Task 7 - MANUAL / AUTO)")


def main():
    parser = argparse.ArgumentParser(description="PC demo: MANUAL va AUTO, khong gui lenh toi xe.")
    parser.add_argument("--test", action="store_true", help="Kiem tra logic khong can webcam")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--road-camera", type=int, help="Camera truoc xe, C lay mau san")
    parser.add_argument("--params", help="File hieu chuan .npz cua camera, can cho AUTO")
    parser.add_argument("--marker-mm", type=float, default=45.0, help="Canh ngoai vien den, mac dinh 45 mm")
    parser.add_argument("--stop-cm", type=float, default=auto_control.DEFAULT_STOP_CM,
                        help="Nguong dung theo do sau Z, mac dinh 30 cm")
    args = parser.parse_args()
    if args.road_camera == args.camera:
        parser.error("Hai camera phai co chi so khac nhau")
    if args.test:
        run_test()
        return
    if not all(math.isfinite(v) and v > 0 for v in (args.marker_mm, args.stop_cm)):
        parser.error("--marker-mm va --stop-cm phai la so duong.")
    try:
        run_camera(args)
    except KeyboardInterrupt:
        pass
    except (OSError, KeyError, ValueError, ImportError, RuntimeError) as exc:
        raise SystemExit(f"S - Kiem tra module, model hoac file hieu chuan: {exc}") from exc
    finally:
        print("S | END - Da dung mo phong.")


if __name__ == "__main__":
    main()
