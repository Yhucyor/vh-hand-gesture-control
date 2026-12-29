from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "hand_landmarker.task"

BT_PORT = "auto"
BT_BAUDRATE = 9600
ESP32_STREAM_URL = "http://192.168.100.23/stream"

HAND_CAMERA = 0
ROAD_CAMERA = 1
DEFAULT_MARKER_MM = 45.0
TARGET_ID = 7
MIN_FRAMES = 3
DEAD_ZONE_RATIO = 0.05
DEFAULT_STOP_CM = 30.0
RELEASE_MARGIN_CM = 3.0
MAX_GAP_S = 0.5


def find_default_params():
    """Tự động tìm file camera_params.npz trong software/calibration."""
    matches = sorted((ROOT / "calibration").rglob("camera_params.npz"))
    return str(matches[-1]) if matches else None
