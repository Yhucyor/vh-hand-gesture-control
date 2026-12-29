import unittest
from control.drive import DriveController
from vision.gesture import GESTURES


class TestDrive(unittest.TestCase):
    def test_scenarios(self):
        """Kiểm tra chuyển chế độ và chọn lệnh, không mở camera."""
        drive = DriveController(stop_cm=30)
        fist, left, right, back, forward = list(GESTURES)
        total = 0

        def check(command, reason=None, **data):
            nonlocal total
            got, why = drive.update(640, **data)
            if got != command or (reason and why != reason):
                raise AssertionError(f"Test {total+1} | {drive.mode}: can {command} {reason}, nhan {got} {why}")
            total += 1

        def confirm(command, **data):
            check("S", **data)
            check("S", **data)
            check(command, **data)

        # MANUAL không được nhận lệnh từ ArUco.
        check("S", hands=1, pattern=forward)
        drive.handle_key("n")
        check("S", "NO_HAND", error_x=0, z_cm=60)
        for pattern, command in [(left, "L"), (right, "R"), (back, "B"), (forward, "F")]:
            confirm(command, hands=1, pattern=pattern)
        check("S", "FIST", hands=1, pattern=fist)
        check("S", "MULTIPLE_HANDS", hands=2, pattern=left)
        check("S", "UNCLEAR", hands=1, pattern=(0, 1, None, 1, 1))
        check("S", "UNKNOWN_GESTURE", hands=1, pattern=(1, 1, 1, 1, 1))
        check("S", "FRAME_DELAY", hands=1, pattern=left, late=True)
        confirm("L", hands=1, pattern=left)
        drive.handle_key(" ")
        check("S", hands=1, pattern=left)
        drive.handle_key("n")
        confirm("F", hands=1, pattern=forward)

        # AUTO bắt đầu lại từ S và bỏ qua cử chỉ.
        drive.handle_key("a")
        check("S", problem="NO_CALIBRATION", reason="NO_CALIBRATION")
        check("S", error_x=0, z_cm=55)
        drive.handle_key("n")
        check("S", "NO_TARGET", hands=1, pattern=forward)
        confirm("F", error_x=0, z_cm=55, hands=1, pattern=back)
        check("L", error_x=-50, z_cm=45)
        check("R", error_x=50, z_cm=45)
        check("S", "FRAME_DELAY", error_x=0, z_cm=50, late=True)
        check("S", "INVALID_Z", error_x=0, z_cm=None)
        check("S", "NEAR_OFF_CENTER", error_x=80, z_cm=25)
        check("S", "CHECK_ARRIVAL", error_x=0, z_cm=28)
        check("S", "CHECK_ARRIVAL", error_x=0, z_cm=28)
        check("S", "ARRIVED", error_x=0, z_cm=28)
        check("S", "ARRIVED", error_x=0, z_cm=70)
        drive.handle_key("n")
        confirm("F", error_x=0, z_cm=60)
        check("S", "NO_TARGET")
        check("S", "SIZE_MISMATCH", problem="SIZE_MISMATCH")
        check("S", error_x=0, z_cm=60)
        drive.handle_key("n")
        confirm("L", error_x=-60, z_cm=50)
        drive.handle_key(" ")
        check("S", error_x=-60, z_cm=50)
        drive.handle_key("n")
        confirm("R", error_x=60, z_cm=50)

        # Quay về MANUAL không kế thừa lệnh cũ.
        drive.handle_key("m")
        check("S", hands=1, pattern=forward)
        drive.handle_key("n")
        confirm("F", hands=1, pattern=forward)
        check("S", "NO_HAND")
        check("S", "NO_HAND_MODEL", problem="NO_HAND_MODEL")
