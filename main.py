import cv2
import time 
# import hand as htm
# from pathlib import path
import mediapipe as mp
import os 
import math 

def create_detector():
    path = os.path.dirname(os.path.abspath(__file__)) # Thu muc chua file dang chay
    path_models = os.path.join(path, "models", "hand_landmarker.task")

    if not os.path.isfile(path_models):
        print("Khong tim thay duong dan file ")
        return
    config = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_path=path_models
        ),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=2
    )

    detector = (
        mp.tasks.vision.HandLandmarker.create_from_options(
            config
        )
    )
    return detector

def hand_detector(frame, detector, timestamp_ms):
    img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    #Dong goi anh thanh kieu MediaPipe de su dung
    img_mediapipe = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=img_rgb,
    )

    result = detector.detect_for_video(
        img_mediapipe,
        timestamp_ms
    )
    return result
    #result.hand_landmarks --> danh sach cac ban tay tim duoc 

def draw_hand(frame, hands):
    h, w = frame.shape[:2]
    draw_lines = [
        # Ngon cai
        (0, 1, 2, 3, 4),
        # Ngon tro
        (0, 5, 6, 7, 8),

        # Ngon giua
        (5, 9, 10, 11, 12),

        # Ngon ap ut
        (9, 13, 14, 15, 16),

        # Ngon ut
        (13, 17, 18, 19, 20),

        #Canh long ban tay
        (0, 17),
    ]

    for hand in hands.hand_landmarks:
        diem_pixel = []
        for stt, diem in enumerate(hand):
            x = int(diem.x * w)
            y = int(diem.y * h)
            diem_pixel.append((x, y))
            #print(f"{stt} [{x, y}]")
            cv2.circle(
                frame, 
                (x, y),
                4, 
                (0, 0, 255),
                -1, 
            )
            cv2.putText(
                frame, 
                str(stt),
                (x+5, y-5),
                cv2.FONT_HERSHEY_COMPLEX,
                0.4,
                (0, 255, 255),
                1,
            )
        #print(diem_pixel)
        for fig in draw_lines:
            print(fig)
            for i in range(0, len(fig)-1):
                cv2.line(
                    frame,
                    diem_pixel[fig[i]],
                    diem_pixel[fig[i+1]],
                    (255, 255, 255),
                    2
                )

def draw_box(frame, hands):
    h, w = frame.shape[:2]
    for hand in hands.hand_landmarks:
        list_x = []
        list_y = []
        for diem in hand:
            x = int(diem.x*w)
            y = int(diem.y*h)
            list_x.append(x)
            list_y.append(y)
        margin = 20
        cv2.rectangle(
            frame,
            (max(0, min(list_x)-margin), max(0, min(list_y)-margin)),
            (min(w, max(list_x)+margin), min(h, max(list_y)+margin)),
            (255, 0, 255),
            2
        )

def cal_angle(a, b, c):
    #Tao vector
    ba_x, ba_y = a[0]-b[0], a[1]-b[1]
    bc_x, bc_y = c[0]-b[0], c[1]-b[1]

    len_ba = math.hypot(ba_x, ba_y)
    len_bc = math.hypot(bc_x, bc_y)

    if len_ba < 1e-6 or len_bc < 1e-6:
        return None
    cos_angle = ((ba_x*bc_x) + (ba_y*bc_y))/(len_ba*len_bc)

    # Giữ giá trị trong miền hợp lệ của acos.[-1, 1]
    cos_angle = max(-1.0, min(1.0, cos_angle))


    angle_radian = math.acos(cos_angle)
    angle_degree = math.degrees(angle_radian)

    return angle_degree


