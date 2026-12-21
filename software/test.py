import time
from pathlib import Path

import cv2
import mediapipe as mp


def main():
    # Tìm mô hình theo vị trí của file main.py.
    thu_muc_du_an = Path(__file__).resolve().parent
    duong_dan_model = thu_muc_du_an / "models" / "hand_landmarker.task"

    if not duong_dan_model.is_file():
        print("Chua tim thay mo hinh:")
        print(duong_dan_model)
        return

    # Thiết lập bộ phát hiện bàn tay.
    cau_hinh = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_path=str(duong_dan_model)
        ),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_hands=1,
    )

    cam = cv2.VideoCapture(0)
    ten_cua_so = "Hand Gesture Controller"

    if not cam.isOpened():
        print("Khong the mo camera")
        cam.release()
        return

    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    moc_bat_dau = time.monotonic()
    thoi_gian_truoc = -1

    try:
        with mp.tasks.vision.HandLandmarker.create_from_options(
            cau_hinh
        ) as bo_phat_hien:

            while True:
                check, frame = cam.read()

                if not check:
                    print("Khong the doc khung hinh")
                    break

                frame = cv2.flip(frame, 1)

                # OpenCV dùng BGR, MediaPipe cần RGB.
                anh_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                anh_mediapipe = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=anh_rgb,
                )

                # Timestamp tính bằng mili giây và luôn tăng.
                thoi_gian_ms = int(
                    (time.monotonic() - moc_bat_dau) * 1000
                )
                thoi_gian_ms = max(
                    thoi_gian_ms, thoi_gian_truoc + 1
                )
                thoi_gian_truoc = thoi_gian_ms

                ket_qua = bo_phat_hien.detect_for_video(
                    anh_mediapipe, thoi_gian_ms
                )

                chieu_cao, chieu_rong = frame.shape[:2]

                # Mỗi phần tử tương ứng với một bàn tay tìm được.
                for ban_tay in ket_qua.hand_landmarks:
                    for diem in ban_tay:
                        x = int(diem.x * chieu_rong)
                        y = int(diem.y * chieu_cao)

                        cv2.circle(
                            frame,
                            (x, y),
                            4,
                            (0, 255, 0),
                            -1,
                        )

                cv2.imshow(ten_cua_so, frame)

                phim = cv2.waitKey(1) & 0xFF

                if phim in (ord("q"), ord("Q"), 27):
                    break

                if cv2.getWindowProperty(
                    ten_cua_so, cv2.WND_PROP_VISIBLE
                ) < 1:
                    break

    finally:
        cam.release()
        cv2.destroyAllWindows()
        print("Da ket thuc chuong trinh")


if __name__ == "__main__":
    main()