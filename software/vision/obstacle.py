"""Fixed front camera, uniform indoor floor. Ratios are image areas, not distances."""
import cv2
import numpy as np


class Floor:
    """Measure non-floor area and flag small, concentrated patches separately."""
    zones = ((0, .35), (.28, .72), (.65, 1))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))

    def __init__(self):
        self.reference = None
        self.mask = None
        self.alerts = (False,) * 3

    @staticmethod
    def crop(frame):
        return frame[int(frame.shape[0] * .55):]

    def calibrate(self, frame):
        self.reference = self.mask = None
        roi = self.crop(frame)
        color = np.median(roi.reshape(-1, 3), axis=0)
        match = cv2.inRange(roi, np.floor(color-28)+1, np.ceil(color+28)-1)
        if 25 < color.mean() < 243 and cv2.countNonZero(match) > .95 * match.size:
            self.reference = color
            self.shape = roi.shape
        return self.reference is not None

    def measure(self, frame):
        self.mask = None
        self.alerts = (False,) * 3
        roi = self.crop(frame)
        if self.reference is None or roi.shape != self.shape:
            return None
        # Cap processing cost without resizing the ArUco input.
        if roi.shape[1] > 640:
            roi = cv2.resize(roi, (640, max(1, round(640*len(roi)/roi.shape[1]))),
                             interpolation=cv2.INTER_AREA)
        if not 15 < sum(cv2.mean(roi)[:3])/3 < 248:
            return None
        # Compensate modest common brightness shifts, never learn a new floor.
        sample = cv2.resize(roi, (24, 12), interpolation=cv2.INTER_AREA)
        drift = np.median(sample.reshape(-1, 3), axis=0) - self.reference
        shift = 0
        if np.ptp(drift) <= 8 and np.max(np.abs(drift)) <= 45:
            shift = np.clip(np.mean(drift), -12, 12)
        center = self.reference + shift
        smooth = cv2.GaussianBlur(roi, (5, 5), 0)
        mask = cv2.bitwise_not(cv2.inRange(smooth, np.ceil(center-38), np.floor(center+38)))
        self.mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel)
        w = mask.shape[1]
        scores, alerts = [], []
        for a, b in self.zones:
            zone = self.mask[:, int(a*w):int(b*w)]
            score = cv2.countNonZero(zone)/zone.size
            scores.append(score)
            # A narrow obstacle may cover little of the full zone.
            concentrated = False
            if .002 <= score < .03:
                contours, _ = cv2.findContours(zone, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                concentrated = any(cv2.contourArea(c) >= .002 * zone.size for c in contours)
            alerts.append(concentrated)
        self.alerts = tuple(alerts)
        return tuple(scores)

    def guard(self, scores):
        """Treat concentrated patches as uncertain, without inflating displayed area."""
        if scores is None:
            return None
        return tuple(.03 if flag else value for flag, value in zip(self.alerts, scores))

    def draw(self, frame, scores):
        roi = self.crop(frame)
        h, w = roi.shape[:2]
        if self.mask is not None:
            mask = cv2.resize(self.mask, (w, h), interpolation=cv2.INTER_NEAREST)
            tint = cv2.addWeighted(roi, .6, np.full_like(roi, (0, 0, 255)), .4, 0)
            cv2.copyTo(tint, mask, roi)
        for (a, b), score, flag in zip(self.zones, scores, self.alerts):
            x = int(a*w)
            color = (30, 200, 50) if score < .03 and not flag else (0, 100, 255)
            cv2.rectangle(roi, (x, 0), (int(b*w)-1, h-1), color, 2)
            label = f'{score:.1%}' + (' !' if flag else '')
            cv2.putText(roi, label, (x+8, 32), 0, .6, color, 2)


class Avoid:
    def __init__(self):
        self.reset()

    def reset(self):
        self.side = None
        self.count = 0
        self.started = None
        self.locked = False

    def update(self, request, reason, scores, now):
        if self.locked:
            return 'S', 'TIMEOUT - N'
        if scores is None or request == 'S':
            self.reset()
            return 'S', reason if request == 'S' else 'CHECK FLOOR'
        left, middle, right = scores
        if self.started is not None and now - self.started > 1.5:
            self.locked = True
            return 'S', 'TIMEOUT - N'
        if middle < .03:
            if self.side:
                self.count = 0
                self.side = None
            self.count += 1
            if self.count < 3:
                return 'S', 'CHECK CLEAR'
            self.started = None
            if request == 'F' or (request == 'L' and left < .03) or (
                    request == 'R' and right < .03):
                return request, reason
            return 'S', 'SIDE BLOCKED'
        if middle < .06 or request != 'F':
            self.count = 0
            return 'S', 'UNCERTAIN / BLOCKED'
        if self.side is None:
            self.side = 'L' if left <= right else 'R'
            self.count = 0
        if (left if self.side == 'L' else right) >= .03:
            self.count = 0
            if self.started is None:
                self.side = None
            return 'S', 'NO GAP'
        self.count += 1
        if self.count < 3:
            return 'S', 'OBSTACLE'
        if self.started is None:
            self.started = now
        return self.side, 'AVOID'


class Freshness:
    """Reject repeated frames independently for each camera before drawing."""
    def __init__(self):
        self.last = self.changed = None

    def check(self, frame, now, limit):
        if self.last is None or not np.array_equal(self.last, frame):
            self.changed = now
            self.last = frame.copy()
        return now - self.changed <= limit
