from contextlib import ExitStack
import time

import cv2

from config import MAX_GAP_S, TARGET_ID
from control.drive import DriveController
from devices.camera import open_cam, read
from ui.dashboard import draw_panel
from vision import aruco, distance, obstacle
from vision.hand import create_detector, read_manual

WINDOW = "Project Guester - MANUAL / AUTO"


def run_camera(args):
    drive = DriveController(args.stop_cm)
    params = None
    if args.params:
        params = distance.load_params(args.params)
        marker_detector = aruco.create_detector()
        print(f"AUTO | ID {TARGET_ID} | Canh {args.marker_mm:g} mm | Dung {args.stop_cm:g} cm")
    else:
        print("Chua bat AUTO. Chay lai voi --params va --marker-mm de dung ca hai che do.")

    with ExitStack() as resources:
        try:
            hand_model = resources.enter_context(create_detector())
        except (ImportError, OSError, RuntimeError, ValueError, AttributeError) as exc:
            hand_model = None
            print(f"MANUAL khong kha dung: {exc}")
            if params is None:
                raise SystemExit("S - Kiem tra MediaPipe va file models/hand_landmarker.task.")

        size = params[2] if params else (640, 480)
        cam = open_cam(resources, args.camera, size)
        resources.callback(cv2.destroyAllWindows)
        road = None
        if args.road_camera is not None:
            floor, avoid = obstacle.Floor(), obstacle.Avoid()
            road_age, hand_age = obstacle.Freshness(), obstacle.Freshness()
            road = open_cam(resources, args.road_camera, size)
            print("C: lay mau san trong | N: bat dau")
        details = False
        previous = last_output = None
        start = time.monotonic()
        timestamp = -1
        while True:
            fresh = True
            if road is not None:
                raw = read(road)
                fresh = road_age.check(raw, time.monotonic(), MAX_GAP_S)
                scores = floor.measure(raw)
                view_road = raw.copy()
                if scores is not None:
                    floor.draw(view_road, scores)
                cv2.imshow("Road - C sample floor", view_road)
            # AUTO uses the unmirrored road camera. MANUAL keeps the hand webcam.
            if road is not None and drive.mode == "AUTO":
                frame = raw.copy()
            else:
                frame = read(cam)
            if drive.mode == "MANUAL":
                # Chỉ lật ảnh ở MANUAL. AUTO cần đúng chiều chữ và mã ArUco.
                if road is not None:
                    fresh &= hand_age.check(frame, time.monotonic(), MAX_GAP_S)
                frame = cv2.flip(frame, 1)
                if hand_model is None:
                    data = {"problem": "NO_HAND_MODEL"}
                    info = "Kiem tra MediaPipe va models/hand_landmarker.task"
                else:
                    timestamp = max(timestamp + 1, int((time.monotonic() - start) * 1000))
                    data, info = read_manual(frame, hand_model, timestamp, details)
            elif params is None:
                data = {"problem": "NO_CALIBRATION"}
                info = "Chay lai voi --params va --marker-mm"
            else:
                data, info = aruco.read_auto(frame, marker_detector,
                                       params, args.marker_mm, args.stop_cm)

            now = time.monotonic()
            elapsed = now - (start if previous is None else previous)
            previous = now
            fps = 1.0 / elapsed if elapsed > 0 else 0.0
            command, reason = drive.update(frame.shape[1], **data, late=elapsed > MAX_GAP_S)
            if road is not None:
                # No movement until the floor is calibrated and both inputs are fresh.
                if not fresh or elapsed > MAX_GAP_S or scores is None:
                    drive.reset()
                    avoid.reset()
                    command = "S"
                    reason = "CHECK FLOOR - C" if scores is None else "STALE - N"
                else:
                    command, reason = avoid.update(command, reason, floor.guard(scores), now)
            output = drive.mode, command, reason
            if output != last_output:
                print(" | ".join((*output, info)), flush=True)
                last_output = output
            view = draw_panel(frame, *output, info, fps)
            cv2.imshow(WINDOW, view)

            code = cv2.waitKey(1) & 0xFF
            key = chr(code).lower()
            if key in ("q", "\x1b") or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if road is not None and key in ("c", "m", "a", " ", "n"):
                avoid.reset()
                if key == "c":
                    drive.reset()
                    print("FLOOR OK - N" if floor.calibrate(raw) else "BAD FLOOR - C")
                    continue
            if key == "i":
                details = not details
            else:
                drive.handle_key(key)
