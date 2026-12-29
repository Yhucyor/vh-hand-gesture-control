import math


FINGERS = ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))
GESTURES = {
    (0, 0, 0, 0, 0): ("S", "FIST"),
    (0, 1, 0, 0, 0): ("L", "LEFT"),
    (0, 1, 1, 0, 0): ("R", "RIGHT"),
    (0, 1, 1, 1, 0): ("B", "BACKWARD"),
    (0, 1, 1, 1, 1): ("F", "FORWARD"),
}


def cal_angle(a, b, c):
    # Tạo vector
    ba_x, ba_y = a[0]-b[0], a[1]-b[1]
    bc_x, bc_y = c[0]-b[0], c[1]-b[1]

    len_ba = math.hypot(ba_x, ba_y)
    len_bc = math.hypot(bc_x, bc_y)

    if len_ba < 1e-6 or len_bc < 1e-6:
        return None
    cos_angle = ((ba_x*bc_x) + (ba_y*bc_y))/(len_ba*len_bc)

    if not math.isfinite(cos_angle):
        return None

    # Giữ giá trị trong miền hợp lệ của acos.[-1, 1]
    cos_angle = max(-1.0, min(1.0, cos_angle))

    angle_radian = math.acos(cos_angle)
    angle_degree = math.degrees(angle_radian)

    return angle_degree


def get_index_state(hand, w, h, indices):
    mcp_id, pip_id, dip_id, tip_id = indices

    mcp = (hand[mcp_id].x * w, hand[mcp_id].y * h)
    pip = (hand[pip_id].x * w, hand[pip_id].y * h)
    dip = (hand[dip_id].x * w, hand[dip_id].y * h)
    tip = (hand[tip_id].x * w, hand[tip_id].y * h)

    pip_angle = cal_angle(mcp, pip, dip)
    dip_angle = cal_angle(pip, dip, tip)

    if pip_angle is None or dip_angle is None:
        return None

    # Tổng chiều dài ba đoạn dọc theo ngón.
    finger_length = (
        math.dist(mcp, pip)
        + math.dist(pip, dip)
        + math.dist(dip, tip)
    )

    if finger_length < 1e-6:
        return None

    # Khoảng cách thẳng từ gốc đến đầu ngón.
    direct_distance = math.dist(mcp, tip)

    ratio = direct_distance / finger_length

    # Điều kiện thử nghiệm cho ngón duỗi.
    if pip_angle >= 160 and dip_angle >= 150 and ratio >= 0.85:
        return 1

    # Điều kiện thử nghiệm cho ngón gập.
    if ratio <= 0.70 and (
        pip_angle <= 140 or dip_angle <= 140
    ):
        return 0

    # Các trường hợp nằm giữa hai nhóm.
    return None


def get_thumb_state(hand, w, h):
    mcp = (hand[2].x * w, hand[2].y * h)
    ip = (hand[3].x * w, hand[3].y * h)
    tip = (hand[4].x * w, hand[4].y * h)

    index_mcp = (hand[5].x * w, hand[5].y * h)
    pinky_mcp = (hand[17].x * w, hand[17].y * h)

    # Kích thước tham chiếu của lòng bàn tay.
    palm_width = math.dist(index_mcp, pinky_mcp)

    if palm_width < 1e-6:
        return None

    # Độ mở ngón cái so với kích thước lòng bàn tay.
    thumb_distance = math.dist(tip, pinky_mcp)
    ratio = thumb_distance / palm_width

    # Góc tại khớp IP của ngón cái.
    ip_angle = cal_angle(mcp, ip, tip)
    if ip_angle is None:
        return None

    # Các ngưỡng ban đầu để thử nghiệm.
    if ratio >= 1.35 and ip_angle >= 150:
        return 1

    return 0


def get_hand_pattern(hand, w, h):
    thumb = get_thumb_state(hand, w, h)

    index = get_index_state(
        hand, w, h, (5, 6, 7, 8)
    )

    middle = get_index_state(
        hand, w, h, (9, 10, 11, 12)
    )

    ring = get_index_state(
        hand, w, h, (13, 14, 15, 16)
    )

    pinky = get_index_state(
        hand, w, h, (17, 18, 19, 20)
    )

    return (thumb, index, middle, ring, pinky)


def recognize_gesture(pattern):
    if pattern is None or None in pattern:
        return "S", "UNCLEAR"
    return GESTURES.get(pattern, ("S", "UNKNOWN_GESTURE"))
