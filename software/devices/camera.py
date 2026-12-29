from http.client import HTTPException
import threading
import time
import urllib.request

import cv2
import numpy as np

from config import MAX_GAP_S


def open_cam(stack, index, size):
    cam = cv2.VideoCapture(index)
    stack.callback(cam.release)
    if not cam.isOpened():
        raise SystemExit(f'S | Camera {index} unavailable')
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, size[0])
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, size[1])
    return cam


def read(cam):
    ok, frame = cam.read()
    if not ok or frame is None or not frame.size:
        raise SystemExit('S | CAMERA LOST')
    return frame


class ThreadedStream:
    def __init__(self, url):
        self.url = url
        self.lock = threading.Lock()
        self.frame = None
        self.updated = 0.0
        self.stopped = False
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()

    def _update(self):
        while not self.stopped:
            try:
                with urllib.request.urlopen(self.url, timeout=5) as stream:
                    bytes_buf = b""
                    while not self.stopped:
                        chunk = stream.read(4096)
                        if not chunk:
                            break
                        bytes_buf += chunk
                        while True:
                            start = bytes_buf.find(b"\xff\xd8")
                            if start == -1:
                                bytes_buf = bytes_buf[-1:]
                                break
                            end = bytes_buf.find(b"\xff\xd9", start + 2)
                            if end == -1:
                                bytes_buf = bytes_buf[start:]
                                break
                            jpg = bytes_buf[start : end + 2]
                            bytes_buf = bytes_buf[end + 2 :]
                            arr = np.frombuffer(jpg, dtype=np.uint8)
                            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                            if frame is not None:
                                with self.lock:
                                    self.updated = time.monotonic()
                                    self.frame = frame

                        if len(bytes_buf) > 200000:
                            bytes_buf = b""
            except (OSError, HTTPException, ValueError, cv2.error):
                pass
            finally:
                with self.lock:
                    self.frame = None
                time.sleep(0.5)

    def read(self):
        with self.lock:
            if self.frame is None or time.monotonic() - self.updated > MAX_GAP_S:
                return False, None
            return True, self.frame.copy()

    def release(self):
        self.stopped = True
        if self.thread.is_alive():
            self.thread.join(timeout=0.5)
