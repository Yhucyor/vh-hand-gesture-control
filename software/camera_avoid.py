"""PC-only obstacle demo. No motor or serial output."""
import argparse
from contextlib import ExitStack
import time
import math
import cv2
import numpy as np
import manual_atuo_controller as app
from obstacle import Floor, Avoid


def open_cam(stack, index, size):
    cam = cv2.VideoCapture(index)
    stack.callback(cam.release)
    if not cam.isOpened():
        raise SystemExit(f'S | Camera {index} unavailable')
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
    return cam


def read(cam):
    ok, frame = cam.read()
    if not ok or frame is None or not frame.size:
        raise SystemExit('S | CAMERA LOST')
    return frame


def run(args, stack):
    stack.callback(cv2.destroyAllWindows)
    drive = app.DriveController(args.stop_cm)
    floor, avoid = Floor(), Avoid()
    size = (640, 480)
    if args.params:
        import aruco
        import aruco_distance as distance
        params = distance.load_params(args.params)
        size = params[2]
        detector = aruco.create_detector()
        drive.handle_key('a')
        mode = 'AUTO'
    elif args.hand_camera is not None:
        hand = open_cam(stack, args.hand_camera, size)
        model = stack.enter_context(app.create_detector())
        mode = 'MANUAL'
    else:
        mode = 'PREVIEW'
    road = open_cam(stack, args.camera, size)
    previous = time.monotonic()
    last = None
    changed = previous
    timestamp = 0
    last_hand = None
    hand_changed = previous
    fps = 0.0
    note = 'C: sample empty floor'
    while True:
        raw = read(road)
        frame = raw.copy()
        if last is None or not np.array_equal(last, raw):
            changed = time.monotonic()
        last = raw
        scores = floor.measure(raw)
        data = {}
        if mode == 'AUTO':
            data, _ = app.read_auto(frame, detector, aruco, distance, params,
                                    args.marker_mm, args.stop_cm)
        elif mode == 'MANUAL':
            image = cv2.flip(read(hand), 1)
            if last_hand is None or not np.array_equal(last_hand, image):
                hand_changed = time.monotonic()
            last_hand = image.copy()
            timestamp = max(timestamp + 1, int(time.monotonic()*1000))
            data, _ = app.read_manual(image, model, timestamp, False)
            cv2.imshow('Hand', image)
        now = time.monotonic()
        late = max(now-previous, now-changed) > app.auto_control.MAX_GAP_S
        late |= mode == "MANUAL" and now-hand_changed > app.auto_control.MAX_GAP_S
        fps = .85 * fps + .15 / max(now - previous, .001)
        previous = now
        if late or scores is None:
            drive.reset()
            avoid.reset()
            cmd, reason = 'S', 'STALE' if late else note
        else:
            if mode == 'PREVIEW':
                request, why = ('F', 'SIMULATED') if drive.enabled else ('S', 'PAUSED')
            else:
                request, why = drive.update(frame.shape[1], **data)
            cmd, reason = avoid.update(request, why, floor.guard(scores), now)
            floor.draw(frame, scores)
        cv2.putText(frame, f'{mode} | {cmd} | {reason}', (8, 30), 0, .65, (0, 180, 255), 2)
        cv2.putText(frame, 'C floor | N start | SPACE stop | Q quit', (8, 60), 0, .5, (255, 80, 0), 2)
        cv2.putText(frame, f'{fps:.1f} FPS', (8, 85), 0, .55, (0, 200, 255), 2)
        cv2.imshow('Road', frame)
        key = cv2.waitKey(1) & 255
        if key in (27, 81, 113) or cv2.getWindowProperty('Road', cv2.WND_PROP_VISIBLE) < 1:
            break
        if key in (67, 99, 32, 78, 110):
            avoid.reset()
            drive.reset(enabled=key in (78, 110) and scores is not None and not late)
            if key in (67, 99):
                note = 'CHECK LIGHT / C' if floor.calibrate(raw) else 'BAD FLOOR / C'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera', type=int, default=0)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--hand-camera', type=int)
    group.add_argument('--params')
    parser.add_argument('--marker-mm', type=float, default=45)
    parser.add_argument('--stop-cm', type=float, default=30)
    args = parser.parse_args()
    if args.camera == args.hand_camera or not all(math.isfinite(x) and x > 0
            for x in (args.marker_mm, args.stop_cm)):
        parser.error('Use distinct cameras and positive finite measurements')
    with ExitStack() as stack:
        run(args, stack)
