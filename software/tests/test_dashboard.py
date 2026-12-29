import unittest
from unittest.mock import patch

import numpy as np

import main
from control.drive import TurnPulse
from devices.camera import ThreadedStream
from vision.aruco import read_auto


class TestDashboard(unittest.TestCase):
    def test_expired_stream(self):
        with patch("devices.camera.threading.Thread"):
            stream = ThreadedStream("mock")
        stream.frame = np.zeros((4, 4, 3), np.uint8)
        stream.updated = 1
        with patch("devices.camera.time.monotonic", return_value=2):
            self.assertEqual(stream.read(), (False, None))

    def test_turn_cooldown_and_stop(self):
        pulse = TurnPulse()
        self.assertEqual(pulse.apply("AUTO", "L", "TURN", 1)[0], "L")
        self.assertEqual(pulse.apply("AUTO", "L", "TURN", 1.1)[0], "S")
        self.assertEqual(pulse.apply("AUTO", "R", "TURN", 1.5)[0], "R")
        self.assertEqual(pulse.apply("AUTO", "S", "STOP", 1.51)[0], "S")
        self.assertEqual(pulse.apply("MANUAL", "R", "RIGHT", 1.52)[0], "R")

    def test_wrong_resolution(self):
        frame = np.zeros((480, 640, 3), np.uint8)
        data, _ = read_auto(frame, None, (None, None, (800, 600)), 45, 30)
        self.assertEqual(data, {"problem": "SIZE_MISMATCH"})

    def test_dashboard_disconnect(self):
        frame = np.zeros((480, 640, 3), np.uint8)
        with (
            patch("sys.argv", ["main.py"]),
            patch("main.config.find_default_params", return_value=None),
            patch("main.hand.create_detector"),
            patch("main.hand.read_manual", return_value=({"hands": 0}, "")),
            patch("main.cv2.VideoCapture") as webcam,
            patch("main.ThreadedStream") as stream,
            patch("main.BluetoothSender") as bluetooth,
            patch("main.cv2.imshow"),
            patch("main.cv2.destroyAllWindows"),
            patch("main.cv2.getWindowProperty", return_value=1),
            patch("main.cv2.waitKey", side_effect=map(ord, "anq")),
        ):
            webcam.return_value.read.return_value = True, frame
            stream.return_value.read.return_value = False, None
            bt = bluetooth.return_value
            bt.poll.return_value = False
            bt.status = "ONLINE"
            main.main()
            self.assertEqual([c.args[0] for c in bt.send.call_args_list], ["S"] * 5)
            bt.close.assert_called_once()
            webcam.return_value.release.assert_called_once()
            stream.return_value.release.assert_called_once()

    def test_local_mode_never_connects(self):
        with (
            patch("sys.argv", ["main.py", "--road-camera", "1"]),
            patch("demos.local.run_camera") as local,
            patch("main.BluetoothSender") as bluetooth,
            patch("main.ThreadedStream") as stream,
        ):
            main.main()
            local.assert_called_once()
            bluetooth.assert_not_called()
            stream.assert_not_called()
