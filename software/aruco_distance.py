"""Task 5 - Uoc luong do sau Z cua tam ma ArUco so 7, chi hien thi tren PC.

Luu cung aruco.py trong software/src. Tu thu muc Project_Guester:
    python -m software.src.aruco_distance --test
    python -m software.src.aruco_distance
    python -m software.src.aruco_distance --ref-cm 60
    python -m software.src.aruco_distance --params "duong_dan/camera_params.npz" --marker-mm 120

Khi chua co file hieu chuan, dat ma dung khoang cach moc (mac dinh 50 cm)
roi nhan R. Giu ma gan giua anh, song song voi mat phang cam bien.
Dung cung kich thuoc hien thi, camera, zoom va do phan giai trong suot buoi.
Sau khi hieu chuan, --marker-mm la canh ma do tu mep ngoai vien den,
khong tinh le trang. Chi dung file thong so cua chinh camera dang chay.
"""

import argparse
from collections import deque

import cv2
import numpy as np

TARGET_ID = 7
WINDOW = "ArUco - Do sau Z (PC)"


def get_side_px(points):
    # Trung binh do dai 4 canh cua ma tren anh.
    edges = []
    for i in range(4):
        a = points[i]
        b = points[(i + 1) % 4]
        edges.append(float(np.linalg.norm(b - a)))
    return sum(edges) / 4


def estimate_z_cm(side_px, ref_px, ref_cm):
    # Chua hieu chuan: chi uoc luong theo ti le anh cua cung mot ma.
    if ref_px is None or side_px <= 0 or ref_px <= 0 or ref_cm <= 0:
        return None
    return ref_cm * ref_px / side_px


def marker_corners_mm(marker_mm):
    half = marker_mm / 2
    return np.array([
        [-half,  half, 0],
        [ half,  half, 0],
        [ half, -half, 0],
        [-half, -half, 0],
    ], dtype=np.float64)


def solve_z_cm(points, marker_mm, camera_matrix, dist_coeffs):
    # Z la do sau theo truc nhin, khong phai khoang cach tu can truoc xe.
    ok, _, tvec = cv2.solvePnP(
        marker_corners_mm(marker_mm),
        np.asarray(points, dtype=np.float64).reshape(4, 2),
        camera_matrix, dist_coeffs, flags=cv2.SOLVEPNP_ITERATIVE
    )
    if not ok or not np.isfinite(tvec).all():
        return None
    z_mm = float(tvec.reshape(-1)[2])
    return z_mm / 10 if z_mm > 0 else None


def load_params(path):
    with np.load(path, allow_pickle=False) as data:
        matrix = data["camera_matrix"].astype(np.float64)
        dist = data["dist_coeffs"].astype(np.float64)
        size = tuple(data["image_size"].tolist())
    if (matrix.shape != (3, 3) or not np.isfinite(matrix).all()
            or matrix[0, 0] <= 0 or matrix[1, 1] <= 0
            or dist.size not in (4, 5, 8, 12, 14) or not np.isfinite(dist).all()):
        raise ValueError("Thong so camera khong hop le.")
    return matrix, dist.reshape(-1, 1), size


def run_camera(args):
    if __package__:
        from . import aruco
    else:
        import aruco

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


def run_test():
    # Chi dung ma tran gia lap de thu cong thuc, khong luu thong so camera.
    matrix = np.array([[750., 0., 320.], [0., 750., 240.], [0., 0., 1.]])
    dist = np.zeros(5)
    ref_px = 180.0
    for expected in [30, 50, 75, 100]:
        points, _ = cv2.projectPoints(
            marker_corners_mm(120), np.array([np.pi, 0., 0.]),
            np.array([0., 0., expected * 10.]), matrix, dist
        )
        points = points.reshape(4, 2)
        approx = estimate_z_cm(get_side_px(points), ref_px, 50.)
        pnp = solve_z_cm(points, 120, matrix, dist)
        if pnp is None or abs(pnp - expected) > 0.01 or abs(approx - expected) > 0.01:
            raise AssertionError((expected, approx, pnp))
        print(f"Z mau {expected} cm | Ti le {approx:.1f} cm | solvePnP {pnp:.1f} cm")
    print("OK - 4/4 (du lieu mo phong)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Thu do sau tam ma ArUco ID 7 tren PC.")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--ref-cm", type=float, default=50)
    parser.add_argument("--params", help="File camera_params.npz tu Task 4")
    parser.add_argument("--marker-mm", type=float, help="Canh ma that, tinh bang mm")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()

    if args.test:
        run_test()
    else:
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
