"""Dashboard with ESP32 and optional Bluetooth, or local PC demo."""
import argparse
from contextlib import ExitStack
import math
import time

import cv2

import config
from control.drive import DriveController, TurnPulse
from devices.bluetooth import BluetoothSender, print_available_ports
from devices.camera import ThreadedStream
from ui.dashboard import WINDOW, compose_dashboard, make_placeholder
from vision import aruco, distance, hand
from vision.obstacle import Freshness


def main():
    parser = argparse.ArgumentParser(description="Dashboard MANUAL (Gesture) + AUTO (ArUco ESP32-S3)")
    parser.add_argument("--camera", type=int, default=config.HAND_CAMERA)
    parser.add_argument("--esp32-url", default=config.ESP32_STREAM_URL)
    parser.add_argument("--port", default=config.BT_PORT, help="Cong COM cua HC-05 hoac 'auto' de tu dong tim")
    parser.add_argument("--bt-addr", help="Dia chi MAC Bluetooth HC-05 de ket noi RFCOMM truc tiep")
    parser.add_argument("--rfcomm", action="store_true", help="Uu tien Bluetooth truc tiep tren Windows")
    parser.add_argument("--sim", action="store_true", help="Che do mo phong tren PC, khong can Bluetooth")
    parser.add_argument("--list-ports", action="store_true", help="Liet ke cac cong COM/Bluetooth hien co roi thoat")
    parser.add_argument("--local", action="store_true", help="PC only, no Bluetooth or ESP32")
    parser.add_argument("--road-camera", type=int, help="Second camera for floor detection (PC only)")
    parser.add_argument("--params", help="Camera calibration .npz")
    parser.add_argument("--marker-mm", type=float, default=config.DEFAULT_MARKER_MM)
    parser.add_argument("--stop-cm", type=float, default=config.DEFAULT_STOP_CM)
    args = parser.parse_args()
    if args.list_ports:
        print_available_ports()
        return
    if not all(math.isfinite(v) and v > 0 for v in (args.marker_mm, args.stop_cm)):
        parser.error("--marker-mm and --stop-cm must be positive and finite")
    if args.road_camera == args.camera:
        parser.error("Use distinct cameras")
    if args.local or args.road_camera is not None:
        from demos.local import run_camera
        run_camera(args)
    else:
        with ExitStack() as stack:
            run_dashboard(args, stack)


def run_dashboard(args, stack):
    path = args.params or config.find_default_params()
    params = distance.load_params(path) if path else None
    print(f"[AUTO] Calibration: {path}")
    detector = aruco.create_detector()
    drive = DriveController(args.stop_cm)
    pulse = TurnPulse()
    freshness = Freshness()
    model = stack.enter_context(hand.create_detector())
    stack.callback(cv2.destroyAllWindows)
    webcam = cv2.VideoCapture(args.camera)
    stack.callback(webcam.release)
    webcam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    webcam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    webcam.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    stream = ThreadedStream(args.esp32_url)
    stack.callback(stream.release)
    bt = None
    if not args.sim:
        bt = BluetoothSender(port=args.port, baudrate=config.BT_BAUDRATE,
                             prefer_rfcomm=args.rfcomm, bt_address=args.bt_addr)
        stack.callback(bt.close)

    start = previous = time.monotonic()
    timestamp = -1
    last_log = None
    details = False
    while True:
        if bt is not None and bt.poll():
            drive.reset()
            pulse.reset()
        ok_pc, pc = webcam.read()
        ok_pc = ok_pc and pc is not None and pc.size > 0
        pc = cv2.flip(pc, 1) if ok_pc else make_placeholder(640, 480, "NO WEBCAM")
        online, road = stream.read()
        if not online:
            road = make_placeholder(640, 480, "ESP32 OFFLINE", args.esp32_url)

        if drive.mode == "MANUAL":
            width = pc.shape[1]
            now = time.monotonic()
            if ok_pc and freshness.check(pc, now, config.MAX_GAP_S):
                timestamp = max(timestamp + 1, int((now - start) * 1000))
                data, info = hand.read_manual(pc, model, timestamp, details)
            else:
                data, info = {"problem": "NO_WEBCAM" if not ok_pc else "STALE"}, "Check webcam"
        else:
            width = road.shape[1]
            if online:
                data, info = aruco.read_auto(road, detector, params, args.marker_mm, args.stop_cm)
            else:
                data, info = {"problem": "ESP32_DISCONNECTED"}, "Check ESP32"

        now = time.monotonic()
        elapsed = now - previous
        previous = now
        cmd, reason = drive.update(width, **data, late=elapsed > config.MAX_GAP_S)
        if bt is not None:
            cmd, reason = pulse.apply(drive.mode, cmd, reason, now)
            bt.send(cmd)
            if bt.link is None:
                drive.reset()
                pulse.reset()
                cmd, reason = "S", "PAUSED (Cho Bluetooth)"

        if (drive.mode, cmd, reason) != last_log:
            print(f"[{drive.mode}] {cmd} | {reason} | {info}", flush=True)
            last_log = drive.mode, cmd, reason
        view = compose_dashboard(pc, road, drive.mode, cmd, reason, info,
                                 "SIMULATION" if bt is None else bt.status,
                                 online, 1 / max(elapsed, 0.001))
        cv2.imshow(WINDOW, view)
        key = chr(cv2.waitKey(1) & 255).lower()
        if key in ("q", "") or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
            break
        if key == "i":
            details = not details
        elif key == "n" and bt is not None and bt.link is None:
            print("Bluetooth offline. Use --sim for simulation.")
        elif key in ("m", "a", " ", "n"):
            drive.handle_key(key)
            pulse.reset()
            if bt is not None:
                bt.send("S")


if __name__ == "__main__":
    main()
