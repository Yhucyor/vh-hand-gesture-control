"""So sánh các mô hình hiệu chuẩn trên cùng một bộ ảnh.

Đặt cạnh calibrate_camera.py và check_calibration.py rồi chạy
    python software/calibration/refine_calibration.py
Có thể thêm đường dẫn thư mục chứa board_*.png và camera_params.npz.
Chỉ tạo file thử mới. Giữ nguyên ảnh gốc và mọi file thông số đã có.
"""

from datetime import datetime
import cv2
import numpy as np

if __package__:
    from .check_calibration import choose_folder, get_files
    from .calibrate_camera import find_corners, PATTERN, MIN_VIEWS
else:
    from check_calibration import choose_folder, get_files
    from calibrate_camera import find_corners, PATTERN, MIN_VIEWS


# Ngưỡng thử nghiệm để so sánh với phương án giữ nguyên mọi góc.
LIMIT_PX = 2.5
MODELS = {
    "k1": cv2.CALIB_FIX_K2 | cv2.CALIB_FIX_K3,
    "k1+k2": cv2.CALIB_FIX_K3,
    "k1+k2+k3": 0,
}


def check_mapping(K, D, size):
    """Sàng lọc mô hình 5 hệ số. Kiểm tra theo bán kính đến góc xa nhất.

    d(r')/dr phải dương. Dùng thêm biên bảo thủ 6*r*||p|| cho đạo hàm
    của phần méo tiếp tuyến. Đây là kiểm tra lấy mẫu, không chứng minh
    độ chính xác theo cm hay thay thế việc đo bằng thước.
    """
    if not (np.isfinite(K).all() and np.isfinite(D).all()):
        return False
    w, h = size
    fx, fy = K[0, 0], K[1, 1]
    cx, cy = K[0, 2], K[1, 2]
    if min(fx, fy) <= 0 or not (0 <= cx < w and 0 <= cy < h):
        return False
    k1, k2, p1, p2, k3 = D.ravel()
    p = np.hypot(p1, p2)
    corner = np.hypot(max(cx, w-1-cx) / fx, max(cy, h-1-cy) / fy)
    r = np.linspace(0, max(2.0, 3*corner), 6001)
    scale = 1 + k1*r**2 + k2*r**4 + k3*r**6
    derivative = 1 + 3*k1*r**2 + 5*k2*r**4 + 7*k3*r**6
    covered = np.flatnonzero(r * scale - 3*p*r**2 >= corner)
    if not len(covered):
        return False
    lower_bound = np.minimum(scale, derivative) - 6*p*r
    return bool(np.all(lower_bound[:covered[0]+1] > 0))


def errors(grid, points, K, D):
    ok, rv, tv = cv2.solvePnP(grid, points, K, D)
    if not ok:
        raise ValueError("Khong uoc luong duoc tu the bang.")
    projected, _ = cv2.projectPoints(grid, rv, tv, K, D)
    diff = points.reshape(-1, 2) - projected.reshape(-1, 2)
    return np.linalg.norm(diff, axis=1)


def fit(views, size, flags, clean):
    xyz = [v[1] for v in views]
    uv = [v[2] for v in views]
    rms, K, D, _, _ = cv2.calibrateCamera(xyz, uv, size, None, None, flags=flags)
    removed = {}
    if clean:
        for i, (name, grid, points) in enumerate(views):
            keep = errors(grid, points, K, D) <= LIMIT_PX
            # Không loại cả ảnh. Nếu phần lớn góc lỗi, giữ để xem xét riêng.
            if 0 < np.count_nonzero(~keep) <= len(points) // 4:
                xyz[i], uv[i] = grid[keep], points[keep]
                removed[name] = int(np.count_nonzero(~keep))
        if removed:
            rms, K, D, _, _ = cv2.calibrateCamera(xyz, uv, size, None, None, flags=flags)
    if not np.isfinite(rms):
        raise ValueError("RMS khong hop le.")
    return rms, K, D, removed


