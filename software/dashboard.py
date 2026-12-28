import argparse
import math
import threading
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

try:
    import serial
except ImportError:
    serial = None

import aruco
import aruco_distance
import auto_control

import urllib.request

# ===================== CẤU HÌNH =====================
ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "hand_landmarker.task"

BT_PORT = "COM8"
BT_BAUDRATE = 9600
ESP32_STREAM_URL = "http://192.168.209.107/stream"

TARGET_ID = auto_control.TARGET_ID
MIN_FRAMES = auto_control.MIN_FRAMES
DEFAULT_MARKER_MM = 45.0
DEFAULT_STOP_CM = auto_control.DEFAULT_STOP_CM

FINGERS = ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))
GESTURES = {
    (0, 0, 0, 0, 0): ("S", "FIST"),
    (0, 1, 0, 0, 0): ("L", "LEFT"),
    (0, 1, 1, 0, 0): ("R", "RIGHT"),
    (0, 1, 1, 1, 0): ("B", "BACKWARD"),
    (0, 1, 1, 1, 1): ("F", "FORWARD"),
}

WINDOW = "VH-Smart Robot Dashboard (MANUAL / AUTO)"


def find_default_params():
    """Tự động tìm file camera_params.npz trong software/calibration."""
    matches = sorted((ROOT / "calibration").rglob("camera_params.npz"))
    return str(matches[-1]) if matches else None


# ===================== 1. ĐỌC ESP32-S3 CAM Ở LUỒNG PHỤ (CHỐNG LAG) =====================

class ThreadedStream:
    def __init__(self, url):
        self.url = url
        self.lock = threading.Lock()
        self.frame = None
        self.ok = False
        self.stopped = False
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()

    def _update(self):
        while not self.stopped:
            try:
                with urllib.request.urlopen(self.url, timeout=5) as stream:
                    bytes_buf = b""
                    while not self.stopped:
                        chunk = stream.read(4096)
                        if not chunk:
                            break
                        bytes_buf += chunk
                        while True:
                            start = bytes_buf.find(b"\xff\xd8")
                            if start == -1:
                                bytes_buf = b""
                                break
                            end = bytes_buf.find(b"\xff\xd9", start + 2)
                            if end == -1:
                                bytes_buf = bytes_buf[start:]
                                break
                            jpg = bytes_buf[start : end + 2]
                            bytes_buf = bytes_buf[end + 2 :]
                            arr = np.frombuffer(jpg, dtype=np.uint8)
                            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                            if frame is not None:
                                with self.lock:
                                    self.ok = True
                                    self.frame = frame

                        if len(bytes_buf) > 200000:
                            bytes_buf = b""
            except Exception:
                with self.lock:
                    self.ok = False
                time.sleep(0.5)

    def read(self):
        with self.lock:
            if self.frame is None:
                return False, None
            return self.ok, self.frame.copy()

    def release(self):
        self.stopped = True
        if self.thread.is_alive():
            self.thread.join(timeout=0.5)


# ===================== 2. BLUETOOTH HC-05 =====================
class BluetoothSender:
    def __init__(self, port=BT_PORT, baudrate=BT_BAUDRATE):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.last_cmd = None
        self.connect()

    def connect(self):
        if serial is None:
            print("[Bluetooth] Chua cai pyserial -> chay che do mo phong.")
            return
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=0.05)
            time.sleep(1.5)
            print(f"[Bluetooth] Da ket noi HC-05 tai {self.port} ({self.baudrate})")
        except Exception as exc:
            self.ser = None
            print(f"[Bluetooth] Khong mo duoc {self.port}: {exc} -> chay che do mo phong.")

    def send(self, cmd):
        if cmd == self.last_cmd:
            return
        self.last_cmd = cmd
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(cmd.encode("ascii"))
            except Exception as exc:
                print(f"[Bluetooth] Loi gui lenh: {exc}")

    def close(self):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(b"S")
                self.ser.close()
            except Exception:
                pass


