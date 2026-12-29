import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from control.drive import DriveController
from vision.hand import read_manual

from vision.gesture import get_hand_pattern, recognize_gesture


class TestGesture(unittest.TestCase):
    def test_collapsed_landmarks_stop(self):
        hand = [SimpleNamespace(x=0, y=0) for _ in range(21)]
        pattern = get_hand_pattern(hand, 640, 480)
        self.assertEqual(recognize_gesture(pattern), ("S", "UNCLEAR"))

    def test_mapping(self):
        for bits, expected in zip(("00000", "01000", "01100", "01110", "01111"), "SLRBF"):
            with self.subTest(bits=bits):
                self.assertEqual(recognize_gesture(tuple(map(int, bits)))[0], expected)

    @patch("vision.hand.hand_detector")
    def test_manual_from_landmarks(self, detect):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        drive = DriveController()
        drive.handle_key("n")

        def command(hands):
            detect.return_value.hand_landmarks = hands
            data, _ = read_manual(frame, None, 0, details=False)
            return drive.update(640, **data)[0]

        for count, expected in enumerate("SLRBF"):
            with self.subTest(fingers=count):
                points = [(220, 340), (210, 330), (200, 320), (215, 300), (230, 280)]
                for i in range(4):
                    x = 190 + 30 * i
                    points.extend([(x, 260), (x, 225)])
                    if i < count:
                        points.extend([(x, 190), (x, 155)])
                    else:
                        points.extend([(x + 15, 225), (x + 15, 250)])
                hand = [SimpleNamespace(x=x/640, y=y/480) for x, y in points]
                self.assertEqual([command([hand]) for _ in range(3)], ["S", "S", expected])
                self.assertEqual(command([hand, hand]), "S")
                self.assertEqual(command([]), "S")
