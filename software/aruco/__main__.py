import cv2

from . import create_detector, detect_aruco, draw_aruco, find_target


def main():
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


if __name__ == "__main__":
    main()
