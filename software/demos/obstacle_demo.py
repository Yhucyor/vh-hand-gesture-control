"""PC-only obstacle demo. No motor or serial output."""
import argparse
from contextlib import ExitStack
import time
import math
import cv2
from config import MAX_GAP_S, DEFAULT_MARKER_MM, DEFAULT_STOP_CM
from control.drive import DriveController
from devices.camera import open_cam, read
from vision import aruco, distance, hand as hands
from vision.obstacle import Floor, Avoid, Freshness


def run(args, stack):
    stack.callback(cv2.destroyAllWindows)
    drive = DriveController(args.stop_cm)
    floor, avoid = Floor(), Avoid()
    size = (640, 480)
    if args.params:
        params = distance.load_params(args.params)
        size = params[2]
        detector = aruco.create_detector()
        drive.handle_key('a')
        mode = 'AUTO'
    elif args.hand_camera is not None:
        hand = open_cam(stack, args.hand_camera, size)
        model = stack.enter_context(hands.create_detector())
        mode = 'MANUAL'
    else:
        mode = 'PREVIEW'
    road = open_cam(stack, args.camera, size)
    previous = time.monotonic()
    timestamp = 0
    road_age, hand_age = Freshness(), Freshness()
    fps = 0.0
    note = 'C: sample empty floor'
    while True:
        raw = read(road)
        frame = raw.copy()
        fresh = road_age.check(raw, time.monotonic(), MAX_GAP_S)
        scores = floor.measure(raw)
        data = {}
        if mode == 'AUTO':
            data, _ = aruco.read_auto(frame, detector, params,
                                    args.marker_mm, args.stop_cm)
        elif mode == 'MANUAL':
            image = cv2.flip(read(hand), 1)
            fresh &= hand_age.check(image, time.monotonic(), MAX_GAP_S)
            timestamp = max(timestamp + 1, int(time.monotonic()*1000))
            data, _ = hands.read_manual(image, model, timestamp, False)
            cv2.imshow('Hand', image)
        now = time.monotonic()
        late = not fresh or now - previous > MAX_GAP_S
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
    parser.add_argument('--marker-mm', type=float, default=DEFAULT_MARKER_MM)
    parser.add_argument('--stop-cm', type=float, default=DEFAULT_STOP_CM)
    args = parser.parse_args()
    if args.camera == args.hand_camera or not all(math.isfinite(x) and x > 0
            for x in (args.marker_mm, args.stop_cm)):
        parser.error('Use distinct cameras and positive finite measurements')
    with ExitStack() as stack:
        run(args, stack)
