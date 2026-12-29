import unittest
import cv2
import numpy as np
from vision.aruco import create_detector
from demos.aruco_demo import find_target, choose_command


class TestAruco(unittest.TestCase):
    def test_scenarios(self):
        """Tạo ảnh có mã thật để thử cả nhận diện và quyết định, không cần webcam."""
        detector = create_detector()
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        # Mỗi cặp là (ID, vị trí tâm theo x). Các cột sau là số ảnh liên tiếp,
        # đích gần, vật cản, tạm dừng và lệnh cần nhận.
        cases = [
            ([(7, 180)], 3, False, False, False, "L"),
            ([(7, 330)], 3, False, False, False, "F"),
            ([(7, 470)], 3, False, False, False, "R"),
            ([], 0, False, False, False, "S"),
            ([(3, 320)], 0, False, False, False, "S"),
            ([(7, 150), (7, 470)], 0, False, False, False, "S"),
            ([(3, 150), (7, 470)], 3, False, False, False, "R"),
            ([(7, 320)], 2, False, False, False, "S"),
            ([(7, 320)], 3, True, False, False, "S"),
            ([(7, 180)], 3, True, False, False, "S"),
            ([(7, 320)], 3, False, True, False, "S"),
            ([(7, 320)], 3, False, False, True, "S"),
        ]
        for i, (tags, count, near, obstacle, paused, expected) in enumerate(cases, start=1):
            frame = np.full((480, 640, 3), 255, dtype=np.uint8)
            for marker_id, x in tags:
                marker = cv2.aruco.generateImageMarker(dictionary, marker_id, 120)
                frame[180:300, x - 60:x + 60] = marker[:, :, None]
            points, status = find_target(frame, detector)
            code, reason = choose_command(points, 640, count, near, obstacle, paused)
            if code != expected or (points is not None) != (count > 0):
                raise AssertionError(f"Test {i}: {status} | {code} != {expected}")
