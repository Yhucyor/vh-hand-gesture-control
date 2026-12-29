"""Hieu chuan camera bang bang 10 x 7 o, tuc 9 x 6 goc trong.

Tu thu muc Project_Guester, chay
    python software/calibration/calibrate_camera.py
    python software/calibration/calibrate_camera.py --camera 1 --square-mm 20
    python software/calibration/calibrate_camera.py --esp-url http://192.168.100.23/stream --square-mm 20

Space luu anh goc khi thay du 54 goc. C tinh thong so. Q hoac Esc thoat.
Moi lan chay tao mot bo anh rieng. Khong tron anh tu nhieu camera.
"""

import argparse
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np


PATTERN = (9, 6)    # So goc ben trong theo chieu ngang va doc
MIN_VIEWS = 10
WINDOW = "Camera Calibration"


def find_corners(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    found, points = cv2.findChessboardCorners(gray, PATTERN, flags)
    if not found or len(points) != PATTERN[0] * PATTERN[1]:
        return None

    # Tinh chinh vi tri cac goc voi do chinh xac duoi mot pixel.
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    return cv2.cornerSubPix(gray, points, (5, 5), (-1, -1), criteria).reshape(-1, 1, 2)


def calibrate(image_points, size, square_mm, folder):
    if len(image_points) < MIN_VIEWS:
        print(f"Can them {MIN_VIEWS - len(image_points)} anh. Hay doi goc chup.")
        return False

    # Cac goc tren mat phang ban co co toa do Z bang 0, don vi mm.
    cols, rows = PATTERN
    grid = np.zeros((rows * cols, 3), dtype=np.float32)
    grid[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square_mm
    object_points = [grid.copy() for _ in image_points]

    rms, camera_matrix, dist_coeffs, _, _ = cv2.calibrateCamera(
        object_points, image_points, size, None, None
    )
    if not (np.isfinite(rms) and np.isfinite(camera_matrix).all()
            and np.isfinite(dist_coeffs).all()):
        print("Ket qua khong hop le. Hay chup lai bang o nhieu goc khac nhau.")
        return False

    path = folder / "camera_params.npz"
    np.savez(path, camera_matrix=camera_matrix, dist_coeffs=dist_coeffs,
             image_size=size, square_mm=square_mm, rms=rms, views=len(image_points))

    print(f"So anh: {len(image_points)} | Kich thuoc anh: {size}")
    print(f"RMS: {rms:.4f} px")
    print("Camera matrix:\n", camera_matrix)
    print("Distortion coefficients:\n", dist_coeffs)
    print("Da luu:", path)
    return True


def run_camera(camera_index, square_mm, esp_url=None):
    source = esp_url or camera_index
    label = "esp32" if esp_url else f"cam{camera_index}"
    cam = cv2.VideoCapture(source)
    if not cam.isOpened():
        cam.release()
        raise SystemExit(f"Khong mo duoc {label}. Kiem tra nguon camera va dong ung dung dang dung camera.")

    folder = None
    image_points = []
    try:
        while True:
            ok, frame = cam.read()
            if not ok or frame is None:
                print("Khong doc duoc khung hinh.")
                break

            h, w = frame.shape[:2]
            if folder is None:
                size = (w, h)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                name = f"{label}_{w}x{h}_{stamp}"
                folder = Path(__file__).resolve().parent / "images" / name
                folder.mkdir(parents=True, exist_ok=False)
                print("Thu muc anh:", folder)
            if (w, h) != size:
                print("Do phan giai da thay doi. Hay chup lai trong mot lan chay moi.")
                break

            points = find_corners(frame)
            view = frame.copy()
            if points is not None:
                cv2.drawChessboardCorners(view, PATTERN, points, True)
                label = "OK 54/54"
                color = (70, 255, 130)
            else:
                label = "Chua du 54 goc"
                color = (0, 190, 255)

            # Dat chu ben ngoai anh, chi luu anh goc khong co net ve.
            view = cv2.copyMakeBorder(view, 0, 62, 0, 0, cv2.BORDER_CONSTANT, value=(45, 32, 22))
            summary = f"{label}   |   Da luu {len(image_points)} anh   |   {w}x{h}"
            for y, line in [(h + 23, summary), (h + 48, "SPACE: Luu anh   C: Hieu chuan   Q: Thoat")]:
                cv2.putText(view, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX,
                            min(0.58, w / 850), color, 1, cv2.LINE_AA)
            cv2.imshow(WINDOW, view)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q"), ord("Q")) or cv2.getWindowProperty(
                    WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break

            if key == ord(" "):
                if points is None:
                    print("Chua luu. De lo tron bang va le trang, giu yen bang.")
                    continue
                path = folder / f"board_{len(image_points) + 1:03d}.png"
                ok, raw = cv2.imencode(".png", frame)
                if ok:
                    path.write_bytes(raw.tobytes())
                    image_points.append(points.copy())
                    print("Da luu:", path.name)
            elif key in (ord("c"), ord("C")):
                if calibrate(image_points, size, square_mm, folder):
                    break
    finally:
        cam.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hieu chuan camera voi 9 x 6 goc trong.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--camera", type=int, default=0)
    source.add_argument("--esp-url", help="Dia chi luong MJPEG cua ESP32-S3 CAM")
    parser.add_argument("--square-mm", type=float, default=20.0)
    args = parser.parse_args()
    if not np.isfinite(args.square_mm) or args.square_mm <= 0:
        parser.error("--square-mm phai la chieu dai canh o tinh bang mm, lon hon 0")
    run_camera(args.camera, args.square_mm, args.esp_url)
