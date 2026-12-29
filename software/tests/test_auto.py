import unittest
import math
from control.auto import AutoController


class TestAuto(unittest.TestCase):
    def test_scenarios(self):
        # Thử theo chuỗi khung hình liên tiếp. Không cần webcam hoặc file .npz.
        controller = AutoController(stop_cm=30)
        total = 0

        def check(x, z, expected, late=False):
            nonlocal total
            result = controller.update(x, 640, z, late)
            if result != expected:
                raise AssertionError(f"Test {total+1}: x={x}, z={z}, can {expected}, nhan {result}")
            total += 1

        def confirm():
            check(0, 50, ("S", "CONFIRM_ID"))
            check(0, 50, ("S", "CONFIRM_ID"))
            check(0, 50, ("F", "FORWARD"))

        check(None, None, ("S", "NO_TARGET"))
        confirm()
        check(-33, 50, ("L", "LEFT"))
        check(-32, 50, ("F", "FORWARD"))
        check(32, 50, ("F", "FORWARD"))
        check(33, 50, ("R", "RIGHT"))
        check(None, None, ("S", "NO_TARGET"))
        confirm()
        check(0, 50, ("S", "FRAME_DELAY"), late=True)
        confirm()
        for z in (None, 0, -1, math.nan, math.inf):
            check(0, z, ("S", "INVALID_Z"))
        confirm()
        check(-45, 27, ("S", "NEAR_OFF_CENTER"))
        check(0, 33, ("S", "HOLD_NEAR"))
        confirm()
        check(0, 30, ("S", "CHECK_ARRIVAL"))
        check(0, 31, ("S", "HOLD_NEAR"))
        check(0, 29, ("S", "CHECK_ARRIVAL"))
        check(None, None, ("S", "NO_TARGET"))
        check(0, 29, ("S", "CHECK_ARRIVAL"))
        check(0, 29, ("S", "CHECK_ARRIVAL"))
        check(0, 30, ("S", "ARRIVED"))
        check(None, None, ("S", "ARRIVED"))
        check(0, 70, ("S", "ARRIVED"))
        controller.reset()
        confirm()
        controller.paused = True
        check(0, 60, ("S", "PAUSED"))
        controller.reset()
        confirm()
