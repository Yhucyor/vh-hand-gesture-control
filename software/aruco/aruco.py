import cv2
import numpy as np


def create_detector():
    dictionary = cv2.aruco.getPredefinedDictionary(
        cv2.aruco.DICT_4X4_50
    )

    parameters = cv2.aruco.DetectorParameters()

    detector = cv2.aruco.ArucoDetector(
        dictionary,
        parameters
    )

    return detector

def detect_aruco(frame, detector):
    # Chuyen anh mau sang anh xam
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Phat hien cac ma ArUco
    corners, ids, rejected = detector.detectMarkers(gray)

    return corners, ids

def get_offset(cx, w):
    camera_x = w / 2

    error_x = cx - camera_x

    return error_x

def get_center(points):
    cx = np.mean(points[:, 0])
    cy = np.mean(points[:, 1])

    return cx, cy

def find_target(corners, ids, target_id):
    if ids is None:
        return None

    indices = np.where(ids.flatten() == target_id)[0]

    if len(indices) != 1:
        return None

    index = indices[0]

    points = corners[index][0]

    return points

def draw_aruco(frame, corners, ids, points):
    h, w = frame.shape[:2]

    # Tam camera
    camera_x = w // 2
    camera_y = h // 2

    # Ve duong thang chia doi khung hinh
    cv2.line(
        frame,
        (camera_x, 0),
        (camera_x, h - 1),
        (255, 255, 0),
        1
    )

    # Ve tam camera
    cv2.circle(
        frame,
        (camera_x, camera_y),
        5,
        (255, 0, 0),
        -1
    )

    # Ve duong bao cac ma ArUco
    if ids is not None and len(ids) > 0:
        cv2.aruco.drawDetectedMarkers(
            frame, corners, ids
        )

    # Khong tim thay muc tieu
    if points is None:
        return

    # Tinh tam muc tieu
    cx, cy = get_center(points)

    # Tinh do lech
    error_x = get_offset(cx, w)

    # Ve duong noi hai tam
    cv2.line(
        frame,
        (camera_x, camera_y),
        (int(cx), int(cy)),
        (0, 255, 255),
        2
    )

    # Ve tam muc tieu
    cv2.circle(
        frame,
        (int(cx), int(cy)),
        5,
        (0, 0, 255),
        -1
    )

    # Hien thi toa do tam muc tieu
    cv2.putText(
        frame,
        f"Center: ({cx:.1f}, {cy:.1f})",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2
    )

    # Hien thi do lech
    cv2.putText(
        frame,
        f"Error X: {error_x:.1f} px",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2
    )

if __name__ == "__main__":
    cam = cv2.VideoCapture(0)

    detector = create_detector()

    target_id = 7

    while True:
        check, frame = cam.read()
        if not check or frame is None or not frame.size:
            print("Khong doc duoc camera")
            break

        # Phat hien ma ArUco
        corners, ids = detect_aruco(frame, detector)

        # Tim muc tieu
        points = find_target(corners, ids, target_id)

        # Hien thi ket qua
        draw_aruco(frame, corners, ids, points)

        cv2.imshow("ArUco Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cam.release()
    cv2.destroyAllWindows()
