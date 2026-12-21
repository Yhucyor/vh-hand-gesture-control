"""Buoc 1 - Mo phong huong di theo ma ArUco tren PC.

Chay tu thu muc Project_Guester
    python software/src/auto_control.py --test
    python software/src/auto_control.py

Chi hien thi lenh. Chua do khoang cach, phat hien vat can hay gui lenh toi xe.
"""

import math
import sys

TARGET_ID = 7
DEAD_ZONE_RATIO = 0.05
MIN_FRAMES = 3


def get_auto_command(error_x, w, count):
    # Dung khi mat ma hoac chua thay du 3 khung hinh lien tiep
    if error_x is None or count < MIN_FRAMES:
        return "S"

    if w <= 0 or not math.isfinite(error_x):
        return "S"

    # Do rong tinh tu tam anh ve MOI ben
    dead_zone = w * DEAD_ZONE_RATIO

    if error_x < -dead_zone:
        return "L"

    if error_x > dead_zone:
        return "R"

    return "F"


def draw_command(frame, command, count):
    import cv2

    h, w = frame.shape[:2]
    dead_zone = w * DEAD_ZONE_RATIO
    left = round(w / 2 - dead_zone)
    right = round(w / 2 + dead_zone)

    # Hai duong doc danh dau vung di thang
    for x in (left, right):
        cv2.line(frame, (x, 0), (x, h - 1), (0, 165, 255), 1)

    description = {
        "L": "Re trai",
        "R": "Re phai",
        "F": "Di thang",
        "S": "Cho xac nhan ma" if count else "Chua thay dung ma",
    }

    text = f"DEMO: {command} - {description[command]}  ({count}/{MIN_FRAMES})"
    color = (0, 200, 255) if command == "S" else (0, 255, 0)

    cv2.putText(frame, text, (15, h - 20), cv2.FONT_HERSHEY_SIMPLEX,
                min(0.7, w / 670), (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(frame, text, (15, h - 20), cv2.FONT_HERSHEY_SIMPLEX,
                min(0.7, w / 670), color, 2, cv2.LINE_AA)


def run_camera():
    import cv2

    # Dung duoc ca khi chay file truc tiep va khi import tu goi src
    if __package__:
        from . import aruco
    else:
        import aruco

    detector = aruco.create_detector()
    cam = cv2.VideoCapture(0)
    count = 0
    last_command = None
    window = "Auto Control - PC Demo"

    try:
        if not cam.isOpened():
            print("Khong mo duoc webcam. Hay dong ung dung dang dung camera.")
            return

        while True:
            check, frame = cam.read()
            if not check or frame is None:
                print("S - Khong doc duoc khung hinh")
                break

            w = frame.shape[1]
            corners, ids = aruco.detect_aruco(frame, detector)
            points = aruco.find_target(corners, ids, TARGET_ID)

            if points is None:
                count = 0
                error_x = None
            else:
                count = min(count + 1, MIN_FRAMES)
                cx, cy = aruco.get_center(points)
                error_x = aruco.get_offset(cx, w)

            command = get_auto_command(error_x, w, count)

            # Chi in khi lenh thay doi
            if command != last_command:
                print(command)
                last_command = command

            aruco.draw_aruco(frame, corners, ids, points)
            draw_command(frame, command, count)
            cv2.imshow(window, frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                break
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        cam.release()
        cv2.destroyAllWindows()


def run_test():
    # Moi dong gom do lech, chieu rong, so khung hinh va lenh mong doi
    cases = [
        (None, 640, 0, "S"),
        (0, 640, 1, "S"),
        (0, 640, 2, "S"),
        (0, 640, 3, "F"),
        (-149.5, 640, 3, "L"),
        (-33, 640, 3, "L"),
        (-32, 640, 3, "F"),
        (32, 640, 3, "F"),
        (33, 640, 3, "R"),
        (60, 1280, 3, "F"),
        (65, 1280, 3, "R"),
        (None, 640, 3, "S"),
    ]

    for error_x, w, count, expected in cases:
        result = get_auto_command(error_x, w, count)
        print(f"error_x={error_x}, w={w}, count={count} -> {result}")
        if result != expected:
            raise AssertionError(f"Can {expected}, nhan {result}")

    print(f"OK - {len(cases)}/{len(cases)}")


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_test()
    else:
        run_camera()
