import math

import cv2
import numpy as np

from config import TARGET_ID, DEAD_ZONE_RATIO
from . import distance


def create_detector():
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    return cv2.aruco.ArucoDetector(dictionary, cv2.aruco.DetectorParameters())


def detect_aruco(frame, detector):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    corners, ids, _ = detector.detectMarkers(gray)
    return corners, ids


def get_offset(cx, w):
    return cx - w / 2


def get_center(points):
    return tuple(np.mean(points, axis=0))


def find_target(corners, ids, target_id=TARGET_ID):
    if ids is None:
        return None
    indices = np.flatnonzero(ids.ravel() == target_id)
    if len(indices) != 1:
        return None
    return corners[indices[0]].reshape(4, 2)


def draw_aruco(frame, corners, ids, points):
    h, w = frame.shape[:2]
    center = (w // 2, h // 2)
    cv2.line(frame, (center[0], 0), (center[0], h - 1), (255, 255, 0), 1)
    cv2.circle(frame, center, 5, (255, 0, 0), -1)
    if ids is not None and len(ids):
        cv2.aruco.drawDetectedMarkers(frame, corners, ids)
    if points is None:
        return
    cx, cy = get_center(points)
    target = (int(cx), int(cy))
    cv2.line(frame, center, target, (0, 255, 255), 2)
    cv2.circle(frame, target, 5, (0, 0, 255), -1)
    labels = (f"Center: ({cx:.1f}, {cy:.1f})", f"Error X: {get_offset(cx, w):.1f} px")
    for i, label in enumerate(labels):
        cv2.putText(frame, label, (20, 40 + 30 * i), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 255), 2)


def read_auto(frame, detector, params, marker_mm, stop_cm):
    if params is None:
        return {"problem": "NO_CALIBRATION"}, "Thieu camera_params.npz"

    h, w = frame.shape[:2]
    matrix, dist, size = params
    if (w, h) != size:
        return {"problem": "SIZE_MISMATCH"}, f"Camera {w}x{h}   |   Can {size[0]}x{size[1]}"

    corners, ids = detect_aruco(frame, detector)
    points = find_target(corners, ids, TARGET_ID)
    error_x = z_cm = None
    if points is not None:
        cx, _ = get_center(points)
        error_x = get_offset(cx, w)
        try:
            z_cm = distance.solve_z_cm(points, marker_mm, matrix, dist)
        except (cv2.error, ValueError):
            z_cm = None

    draw_aruco(frame, corners, ids, points)
    for side in (-1, 1):
        x = round(w * (0.5 + side * DEAD_ZONE_RATIO))
        cv2.line(frame, (x, 0), (x, h - 1), (0, 165, 255), 1)
    z = f"{z_cm:.1f} cm" if z_cm is not None and math.isfinite(z_cm) and z_cm > 0 else "--"
    info = f"ID {TARGET_ID}   |   Z: {z}   |   Dung: {stop_cm:g} cm"
    return {"error_x": error_x, "z_cm": z_cm}, info
