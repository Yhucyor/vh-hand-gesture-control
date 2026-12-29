"""Simulate near target (N), obstacle (O) and pause (Space)."""
import argparse

import cv2
import numpy as np

from config import TARGET_ID, MIN_FRAMES, DEAD_ZONE_RATIO as CENTER_RATIO
from vision import aruco

WINDOW = "ArUco 7 - Mo phong tren PC"


def find_target(frame, detector):
    corners, ids = aruco.detect_aruco(frame, detector)
    points = aruco.find_target(corners, ids)
    if points is not None:
        return points, f"ID {TARGET_ID}"
    duplicate = ids is not None and np.count_nonzero(ids == TARGET_ID) > 1
    return None, ("Trung" if duplicate else "Khong co") + f" ID {TARGET_ID}"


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
    detector = aruco.create_detector()
    cam = cv2.VideoCapture(camera_index)
    if not cam.isOpened():
        cam.release()
        raise SystemExit("Không mở được webcam. Đóng main.py hoặc thử python -m demos.aruco_demo 1")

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("camera", nargs="?", type=int, default=0)
    run_camera(parser.parse_args().camera)
