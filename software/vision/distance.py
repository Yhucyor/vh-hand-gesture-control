import cv2
import numpy as np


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
    if (len(size) != 2 or any(not isinstance(n, int) or n <= 0 for n in size)
            or matrix.shape != (3, 3) or not np.isfinite(matrix).all()
            or matrix[0, 0] <= 0 or matrix[1, 1] <= 0
            or dist.size not in (4, 5, 8, 12, 14) or not np.isfinite(dist).all()):
        raise ValueError("Thong so camera khong hop le.")
    return matrix, dist.reshape(-1, 1), size
