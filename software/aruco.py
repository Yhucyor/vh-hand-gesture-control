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

if __name__ == "__main__":
    cam = cv2.VideoCapture(0)

    detector = create_detector()

    while True:
        check, frame = cam.read()

        if not check:
            print("Khong doc duoc camera")
            break

        corners, ids = detect_aruco(frame, detector)

        if ids is not None and len(ids) > 0:
            cv2.aruco.drawDetectedMarkers(
                frame, corners, ids
            )

        points = find_target(corners, ids, 7)

        if points is not None:
            cx, cy = get_center(points)

            print("Center:", cx, cy)

            cv2.circle(
                frame,
                (int(cx), int(cy)),
                5,
                (0, 0, 255),
                -1
            )

            cv2.putText(
                frame,
                f"Center: ({cx:.1f}, {cy:.1f})",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2
            )

        cv2.imshow("ArUco Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cam.release()
    cv2.destroyAllWindows()