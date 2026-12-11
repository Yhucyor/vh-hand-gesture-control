import cv2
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

    try:
        while True:
            check, frame = cam.read()
            if check == False:
                print("Khong the doc khung hinh")
                break
            frame = cv2.flip(frame, 1)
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