def evaluate(views, size, flags, clean, folds):
    # Mỗi ảnh được kiểm tra đúng một lần. Chỉ lọc góc ở nhóm dùng để khớp.
    # Trên ảnh kiểm tra, chỉ ước lượng tư thế bảng, giữ K và D cố định.
    squared = []
    for j in range(folds):
        train = [v for i, v in enumerate(views) if i % folds != j]
        test = [v for i, v in enumerate(views) if i % folds == j]
        _, K, D, _ = fit(train, size, flags, clean)
        if not check_mapping(K, D, size):
            return None
        for name, grid, points in test:
            squared.extend(errors(grid, points, K, D).astype(float)**2)
    score = float(np.sqrt(np.mean(squared)))
    return score if np.isfinite(score) else None


def main():
    folder = choose_folder()
    print("Thu muc:", folder)
    with np.load(folder / "camera_params.npz", allow_pickle=False) as saved:
        size = tuple(map(int, saved["image_size"]))
        square = float(saved["square_mm"])
        old_k, old_d = saved["camera_matrix"], saved["dist_coeffs"]
        print("RMS goc: %.4f px" % float(saved["rms"]))
    if old_d.size != 5 or not np.isfinite(square) or square <= 0:
        raise ValueError("Can mau 5 he so va canh o duong.")
    print("Kiem tra bien cua ban goc:", "DAT" if check_mapping(old_k, old_d, size) else "CAN XEM LAI")
    cols, rows = PATTERN
    grid = np.zeros((cols*rows, 3), np.float32)
    grid[:, :2] = np.mgrid[:cols, :rows].T.reshape(-1, 2) * square
    views = []
    for path in get_files(folder):
        raw = np.fromfile(path, dtype=np.uint8)
        frame = cv2.imdecode(raw, cv2.IMREAD_COLOR) if raw.size else None
        if frame is None or (frame.shape[1], frame.shape[0]) != size:
            print("Bo qua anh loi hoac khac do phan giai:", path.name)
            continue
        points = find_corners(frame)
        if points is None:
            print("Khong du goc:", path.name)
            continue
        views.append((path.name, grid, points.reshape(-1, 1, 2)))
    if len(views) < MIN_VIEWS + 1:
        raise ValueError("Can tu 11 anh de tach nhom kiem tra. File goc van con nguyen.")
    xy = np.vstack([v[2].reshape(-1, 2) for v in views])
    print("So anh:", len(views), "| Canh o:", square, "mm | Kich thuoc:", size)
    print("Pham vi goc quan sat: x %.0f..%.0f, y %.0f..%.0f px" %
          (xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max()))
    folds = 5 if len(views) >= 13 else len(views)
    candidates = []
    print("So sanh tren %d nhom anh. Tat ca mo hinh deu uoc luong p1, p2." % folds)
    for name, flags in MODELS.items():
        for clean in (False, True):
            label = name + (" / loc goc" if clean else " / giu het")
            try:
                rms, K, D, removed = fit(views, size, flags, clean)
                if not check_mapping(K, D, size):
                    print(label, "| Loai: kiem tra bien khong dat")
                    continue
                cv_rms = evaluate(views, size, flags, clean, folds)
                if cv_rms is None:
                    print(label, "| Loai: khong on dinh giua cac nhom")
                    continue
                print(f"{label} | RMS khop {rms:.4f} px | RMS kiem tra {cv_rms:.4f} px")
                candidates.append((cv_rms, label, rms, K, D, removed))
            except (ValueError, cv2.error) as exc:
                print(label, "| Loi:", exc)
    if not candidates:
        print("Chua co ban phu hop. Chup them anh gan ria, nghieng nhieu huong va tranh phan chieu.")
        return

    score, label, rms, K, D, removed = min(candidates, key=lambda c: c[0])
    path = folder / ("camera_params_trial_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".npz")
    with path.open("xb") as f:
        np.savez(f, camera_matrix=K, dist_coeffs=D, image_size=size,
                 square_mm=square, rms=rms, views=len(views), model=label,
                 cv_rms=score, files=[v[0] for v in views],
                 removed_counts=[removed.get(v[0], 0) for v in views])
    print("Ban thu:", label)
    print("So goc bo qua theo anh:", removed)
    print("Camera matrix:\n", K)
    print("Distortion coefficients:\n", D.ravel())
    print(f"RMS kiem tra: {score:.4f} px")
    print("Da luu rieng:", path)
    print("Can do thu ArUco bang thuoc tai tam va hai ben truoc khi dung cho xe.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, cv2.error) as exc:
        raise SystemExit(f"Kiem tra thu muc anh va file thong so: {exc}")
