import unittest
import cv2
import numpy as np
from vision.distance import marker_corners_mm, estimate_z_cm, get_side_px, solve_z_cm


class TestDistance(unittest.TestCase):
    def test_scenarios(self):
        # Chi dung ma tran gia lap de thu cong thuc, khong luu thong so camera.
        matrix = np.array([[750., 0., 320.], [0., 750., 240.], [0., 0., 1.]])
        dist = np.zeros(5)
        ref_px = 180.0
        for expected in [30, 50, 75, 100]:
            points, _ = cv2.projectPoints(
                marker_corners_mm(120), np.array([np.pi, 0., 0.]),
                np.array([0., 0., expected * 10.]), matrix, dist
            )
            points = points.reshape(4, 2)
            approx = estimate_z_cm(get_side_px(points), ref_px, 50.)
            pnp = solve_z_cm(points, 120, matrix, dist)
            if pnp is None or abs(pnp - expected) > 0.01 or abs(approx - expected) > 0.01:
                raise AssertionError((expected, approx, pnp))
