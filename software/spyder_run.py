"""Mở file này trong Spyder và nhấn F5. Chỉ mô phỏng trên PC."""
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
import math
import sys

# Chỉ cần sửa vùng cấu hình này nếu muốn đổi chế độ.
MODE = "PREVIEW"  # PREVIEW, GESTURE, AUTO hoặc TEST
CAMERA = 0        # PREVIEW/AUTO: camera đường. GESTURE: webcam nhìn tay.
ROAD_CAMERA = 1   # Chỉ dùng khi chạy GESTURE với hai camera.
PARAMS = "camera_params.npz"  # AUTO: đường dẫn tuyệt đối hoặc tương đối với software
MARKER_MM = 45.0
STOP_CM = 30.0

ROOT = Path(__file__).resolve().parent


def main():
    mode = MODE.strip().upper()
    if mode not in {"PREVIEW", "GESTURE", "AUTO", "TEST"}:
        raise ValueError("MODE phải là PREVIEW, GESTURE, AUTO hoặc TEST")
    if mode == "TEST":
        import unittest
        import test_obstacle
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_obstacle)
        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
            raise RuntimeError("Kiểm thử thất bại")
        return

    if not all(math.isfinite(x) and x > 0 for x in (MARKER_MM, STOP_CM)):
        raise ValueError("MARKER_MM và STOP_CM phải dương")
    args = SimpleNamespace(camera=CAMERA, hand_camera=None, params=None,
                           marker_mm=MARKER_MM, stop_cm=STOP_CM)
    print(mode, "| C lấy mẫu sàn trống | N chạy | Space dừng | Q thoát")
    if mode == "GESTURE":
        if CAMERA == ROAD_CAMERA:
            raise ValueError("Cần hai camera khác nhau cho GESTURE")
        import manual_atuo_controller as gesture
        args.road_camera = ROAD_CAMERA
        gesture.run_camera(args)
        return

    if mode == "AUTO":
        path = ROOT / PARAMS
        if not path.is_file():
            raise FileNotFoundError(f"Hãy đặt PARAMS trỏ đến file hiệu chuẩn camera đường: {path}")
        args.params = str(path)
    import camera_avoid
    with ExitStack() as stack:
        camera_avoid.run(args, stack)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    try:
        main()
    finally:
        sys.path.remove(str(ROOT))
