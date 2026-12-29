from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config import TARGET_ID

WINDOW = "VH-Smart Robot Dashboard (MANUAL / AUTO)"
STUDENTS = (
    ("24110067", "Mã Đại Vĩ"),
    ("24110007", "Nguyễn Đặng Gia Bảo"),
    ("24110349", "Nguyễn Trọng Thức"),
)


@lru_cache(maxsize=1)
def student_panel():
    """Render Vietnamese names once, then reuse the BGR pixels across frames."""
    for face in ("segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial.ttf"):
        try:
            font = ImageFont.truetype(face, 17)
            break
        except OSError:
            continue
    else:
        raise OSError("Install Segoe UI, DejaVu Sans or Arial to display Vietnamese names.")

    panel = Image.new("RGB", (336, 88), (32, 20, 24))
    draw = ImageDraw.Draw(panel)
    for row, (student_id, name) in enumerate(STUDENTS):
        y = 18 + 26 * row
        draw.text((16, y), student_id, font=font, anchor="lm", fill="#FFD700")
        draw.text((116, y), name, font=font, anchor="lm", fill="#F5F6FA")
    draw.line((335, 10, 335, 77), fill="#625861")
    return cv2.cvtColor(np.asarray(panel), cv2.COLOR_RGB2BGR)


def make_placeholder(w, h, text, subtext=""):
    img = np.full((h, w, 3), (32, 28, 26), dtype=np.uint8)
    cv2.putText(img, text, (30, h // 2 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 210, 255), 2)
    if subtext:
        cv2.putText(img, subtext, (30, h // 2 + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (190, 190, 190), 1)
    return img


def compose_dashboard(cam1, cam2, mode, cmd, reason, info, bt_status, esp_online, fps):
    panel_w, panel_h = 640, 480
    c1 = cam1 if cam1.shape[:2] == (panel_h, panel_w) else cv2.resize(cam1, (panel_w, panel_h))
    c2 = cam2 if cam2.shape[:2] == (panel_h, panel_w) else cv2.resize(cam2, (panel_w, panel_h))

    c1_color = (0, 215, 255) if mode == "MANUAL" else (80, 80, 80)
    c2_color = (120, 255, 140) if mode == "AUTO" else (80, 80, 80)
    cv2.rectangle(c1, (0, 0), (panel_w - 1, panel_h - 1), c1_color, 4)
    cv2.rectangle(c2, (0, 0), (panel_w - 1, panel_h - 1), c2_color, 4)

    cv2.putText(c1, f"CAM 1: HAND GESTURE {'[ACTIVE]' if mode == 'MANUAL' else ''}", (14, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, c1_color, 2)
    cv2.putText(c2, f"CAM 2: ESP32-S3 ARUCO {'[ACTIVE]' if mode == 'AUTO' else ''}", (14, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, c2_color, 2)

    body = np.hstack([c1, c2])
    students = student_panel()
    header = np.full((students.shape[0], panel_w * 2, 3), (24, 20, 32), dtype=np.uint8)
    header[:, :students.shape[1]] = students
    title_x = students.shape[1] + 24
    footer = np.full((80, panel_w * 2, 3), (24, 20, 32), dtype=np.uint8)

    cv2.putText(header, f"VH-SMART CAR  |  MANUAL (GESTURE) & AUTO (ARUCO ID {TARGET_ID})", (title_x, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    bt_text = f"BT: {bt_status}"
    bt_col = (100, 240, 120) if bt_status.startswith(("ONLINE", "SIMULATION")) else (0, 165, 255)
    esp_text = "ESP32-CAM: ONLINE" if esp_online else "ESP32-CAM: OFFLINE"
    esp_col = (100, 240, 120) if esp_online else (0, 140, 255)
    cv2.putText(header, f"{bt_text}   |   FPS: {fps:.0f}", (title_x, 68),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, bt_col, 1)
    cv2.putText(header, esp_text, (panel_w * 2 - 230, 68),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, esp_col, 2)

    cmd_col = (70, 190, 255) if cmd == "S" else (110, 255, 140)
    cv2.putText(footer, f"MODE: {mode}   |   CMD: {cmd}   |   {reason}", (20, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.72, cmd_col, 2)
    cv2.putText(footer, f"{info}    ||    [M] Manual   [A] Auto   [N] Bat dau   [Space] Dung   [Q] Thoat",
                (20, 64), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (220, 220, 220), 1)

    return np.vstack([header, body, footer])


def draw_panel(frame, mode, command, reason, info, fps):
    import cv2

    h, w = frame.shape[:2]
    view = cv2.copyMakeBorder(frame, 0, 116, 0, 0, cv2.BORDER_CONSTANT, value=(35, 26, 19))
    accent = (255, 210, 100) if mode == "MANUAL" else (80, 235, 175)
    color = (70, 190, 255) if command == "S" else (120, 255, 145)
    status = "ARRIVED - Giu dung, N: Luot moi" if reason == "ARRIVED" else reason
    lines = [
        (f"PC DEMO  /  {mode}", accent),
        (f"{command}   |   {status}", color),
        (info, (235, 235, 235)),
        ("M Manual   A Auto   N Bat dau   Space Dung   Q Thoat", (190, 190, 190)),
    ]
    for i, (text, ink) in enumerate(lines):
        scale = (0.59, 0.64, 0.53, 0.49)[i]
        width = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)[0][0]
        scale *= min(1, (w-30) / max(width, 1))
        cv2.putText(view, text, (13, h + 23 + i * 27), cv2.FONT_HERSHEY_SIMPLEX,
                    scale, ink, 2 if i == 1 else 1, cv2.LINE_AA)
    fps_text = f"{fps:.0f} FPS"
    width = cv2.getTextSize(fps_text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)[0][0]
    if w >= 360:
        cv2.putText(view, fps_text, (w-width-15, h+23), cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, accent, 1, cv2.LINE_AA)
    return view
