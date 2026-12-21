"""Thử căn hướng theo ArUco ID 7. Chương trình chỉ hiển thị trên PC.

Chạy với webcam mặc định bằng lệnh python thu_aruco.py
Thử webcam khác bằng lệnh python thu_aruco.py 1
Chạy các tình huống mẫu bằng lệnh python thu_aruco.py --test

Cần OpenCV có cv2.aruco.ArucoDetector (ví dụ OpenCV 4.12).
Trong môi trường ảo riêng, có thể cài bằng python -m pip install opencv-python
Chỉ bản có giao diện mới mở được cửa sổ webcam.

N bật hoặc tắt giả lập đích gần. O bật hoặc tắt giả lập vật cản.
Phím cách tạm dừng hoặc tiếp tục. Q hoặc Esc thoát.
Không dùng chương trình thử này để cấp lệnh trực tiếp cho động cơ.
"""

import sys

import cv2
import numpy as np


TARGET_ID = 7
MIN_FRAMES = 3
CENTER_RATIO = 0.05
WINDOW = "ArUco 7 - Mo phong tren PC"


def create_detector():
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    return cv2.aruco.ArucoDetector(dictionary)


def find_target(frame, detector):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    corners, ids, _ = detector.detectMarkers(gray)
    if ids is None or ids.size == 0:
        return None, "Khong thay ma"

    # Chỉ lấy đúng một mã đích. Mã khác có thể xuất hiện cùng lúc.
    indices = np.flatnonzero(ids.ravel() == TARGET_ID)
    if len(indices) == 0:
        return None, "Khong co ID 7"
    if len(indices) > 1:
        return None, "Trung ID 7"

    points = corners[indices[0]].reshape(4, 2)
    return points, "ID 7"


def choose_command(points, width, count, near, obstacle, paused):
    # near và obstacle do người thử nhập, chưa có số đo thực tế.
    if paused:
        return "S", "Tam dung"
    if obstacle:
        return "S", "Co vat can (gia lap)"
    if points is None:
        return "S", "Chua xac dinh dich"
    if count < MIN_FRAMES:
        return "S", "Dang xac nhan ID 7"

    error = float(points[:, 0].mean()) - width / 2
    limit = width * CENTER_RATIO
    if near:
        if abs(error) <= limit:
            return "S", "Da den dich (gia lap)"
        return "S", "Qua gan, chua thang hang"
    if error < -limit:
        return "L", "Re trai"
    if error > limit:
        return "R", "Re phai"
    return "F", "Tien cham (gia lap)"


def show_result(frame, points, status, count, command, reason, near, obstacle):
    height, width = frame.shape[:2]
    # Vẽ trên bản xem trước. Không lật ảnh để tránh đảo hướng và phản chiếu mã.
    frame = frame.copy()
    for ratio in (0.5 - CENTER_RATIO, 0.5 + CENTER_RATIO):
        x = round(width * ratio)
        cv2.line(frame, (x, 0), (x, height - 1), (255, 200, 0), 1)

    if points is not None:
        cx, cy = np.rint(points.mean(axis=0)).astype(int)
        cv2.polylines(frame, [np.rint(points).astype(np.int32)], True, (0, 220, 0), 2)
        cv2.circle(frame, (int(cx), int(cy)), 4, (0, 150, 255), -1)
        status = f"ID 7 | x = {cx} | e = {cx - width / 2:+.0f} px | {count}/{MIN_FRAMES}"

    # Thêm thanh chữ bên ngoài ảnh để không che mã.
    view = cv2.copyMakeBorder(frame, 64, 56, 0, 0, cv2.BORDER_CONSTANT, value=(48, 33, 17))
    color = (90, 180, 255) if command == "S" else (120, 245, 150)
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = min(1.0, width / 600)
    cv2.putText(view, "PC DEMO   " + command + "  |  " + reason, (10, 26),
                font, 0.66 * scale, color, 2, cv2.LINE_AA)
    cv2.putText(view, status, (10, 52), font, 0.55 * scale, (255, 255, 255), 1, cv2.LINE_AA)
    flags = f"N: Dich gan = {int(near)}     O: Vat can = {int(obstacle)}"
    cv2.putText(view, flags, (10, height + 86), font, 0.5 * scale, (255, 220, 120), 1, cv2.LINE_AA)
    cv2.putText(view, "Space: Tam dung / Tiep tuc     Q: Thoat     Khong gui lenh",
                (10, height + 109), font, 0.49 * scale, (230, 230, 230), 1, cv2.LINE_AA)
    return view


