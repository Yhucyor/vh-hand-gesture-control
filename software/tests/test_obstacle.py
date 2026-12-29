import unittest
import numpy as np
from vision.obstacle import Floor, Avoid
from control.drive import DriveController


class TestObstacle(unittest.TestCase):
    def setUp(self):
        self.floor = Floor()
        self.frame = np.full((480, 640, 3), 160, np.uint8)
        self.assertTrue(self.floor.calibrate(self.frame))
        self.policy = Avoid()

    def sequence(self, *blocks):
        for x in blocks:
            self.frame[300:460, x:x+90] = (10, 20, 200)
        scores = self.floor.measure(self.frame)
        return ''.join(self.policy.update('F', '', scores, i/30)[0] for i in range(3))

    def test_clear(self):
        self.assertEqual(self.sequence(), 'SSF')

    def test_left(self):
        self.assertEqual(self.sequence(280, 500), 'SSL')

    def test_right(self):
        self.assertEqual(self.sequence(280, 50), 'SSR')

    def test_blocked(self):
        self.assertEqual(self.sequence(50, 280, 500), 'SSS')

    def test_dark(self):
        self.frame.fill(0)
        self.assertIsNone(self.floor.measure(self.frame))
        self.assertFalse(self.floor.calibrate(self.frame))

    def test_timeout(self):
        self.sequence(280)
        self.assertEqual(self.policy.update('F', '', (0, .3, 0), 2)[0], 'S')
        self.assertTrue(self.policy.locked)

    def test_recovery(self):
        self.sequence(280)
        self.frame.fill(160)
        self.assertEqual(self.sequence(), 'SSF')

    def test_target_loss(self):
        drive = DriveController()
        drive.handle_key('a')
        drive.handle_key('n')
        for i in range(5):
            result = self.policy.update(*drive.update(640, error_x=0, z_cm=70),
                                        (0, .2, .4), i/30)
        self.assertEqual(result[0], 'L')
        self.assertEqual(self.policy.update(*drive.update(640), (0,.2,.4), .2)[0], 'S')

    def test_stop(self):
        self.sequence(280)
        self.assertEqual(self.policy.update('S', 'FIST', (0,.3,0), .2), ('S','FIST'))

    def test_uncertain(self):
        self.assertEqual(self.policy.update('F', '', (0,.04,0), 0)[0], 'S')


    def test_frozen_camera(self):
        from vision.obstacle import Freshness
        age = Freshness()
        self.assertTrue(age.check(self.frame, 0, .5))
        self.assertFalse(age.check(self.frame, .51, .5))
        self.frame[0, 0] = 0
        self.assertTrue(age.check(self.frame, .52, .5))

    def test_gesture_during_turn(self):
        drive = DriveController()
        drive.handle_key('n')
        for i in range(5):
            request = drive.update(640, hands=1, pattern=(0,1,1,1,1))
            output = self.policy.update(*request, (.2,.3,0), i/30)
        self.assertEqual(output[0], 'R')
        self.assertEqual(self.policy.update(*drive.update(640), (.2,.3,0), .2)[0], 'S')


    def test_local_patch(self):
        self.frame[390:414, 310:334] = 0
        scores = self.floor.measure(self.frame)
        self.assertLess(scores[1], .03)
        self.assertTrue(self.floor.alerts[1])
        for i in range(5):
            self.assertEqual(self.policy.update('F','',self.floor.guard(scores), i/30)[0], 'S')

    def test_lighting(self):
        self.frame.fill(202)
        self.assertEqual(self.floor.measure(self.frame), (0,0,0))
        self.frame[330:440, 250:390] = 35
        self.assertGreater(self.floor.measure(self.frame)[1], .06)

    def test_changed_size(self):
        self.assertIsNone(self.floor.measure(self.frame[:360]))

    def test_hd_overlay(self):
        image = np.full((720,1280,3),160,np.uint8)
        self.floor.calibrate(image)
        image[500:700, 550:750] = 15
        scores = self.floor.measure(image)
        self.assertGreater(scores[1], .06)
        self.floor.draw(image, scores)
        self.assertGreater(image[580,640,2], 15)

    def test_noise(self):
        noise = np.random.default_rng(42).integers(-12,13,self.frame.shape)
        scores = self.floor.measure((self.frame + noise).astype(np.uint8))
        self.assertEqual(self.floor.guard(scores), (0,0,0))


if __name__ == '__main__':
    unittest.main()
