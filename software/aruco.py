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


if __name__ == "__main__":
    cam = cv2.VideoCapture(0)

    detector = create_detector()

    while True:
        check, frame = cam.read()

        if not check:
            print("Khong doc duoc camera")
            break

        corners, ids = detect_aruco(frame, detector)

        if ids is not None:
            print("ID:", ids)
            print("Corners:", corners)

            cv2.aruco.drawDetectedMarkers(
                frame, corners, ids
            )

        cv2.imshow("ArUco Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cam.release()
    cv2.destroyAllWindows()