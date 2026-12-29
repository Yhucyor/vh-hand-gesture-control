from config import MIN_FRAMES, DEFAULT_STOP_CM
from vision.gesture import recognize_gesture
from .auto import AutoController


class DriveController:
    def __init__(self, stop_cm=DEFAULT_STOP_CM):
        self.auto = AutoController(stop_cm)
        self.mode = "MANUAL"
        self.reset()

    def reset(self, enabled=False):
        self.enabled = enabled
        self.last_gesture = None
        self.count = 0
        self.auto.reset()

    def handle_key(self, key):
        if key in ("m", "a"):
            self.mode = "MANUAL" if key == "m" else "AUTO"
            self.reset()  # Xóa lệnh và bộ đếm của chế độ trước.
        elif key == " ":
            self.reset()
        elif key == "n":
            self.reset(enabled=True)

    def update(self, w, *, hands=0, pattern=None, error_x=None, z_cm=None,
               late=False, problem=None):
        if problem:
            self.reset()
            return "S", problem
        if not self.enabled:
            return "S", "PAUSED - N: Bat dau"

        if self.mode == "AUTO":
            return self.auto.update(error_x, w, z_cm, late)

        if late:
            command, reason = "S", "FRAME_DELAY"
        elif hands == 0:
            command, reason = "S", "NO_HAND"
        elif hands != 1:
            command, reason = "S", "MULTIPLE_HANDS"
        else:
            command, reason = recognize_gesture(pattern)

        # Dừng ngay, chỉ xác nhận lệnh di chuyển sau 3 khung hình giống nhau.
        if command == "S":
            self.last_gesture = None
            self.count = 0
            return command, reason
        if command != self.last_gesture:
            self.last_gesture = command
            self.count = 0
        self.count = min(self.count + 1, MIN_FRAMES)
        if self.count < MIN_FRAMES:
            return "S", "CONFIRM_GESTURE"
        return command, reason


class TurnPulse:
    """Limit Bluetooth turns in AUTO to 60 ms per 450 ms cycle."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.end = self.ready = 0.0

    def apply(self, mode, command, reason, now):
        if mode != "AUTO" or command not in ("L", "R"):
            self.reset()
        elif now >= self.ready:
            self.end, self.ready = now + 0.06, now + 0.45
        elif now >= self.end:
            return "S", "TURN_COOLDOWN"
        return command, reason