def show_index_angle(frame, result):
    h, w = frame.shape[:2]
    figers = {
        "Tro": (5, 6, 7, 8),
        "Giua": (9, 10, 11, 12),
        "Ap_ut": (13, 14, 15, 16),
        "Ut": (17, 18, 19, 20)
    }
    cv2.putText(
        frame, 
        "Name",
        (20, 330),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2,
    )
    cv2.putText(
        frame, 
        "DIP",
        (20, 360),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2,
    )
    cv2.putText(
        frame, 
        "PIP",
        (20, 390),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2,
    )

    for hand in result.hand_landmarks:
        for r, (name, indices) in enumerate(figers.items()):
            mcp_id, pip_id, dip_id, tip_id = indices

            mcp = (hand[mcp_id].x * w, hand[mcp_id].y * h)
            pip = (hand[pip_id].x * w, hand[pip_id].y * h)
            dip = (hand[dip_id].x * w, hand[dip_id].y * h)
            tip = (hand[tip_id].x * w, hand[tip_id].y * h)  

            pip_angle = round(cal_angle(mcp, pip, dip), 2)
            dip_angle = round(cal_angle(pip, dip, tip), 2)
            cv2.putText(
                frame, 
                f"{name}",
                (20 + (r + 1) * 70, 330),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
                2,
            )
            if pip_angle is not None:
                cv2.putText(
                    frame, 
                    f"{str(pip_angle)}",
                    (20 + (r + 1) * 70, 360),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 255),
                    2,
                )
            if dip_angle is not None:
                cv2.putText(
                    frame, 
                    f"{str(dip_angle)}",
                    (20 + (r + 1) * 70, 390),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 0),
                    2,
                ) 
        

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

# def show_index_states(frame, result):
#     h, w = frame.shape[:2]
#     for hand in result.hand_landmarks:
#         state = get_index_state(hand, w, h, indices)
#         color = None
#         text = None
#         if state == 1:
#             text = "Index: Duoi(1)"
#             color = (0, 255, 0)
#         elif state == 0:
#             text = "Index: Gap(0)"
#             color = (0, 0, 255)
#         else:
#             text = "Index: Chua xac dinh"
#             color = (255, 0, 0)
#         cv2.putText(
#             frame, 
#             text,
#             (20, 140),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.7,
#             color, 
#             2,
#         )