# ===================== 3. MANUAL (CỬ CHỈ TAY - TỐI ƯU FPS) =====================
def create_hand_detector():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Thieu model {MODEL_PATH}")
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=1,  # Giảm từ 2 xuống 1 để tăng FPS, giảm lag đáng kể
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)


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
    if length < 1e-6:
        return None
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


def draw_hand(frame, points, details=False):
    pixels = [(int(x), int(y)) for x, y in points]
    xs, ys = zip(*pixels)
    cv2.rectangle(frame, (min(xs) - 14, min(ys) - 14), (max(xs) + 14, max(ys) + 14),
                  (220, 95, 255), 2)
    for chain in ((0, 1, 2, 3, 4), (0, 5, 9, 13, 17, 0), *FINGERS):
        for a, b in zip(chain, chain[1:]):
            cv2.line(frame, pixels[a], pixels[b], (245, 245, 245), 2, cv2.LINE_AA)
    for i, (x, y) in enumerate(pixels):
        cv2.circle(frame, (x, y), 4, (30, 40, 255), -1)
        if details:
            cv2.putText(frame, str(i), (x + 4, y - 5), cv2.FONT_HERSHEY_SIMPLEX,
                        0.4, (0, 255, 255), 1, cv2.LINE_AA)


def process_manual(frame, detector, timestamp_ms, details=False):
    h, w = frame.shape[:2]
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    hands = detector.detect_for_video(image, timestamp_ms).hand_landmarks
    pattern = None
    for hand in hands:
        points = [(p.x * w, p.y * h) for p in hand]
        if len(points) != 21 or not all(math.isfinite(x) and math.isfinite(y) for x, y in points):
            continue
        draw_hand(frame, points, details)
        if len(hands) == 1:
            pattern = get_hand_pattern(points)
    bits = "-----" if pattern is None else "".join("?" if v is None else str(v) for v in pattern)
    info = f"Hands: {len(hands)} | Pattern: {bits} | I: Chi tiet"
    return {"hands": len(hands), "pattern": pattern}, info


# ===================== 4. AUTO (ARUCO ID 7 TRÊN ESP32-S3 CAM) =====================
def process_auto(frame, detector, params, marker_mm, stop_cm):
    if params is None:
        return {"problem": "NO_CALIBRATION"}, "Thieu camera_params.npz"

    matrix, dist, size = params
    h, w = frame.shape[:2]
    if (w, h) != size:
        frame = cv2.resize(frame, size)
        h, w = frame.shape[:2]

    corners, ids = aruco.detect_aruco(frame, detector)
    points = aruco.find_target(corners, ids, TARGET_ID)
    error_x = z_cm = None
    if points is not None:
        cx, _ = aruco.get_center(points)
        error_x = aruco.get_offset(cx, w)
        try:
            z_cm = aruco_distance.solve_z_cm(points, marker_mm, matrix, dist)
        except (cv2.error, ValueError):
            z_cm = None

    aruco.draw_aruco(frame, corners, ids, points)
    for side in (-1, 1):
        x = round(w * (0.5 + side * auto_control.DEAD_ZONE_RATIO))
        cv2.line(frame, (x, 0), (x, h - 1), (0, 165, 255), 1)
    z_text = f"{z_cm:.1f} cm" if z_cm is not None and math.isfinite(z_cm) and z_cm > 0 else "--"
    info = f"ID {TARGET_ID} | Z: {z_text} | Dung: {stop_cm:g} cm"
    return {"error_x": error_x, "z_cm": z_cm}, info


# ===================== 5. BỘ ĐIỀU KHIỂN CHUNG =====================
class DriveController:
    def __init__(self, stop_cm=DEFAULT_STOP_CM):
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
            self.reset(enabled=False)
        elif key == " ":
            self.reset(enabled=False)
        elif key == "n":
            self.reset(enabled=True)

    def update(self, w, *, hands=0, pattern=None, error_x=None, z_cm=None,
               late=False, problem=None):
        if problem:
            self.reset(enabled=False)
            return "S", problem
        if not self.enabled:
            return "S", "PAUSED (Nhan N de bat dau)"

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


