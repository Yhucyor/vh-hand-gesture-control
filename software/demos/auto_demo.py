import argparse
import math
import time

from config import DEFAULT_STOP_CM, TARGET_ID, MIN_FRAMES, MAX_GAP_S
from control.auto import AutoController
from vision import aruco, distance

WINDOW = "Task 6 - Auto Control (PC demo)"


def draw_command(frame, controller, command, state, z_text):
    import cv2

    h, w = frame.shape[:2]
    label = f"DEMO  {command}  |  {state}"
    if state in ("CONFIRM_ID", "CHECK_ARRIVAL"):
        count = controller.count if state == "CONFIRM_ID" else controller.arrival_count
        label += f"  {count}/{MIN_FRAMES}"

    view = cv2.copyMakeBorder(frame, 0, 88, 0, 0, cv2.BORDER_CONSTANT, value=(35, 27, 19))
    color = (0, 190, 255) if command == "S" else (110, 255, 140)
    lines = [label, f"ID {TARGET_ID}  |  Z: {z_text}  |  Dung: {controller.stop_cm:g} cm",
             "Space: Dung   N: Luot moi   Q: Thoat"]
    for i, line in enumerate(lines):
        cv2.putText(view, line, (12, h + 24 + i * 26), cv2.FONT_HERSHEY_SIMPLEX,
                    min(0.58, w / 940), color if i == 0 else (230, 230, 230),
                    2 if i == 0 else 1, cv2.LINE_AA)
    return view


def run_camera(args):
    import cv2

    params = distance.load_params(args.params)
    size = params[2]
    controller = AutoController(args.stop_cm)
    detector = aruco.create_detector()
    cam = cv2.VideoCapture(args.camera)
    last_result = None
    previous = None
    opened = False
    try:
        if not cam.isOpened():
            raise SystemExit("S - Khong mo duoc camera. Hay dong cua so Task 5.")
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
        print(f"PC DEMO | ID {TARGET_ID} | Canh {args.marker_mm:g} mm | Dung {args.stop_cm:g} cm")
        while True:
            start = time.monotonic()
            ok, frame = cam.read()
            if not ok or frame is None:
                raise SystemExit("S - Khong doc duoc camera.")
            h, w = frame.shape[:2]
            if (w, h) != size:
                raise SystemExit(f"S - Camera {w}x{h} khac anh hieu chuan {size}.")

            data, _ = aruco.read_auto(frame, detector, params, args.marker_mm, args.stop_cm)
            error_x, z_cm = data["error_x"], data["z_cm"]
            now = time.monotonic()
            late = now - (previous if previous is not None else start) > MAX_GAP_S
            previous = now
            command, state = controller.update(error_x, w, z_cm, late)
            z_text = f"{z_cm:.1f} cm" if z_cm is not None and math.isfinite(z_cm) and z_cm > 0 else "--"
            if (command, state) != last_result:
                print(f"{command} | {state} | Z: {z_text}", flush=True)
                last_result = (command, state)

            view = draw_command(frame, controller, command, state, z_text)
            cv2.imshow(WINDOW, view)
            opened = True
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27) or cv2.getWindowProperty(
                    WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == ord(" "):
                controller.paused = True
            elif key in (ord("n"), ord("N")):
                controller.reset()
                last_result = None
    finally:
        cam.release()
        if opened:
            cv2.destroyAllWindows()
        print("S | END - Da dung mo phong.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Task 6 - Demo tren PC, khong gui lenh toi xe.")
    parser.add_argument("--params", help="Duong dan file .npz tu Task 4")
    parser.add_argument("--marker-mm", type=float, help="Canh ngoai vien den cua ma, tinh bang mm")
    parser.add_argument("--stop-cm", type=float, default=DEFAULT_STOP_CM, help="Nguong dung theo Z (cm)")
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()
    if not args.params or args.marker_mm is None:
        parser.error("Can --params va --marker-mm. Vi du: --params camera_params.npz --marker-mm 45")
    if not math.isfinite(args.marker_mm) or args.marker_mm <= 0:
        parser.error("--marker-mm phai la so duong.")
    if not math.isfinite(args.stop_cm) or args.stop_cm <= 0:
        parser.error("--stop-cm phai la so duong.")
    try:
        run_camera(args)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        raise SystemExit(f"S - Kiem tra file hieu chuan va tham so: {exc}") from exc