def run_camera(camera_index):
    detector = create_detector()
    cam = cv2.VideoCapture(camera_index)
    if not cam.isOpened():
        cam.release()
        raise SystemExit("Không mở được webcam. Đóng main.py hoặc thử python thu_aruco.py 1")

    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    count = 0
    near = False
    obstacle = False
    paused = False
    try:
        while True:
            ok, frame = cam.read()
            if not ok or frame is None:
                print("S - Không đọc được ảnh. Kết thúc mô phỏng.")
                break

            points, status = find_target(frame, detector)
            count = 0 if points is None else min(count + 1, MIN_FRAMES)
            command, reason = choose_command(points, frame.shape[1], count, near, obstacle, paused)
            view = show_result(frame, points, status, count, command, reason, near, obstacle)
            cv2.imshow(WINDOW, view)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q"), ord("Q")):
                break
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key in (ord("n"), ord("N")):
                near = not near
            elif key in (ord("o"), ord("O")):
                obstacle = not obstacle
            elif key == ord(" "):
                paused = not paused
                count = 0
    finally:
        cam.release()
        cv2.destroyAllWindows()


def run_test():
    """Tạo ảnh có mã thật để thử cả nhận diện và quyết định, không cần webcam."""
    detector = create_detector()
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    # Mỗi cặp là (ID, vị trí tâm theo x). Các cột sau là số ảnh liên tiếp,
    # đích gần, vật cản, tạm dừng và lệnh cần nhận.
    cases = [
        ([(7, 180)], 3, False, False, False, "L"),
        ([(7, 330)], 3, False, False, False, "F"),
        ([(7, 470)], 3, False, False, False, "R"),
        ([], 0, False, False, False, "S"),
        ([(3, 320)], 0, False, False, False, "S"),
        ([(7, 150), (7, 470)], 0, False, False, False, "S"),
        ([(3, 150), (7, 470)], 3, False, False, False, "R"),
        ([(7, 320)], 2, False, False, False, "S"),
        ([(7, 320)], 3, True, False, False, "S"),
        ([(7, 180)], 3, True, False, False, "S"),
        ([(7, 320)], 3, False, True, False, "S"),
        ([(7, 320)], 3, False, False, True, "S"),
    ]
    for i, (tags, count, near, obstacle, paused, expected) in enumerate(cases, start=1):
        frame = np.full((480, 640, 3), 255, dtype=np.uint8)
        for marker_id, x in tags:
            marker = cv2.aruco.generateImageMarker(dictionary, marker_id, 120)
            frame[180:300, x - 60:x + 60] = marker[:, :, None]
        points, status = find_target(frame, detector)
        code, reason = choose_command(points, 640, count, near, obstacle, paused)
        if code != expected or (points is not None) != (count > 0):
            raise AssertionError(f"Test {i}: {status} | {code} != {expected}")
        print(f"{i:02d}  {status:20} {code}  {reason}")
    print(f"OK - {len(cases)}/{len(cases)}")


if __name__ == "__main__":
    if not hasattr(getattr(cv2, "aruco", None), "ArucoDetector"):
        raise SystemExit("OpenCV cần có cv2.aruco.ArucoDetector. Xem hướng dẫn đầu file.")
    if len(sys.argv) == 1:
        run_camera(0)
    elif len(sys.argv) == 2 and sys.argv[1] == "--test":
        run_test()
    elif len(sys.argv) == 2 and sys.argv[1].isdigit():
        run_camera(int(sys.argv[1]))
    else:
        print("python thu_aruco.py [--test | 0 | 1]")