def show_finger_state(frame, result):
    h, w = frame.shape[:2]
    figers = {
        "Tro": (5, 6, 7, 8),
        "Giua": (9, 10, 11, 12),
        "Ap_ut": (13, 14, 15, 16),
        "Ut": (17, 18, 19, 20)
    }
    for hand in result.hand_landmarks:
        for r, (name, indices) in enumerate(figers.items()):
            state = get_index_state(hand, w, h, indices)
            if state == 1:
                status = "Duoi(1)"
                color = (0, 255, 0)
            elif state == 0:
                status = "Gap(0)"
                color = (0, 0, 255)
            else:
                status = "Chua xac dinh"
                color = (0, 255, 255)
            cv2.putText(
                frame, 
                f"{name}: {status}",
                (20, 180 + r * 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
            )

angle_cai = None
def get_thumb_state(hand, w, h):
    global angle_cai
    angle_cai = None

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
    angle_cai = ip_angle
    if ip_angle is None:
        return None
    
    # Các ngưỡng ban đầu để thử nghiệm.
    if ratio >= 1.35 and ip_angle >= 150:
        return 1

    if ratio <= 1.35 or ip_angle <=150:
        return 0

    return None

def show_thumb_state(frame, result):
    h, w = frame.shape[:2]

    for hand in result.hand_landmarks:
        state = get_thumb_state(hand, w, h)

        if state == 1:
            text = "Cai: DUOI (1)"
            color = (0, 255, 0)

        elif state == 0:
            text = "Cai: GAP (0)"
            color = (0, 0, 255)

        else:
            text = "Cai: CHUA RO"
            color = (0, 255, 255)

        cv2.putText(
            frame,
            text,
            (20, 300),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        cv2.putText(
            frame, 
            "Cai",
            (20 + (4 + 1) * 70, 330),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2,
        ) 
        cv2.putText(
            frame, 
            f"{str(round(angle_cai, 2))}",
            (20 + (4 + 1) * 70, 360),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2,
        ) 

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
    commands = {
        (0, 0, 0, 0, 0): ("S", "Dung"),
        (0, 1, 0, 0, 0): ("L", "Re trai"),
        (0, 1, 1, 0, 0): ("R", "Re phai"),
        (0, 1, 1, 1, 0): ("B", "Di lui"),
        (0, 1, 1, 1, 1): ("F", "Di toi"),
    }

    if None in pattern:
        return "S", "Ngon tay chua ro"

    return commands.get(
        pattern,
        ("S", "Cu chi ngoai bang"),
    )

def get_gesture(frame, result):
    # Không tìm thấy tay.
    if not result.hand_landmarks:
        return None, "S", "Khong thay tay"

    h, w = frame.shape[:2]

    # Chương trình hiện cấu hình nhận tối đa một bàn tay.
    hand = result.hand_landmarks[0]

    pattern = get_hand_pattern(hand, w, h)

    command, description = recognize_gesture(pattern)

    return pattern, command, description

def show_gesture(frame, pattern, command, description):
    if pattern is None:
        pattern_text = "-----"

    else:
        characters = []

        for state in pattern:
            if state is None:
                characters.append("?")
            else:
                characters.append(str(state))

        pattern_text = "".join(characters)

    cv2.putText(
        frame,
        f"Pattern: {pattern_text}",
        (20, 430),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2,
    )

    cv2.putText(
        frame,
        f"Raw: {command} - {description}",
        (20, 460),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
    )

def main ():
    cam = cv2.VideoCapture(0)
    if cam.isOpened() == False:
        print("Khong the mo duoc camera")
        print("Hay kiem tra quyen camera va cac ung dung lien quan")
        cam.release()
        return 

    #Su dung camera
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    pTime = 0

    # detector = htm.handDetector(detectionCon=0.55)

    try:
        with create_detector() as detector:
            s_time = time.monotonic()
            p_time = None
            p_time_stamp_ms = - 1
            while True:
                check, frame = cam.read()
                if check == False:
                    print("Khong the doc khung hinh")
                    break
                frame = cv2.flip(frame, 1)
                c_time = time.monotonic()
                fps = 0.0
                if p_time is not None:
                    elapsed = c_time - p_time
                    if elapsed > 0:
                        fps = 1.0/elapsed
                p_time = c_time
                timestamp_ms = int((c_time-s_time)*1000)
                timestamp_ms = max(timestamp_ms, p_time_stamp_ms+1)
                p_time_stamp_ms = timestamp_ms

                # frame = detector.findHands(frame)
                # lmsList = detector.findPosition(frame, draw=False) #Phat hien vi tri
                # print(lmsList)

                # #Viet FPS
                # cTime = time.time()
                # fps=1/(cTime-pTime)
                # pTime = cTime

                result = hand_detector(frame, detector, timestamp_ms,)
                draw_hand(frame, result)
                draw_box(frame, result)
                show_index_angle(frame, result)
                show_finger_state(frame, result)
                show_thumb_state(frame, result)

                pattern, command, description = get_gesture(
                    frame,
                    result,
                )
                show_gesture(frame, pattern, command,description,)

                #show_index_angle(frame, result)
                #Show PFS len tren man hinh
                cv2.putText(frame, f"FPS:{int(fps)}", (150, 70), cv2.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 1)
                cv2.imshow("Hand Guester Controller", frame)

                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), ord("Q"), 27):
                    break
                if cv2.getWindowProperty(
                    "Hand Guester Controller",
                    cv2.WND_PROP_VISIBLE
                ) < 1:
                    break
    finally:
        cam.release()
        cv2.destroyAllWindows()
        print("Da ket thuc chuon tring")

if __name__ == "__main__":
    main()