# ===================== 6. GIAO DIỆN DASHBOARD =====================
def make_placeholder(w, h, text, subtext=""):
    img = np.full((h, w, 3), (32, 28, 26), dtype=np.uint8)
    cv2.putText(img, text, (30, h // 2 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 210, 255), 2)
    if subtext:
        cv2.putText(img, subtext, (30, h // 2 + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (190, 190, 190), 1)
    return img


def compose_dashboard(cam1, cam2, mode, cmd, reason, info, bt_online, esp_online, fps):
    panel_w, panel_h = 640, 480
    c1 = cam1 if cam1.shape[:2] == (panel_h, panel_w) else cv2.resize(cam1, (panel_w, panel_h))
    c2 = cam2 if cam2.shape[:2] == (panel_h, panel_w) else cv2.resize(cam2, (panel_w, panel_h))

    c1_color = (0, 215, 255) if mode == "MANUAL" else (80, 80, 80)
    c2_color = (120, 255, 140) if mode == "AUTO" else (80, 80, 80)
    cv2.rectangle(c1, (0, 0), (panel_w - 1, panel_h - 1), c1_color, 4)
    cv2.rectangle(c2, (0, 0), (panel_w - 1, panel_h - 1), c2_color, 4)

    cv2.putText(c1, f"CAM 1: HAND GESTURE {'[ACTIVE]' if mode == 'MANUAL' else ''}", (14, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, c1_color, 2)
    cv2.putText(c2, f"CAM 2: ESP32-S3 ARUCO {'[ACTIVE]' if mode == 'AUTO' else ''}", (14, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, c2_color, 2)

    body = np.hstack([c1, c2])
    header = np.full((74, panel_w * 2, 3), (24, 20, 32), dtype=np.uint8)
    footer = np.full((80, panel_w * 2, 3), (24, 20, 32), dtype=np.uint8)

    cv2.putText(header, "VH-SMART CAR  |  MANUAL (GESTURE) & AUTO (ARUCO ID 7)", (20, 34),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    bt_text = "BT: ONLINE" if bt_online else "BT: OFFLINE (SIM)"
    bt_col = (100, 240, 120) if bt_online else (0, 165, 255)
    esp_text = "ESP32-CAM: ONLINE" if esp_online else "ESP32-CAM: OFFLINE"
    esp_col = (100, 240, 120) if esp_online else (0, 140, 255)
    cv2.putText(header, f"{bt_text}   |   {esp_text}   |   FPS: {fps:.0f}", (20, 62),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, bt_col, 1)
    cv2.putText(header, esp_text, (panel_w * 2 - 230, 34),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, esp_col, 2)

    cmd_col = (70, 190, 255) if cmd == "S" else (110, 255, 140)
    cv2.putText(footer, f"MODE: {mode}   |   CMD: {cmd}   |   {reason}", (20, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.72, cmd_col, 2)
    cv2.putText(footer, f"{info}    ||    [M] Manual   [A] Auto   [N] Bat dau   [Space] Dung   [Q] Thoat",
                (20, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (220, 220, 220), 1)

    return np.vstack([header, body, footer])


# ===================== 7. VÒNG LẶP CHÍNH =====================
def main():
    parser = argparse.ArgumentParser(description="Dashboard MANUAL (Gesture) + AUTO (ArUco ESP32-S3)")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--esp32-url", default=ESP32_STREAM_URL)
    parser.add_argument("--port", default=BT_PORT)
    parser.add_argument("--params", default=find_default_params(), help="Tu dong tim camera_params.npz")
    parser.add_argument("--marker-mm", type=float, default=DEFAULT_MARKER_MM)
    parser.add_argument("--stop-cm", type=float, default=DEFAULT_STOP_CM)
    args = parser.parse_args()

    params = None
    if args.params:
        matrix, dist, size = aruco_distance.load_params(args.params)
        params = (matrix, dist, size)
        print(f"[AUTO] Da tu dong nap file hieu chuan: {args.params} (size={size})")
    else:
        print("[AUTO] Khong tim thay camera_params.npz trong software/calibration/.")

    aruco_detector = aruco.create_detector()
    drive = DriveController(stop_cm=args.stop_cm)
    bt = BluetoothSender(port=args.port, baudrate=BT_BAUDRATE)

    cam_pc = cv2.VideoCapture(args.camera)
    cam_pc.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam_pc.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cam_pc.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    esp_stream = ThreadedStream(args.esp32_url)
    start = time.monotonic()
    prev = start
    timestamp_ms = -1
    last_log = None
    details = False

    try:
        with create_hand_detector() as hand_detector:
            pulse_end = 0.0
            cooldown_end = 0.0
            while True:
                now = time.monotonic()
                elapsed = now - prev
                prev = now
                fps = 1.0 / elapsed if elapsed > 0 else 0.0
                late = elapsed > auto_control.MAX_GAP_S

                ok_pc, frame_pc = cam_pc.read()
                if ok_pc and frame_pc is not None:
                    frame_pc = cv2.flip(frame_pc, 1)
                else:
                    frame_pc = make_placeholder(640, 480, "KHONG MO DUOC WEBCAM")

                ok_esp, frame_esp = esp_stream.read()
                if not ok_esp or frame_esp is None:
                    frame_esp = make_placeholder(640, 480, "DANG KET NOI ESP32-S3...", args.esp32_url)

                if drive.mode == "MANUAL":
                    if ok_pc and frame_pc is not None:
                        timestamp_ms = max(timestamp_ms + 1, int((now - start) * 1000))
                        data, info = process_manual(frame_pc, hand_detector, timestamp_ms, details)
                    else:
                        data, info = {"problem": "NO_WEBCAM"}, "Kiem tra webcam laptop"
                    cmd, reason = drive.update(frame_pc.shape[1], **data, late=late)
                else:
                    if ok_esp and frame_esp is not None:
                        data, info = process_auto(frame_esp, aruco_detector, params,
                                                  args.marker_mm, args.stop_cm)
                    else:
                        data, info = {"problem": "ESP32_DISCONNECTED"}, "Mat luong ESP32-S3 CAM"
                    cmd, reason = drive.update(frame_esp.shape[1], **data, late=late)

                if drive.mode == "AUTO" and cmd in ("L", "R"):
                    if now < pulse_end:
                        bt.send(cmd)
                    elif now < cooldown_end:
                        bt.send("S")
                    else:
                        pulse_end = now + 0.06
                        cooldown_end = now + 0.45
                        bt.send(cmd)
                else:
                    pulse_end = 0.0
                    cooldown_end = 0.0
                    bt.send(cmd)

                if (drive.mode, cmd, reason) != last_log:
                    print(f"[{drive.mode}] {cmd} | {reason} | {info}", flush=True)
                    last_log = (drive.mode, cmd, reason)

                view = compose_dashboard(
                    frame_pc, frame_esp, drive.mode, cmd, reason, info,
                    bt_online=bt.ser is not None and bt.ser.is_open,
                    esp_online=ok_esp, fps=fps,
                )
                cv2.imshow(WINDOW, view)

                code = cv2.waitKey(1) & 0xFF
                key = chr(code).lower() if code < 128 else ""
                if key in ("q", "\x1b") or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                    break
                if key == "i":
                    details = not details
                elif key in ("m", "a", "n", " "):
                    drive.handle_key(key)
    finally:
        bt.close()
        cam_pc.release()
        esp_stream.release()
        cv2.destroyAllWindows()
        print("Da dung Dashboard.")


if __name__ == "__main__":
    main()