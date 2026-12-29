import argparse
from collections import deque

import cv2
import numpy as np

from config import TARGET_ID
from vision import aruco
from vision.distance import load_params, get_side_px, solve_z_cm, estimate_z_cm

WINDOW = "ArUco - Do sau Z (PC)"


def run_camera(args):
    params = load_params(args.params) if args.params else None
    detector = aruco.create_detector()
    cam = cv2.VideoCapture(args.camera)
    if not cam.isOpened():
        cam.release()
        raise SystemExit("Khong mo duoc webcam. Dong ung dung khac hoac thu --camera 1.")

    ref_px = None
    history = deque(maxlen=5)
    first_size = None
    opened = False
    try:
        while True:
            ok, frame = cam.read()
            if not ok or frame is None:
                print("Khong doc duoc anh.")
                break
            h, w = frame.shape[:2]
            if first_size is None:
                first_size = (w, h)
            required = params[2] if params else first_size
            if (w, h) != required:
                raise SystemExit(f"Anh {w}x{h} khong khop kich thuoc {required}. Kiem tra camera.")

            corners, ids = aruco.detect_aruco(frame, detector)
            points = aruco.find_target(corners, ids, TARGET_ID)
            aruco.draw_aruco(frame, corners, ids, points)

            if params:
                info = "solvePnP | Z theo truc camera | Q: Thoat"
            else:
                info = f"R: Moc {args.ref_cm:g} cm | X: Xoa moc | Q: Thoat"

            if points is None:
                history.clear()
                label = "Khong thay duy nhat ID 7 | Z: --"
            else:
                points = np.asarray(points, dtype=np.float64).reshape(4, 2)
                side_px = get_side_px(points)
                history.append(side_px)
                if params:
                    z = solve_z_cm(points, args.marker_mm, params[0], params[1])
                    label = f"Z: {z:.1f} cm" if z is not None else "Z: --"
                else:
                    z = estimate_z_cm(side_px, ref_px, args.ref_cm)
                    label = f"Canh: {side_px:.1f} px  |  "
                    label += f"Z uoc luong: {z:.1f} cm" if z is not None else "Chua co moc"

            view = cv2.copyMakeBorder(frame, 0, 65, 0, 0, cv2.BORDER_CONSTANT, value=(50, 35, 20))
            for y, line in [(h + 24, label), (h + 51, info)]:
                cv2.putText(view, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX,
                            min(0.6, w / 910), (160, 255, 220), 1, cv2.LINE_AA)
            cv2.imshow(WINDOW, view)
            opened = True
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q"), ord("Q")) or cv2.getWindowProperty(
                    WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if not params and key in (ord("r"), ord("R")):
                if not history:
                    print("Chua luu moc. Dua ma ID 7 vao khung hinh.")
                    continue
                ref_px = float(np.median(history))
                print(f"Da luu moc {args.ref_cm:g} cm = {ref_px:.1f} px cho lan chay nay.")
            elif not params and key in (ord("x"), ord("X")):
                ref_px = None
                history.clear()
                print("Da xoa moc.")
    finally:
        cam.release()
        if opened:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Thu do sau tam ma ArUco ID 7 tren PC.")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--ref-cm", type=float, default=50)
    parser.add_argument("--params", help="File camera_params.npz tu Task 4")
    parser.add_argument("--marker-mm", type=float, help="Canh ma that, tinh bang mm")
    args = parser.parse_args()

    if not np.isfinite(args.ref_cm) or args.ref_cm <= 0:
        parser.error("--ref-cm phai la so duong")
    if bool(args.params) != (args.marker_mm is not None):
        parser.error("Can truyen cung luc --params va --marker-mm khi dung solvePnP.")
    if args.marker_mm is not None and (not np.isfinite(args.marker_mm) or args.marker_mm <= 0):
        parser.error("--marker-mm phai la so duong")
    try:
        run_camera(args)
    except (OSError, KeyError, ValueError) as exc:
        raise SystemExit(f"Kiem tra duong dan va file thong so camera: {exc}") from exc
