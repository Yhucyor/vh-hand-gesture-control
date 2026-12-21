"""Kiem tra lai cac anh da chup. Luu canh calibrate_camera.py.
Chay tu Project_Guester: python software/calibration/check_calibration.py
Khong mo webcam. Khong xoa anh, khong ghi de camera_params.npz.
"""

from pathlib import Path
import sys

import cv2
import numpy as np

if __package__:
    from .calibrate_camera import find_corners, PATTERN, MIN_VIEWS
else:
    from calibrate_camera import find_corners, PATTERN, MIN_VIEWS


def get_files(folder):
    # Uu tien anh goc, khong dem hai lan neu co ban sao WebP.
    files = {}
    for ext in ("webp", "jpeg", "jpg", "png"):
        for path in folder.glob(f"board_*.{ext}"):
            files[path.stem] = path
    return sorted(files.values())


def choose_folder():
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).resolve()
    root = Path(__file__).resolve().parent / "images"
    sessions = sorted((p for p in root.glob("*") if p.is_dir() and get_files(p)),
                      key=lambda p: p.name, reverse=True)
    if get_files(root):
        sessions.append(root)
    if not sessions:
        raise SystemExit("Khong tim thay anh board_*.png trong " + str(root))
    if len(sessions) == 1:
        return sessions[0]
    for i, folder in enumerate(sessions, 1):
        print(f"{i}. {folder.name}  ({len(get_files(folder))} anh)")
    num = int(input("Chon so thu tu cua dot chup can kiem tra: "))
    if not 1 <= num <= len(sessions):
        raise SystemExit("So thu tu khong hop le.")
    return sessions[num - 1]


def main():
    folder = choose_folder()
    print("Thu muc:", folder)
    names, points = [], []
    size = None
    for file in get_files(folder):
        raw = np.fromfile(file, dtype=np.uint8)
        frame = cv2.imdecode(raw, cv2.IMREAD_COLOR) if raw.size else None
        corners = find_corners(frame) if frame is not None else None
        if corners is None:
            print("Bo qua anh khong doc duoc hoac thieu goc:", file.name)
            continue
        current = (frame.shape[1], frame.shape[0])
        if size is not None and current != size:
            raise SystemExit("Anh khac do phan giai: " + file.name)
        size = current
        names.append(file.name)
        points.append(corners.reshape(-1, 1, 2))

    print("So anh hop le:", len(points), "| Kich thuoc:", size)
    if len(points) < MIN_VIEWS:
        raise SystemExit(f"Can it nhat {MIN_VIEWS} anh trong cung mot dot chup.")

    output = folder / "camera_params.npz"
    existing = output.is_file()
    if existing:
        with np.load(output, allow_pickle=False) as params:
            matrix = params["camera_matrix"]
            dist = params["dist_coeffs"]
            square = float(params["square_mm"])
            if tuple(params["image_size"]) != size:
                raise SystemExit("Do phan giai khong khop voi file da luu.")
            print(f"RMS da luu: {float(params['rms']):.4f} px")
    else:
        text = input("Nhap canh mot o vuong da do (mm): ")
        square = float(text.strip().replace(",", "."))

    if not np.isfinite(square) or square <= 0:
        raise SystemExit("Canh o vuong phai la so duong.")
    print(f"Canh o: {square:g} mm")
    cols, rows = PATTERN
    grid = np.zeros((cols * rows, 3), dtype=np.float32)
    grid[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square

    if not existing:
        objects = [grid.copy() for _ in points]
        rms, matrix, dist, _, _ = cv2.calibrateCamera(objects, points, size, None, None)
        if not np.isfinite(rms) or not np.isfinite(matrix).all() or not np.isfinite(dist).all():
            raise SystemExit("Thong so khong hop le. Kiem tra lai tap anh.")
        with output.open("xb") as stream:
            np.savez(stream, camera_matrix=matrix, dist_coeffs=dist, image_size=size,
                     square_mm=square, rms=rms, views=len(points))
        print(f"RMS moi: {rms:.4f} px | Da luu: {output}")

    print("Camera matrix:\n", matrix)
    print("Distortion coefficients:\n", dist)
    results = []
    for name, detected in zip(names, points):
        ok, rv, tv = cv2.solvePnP(grid, detected, matrix, dist)
        if not ok:
            print("Khong uoc luong duoc tu the:", name)
            continue
        projected, _ = cv2.projectPoints(grid, rv, tv, matrix, dist)
        diff = detected.reshape(-1, 2) - projected.reshape(-1, 2)
        errors = np.linalg.norm(diff, axis=1)
        results.append((float(np.sqrt(np.mean(errors ** 2))), name, float(errors.max())))

    if results:
        print("Sai so chieu lai theo anh, tu cao den thap:")
        for err, name, peak in sorted(results, reverse=True):
            print(f"{name}  RMS {err:.3f} px  |  Goc lech nhat {peak:.2f} px")
        overall = np.sqrt(np.mean([row[0] ** 2 for row in results]))
        print(f"RMS kiem tra lai tren {len(results)} anh: {overall:.4f} px")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, cv2.error) as error:
        raise SystemExit(f"Hay kiem tra lai anh va thong so: {error}")
