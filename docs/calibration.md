# Hiệu chỉnh camera

Chạy PowerShell từ thư mục gốc của dự án. [Mã ID 7](images/aruco_id_7.png) · [Bản in A4](images/aruco_id_7_A4.pdf) · [Báo cáo phiên cam0](reports/CALIBRATION_VH.html)

### Chuẩn bị bảng và mã đích

| Vật mẫu | Thông số | Giá trị minh họa |
|---|---|---|
| Bảng ô vuông 10 × 7 ô, có 9 × 6 góc trong | `--square-mm` là cạnh **một ô** | 7 mm |
| Mã ArUco ID 7 | `--marker-mm` là cạnh **toàn bộ mã**, đo từ mép ngoài viền đen, bỏ lề trắng | 45 mm |
| Ngưỡng dừng mô phỏng | `--stop-cm` là độ sâu Z từ camera đến tâm mã | 30 cm |

Đo lại hai kích thước sau khi in hoặc mở ảnh trên điện thoại. Giữ nguyên mức thu phóng trong lúc thử.

<details>
<summary>Tạo hai ảnh mẫu bằng OpenCV nếu chưa có sẵn</summary>

Chạy toàn bộ khối sau trong PowerShell. Hai ảnh PNG được lưu trong `software/calibration/images/patterns/`.

```powershell
@'
from pathlib import Path
import cv2
import numpy as np

out = Path("software/calibration/images/patterns")
out.mkdir(parents=True, exist_ok=True)
dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
marker = cv2.aruco.generateImageMarker(dictionary, 7, 600)
board = (np.indices((7, 10)).sum(axis=0) % 2 * 255).astype("uint8")
board = np.repeat(np.repeat(board, 100, axis=0), 100, axis=1)
for name, image in [("aruco_id_7.png", marker), ("chessboard_9x6.png", board)]:
    path = out / name
    if not path.exists():
        ok, data = cv2.imencode(".png", np.pad(image, 100, constant_values=255))
        if not ok:
            raise RuntimeError(name)
        path.write_bytes(data.tobytes())
    print(path)
'@ | python '-'
```

</details>

### Hiệu chỉnh camera

Ví dụ sau dùng webcam số 0 và bảng có cạnh mỗi ô đo được 7 mm.

```powershell
python software/calibration/calibrate_camera.py --camera 0 --square-mm 7
```

Với ESP32, thay `--camera 0` bằng `--esp-url http://192.168.100.23/stream` và chỉnh địa chỉ theo thiết bị. Dashboard dùng tùy chọn `--esp32-url` cho cùng luồng ảnh.

1. Đưa toàn bộ bảng vào ảnh. Khi thấy `OK 54/54`, nhấn **Space** để lưu một ảnh.
2. Thay đổi độ nghiêng, khoảng cách và vị trí của bảng. Chụp cả vùng giữa, hai bên và gần các góc ảnh. Nên chụp khoảng 20 ảnh rõ nét.
3. Nhấn **C** để tính thông số sau khi có ít nhất 10 ảnh hợp lệ. Chương trình lưu `camera_params.npz` trong thư mục của lần chụp và in đường dẫn ra terminal.

Có thể kiểm tra lại bộ ảnh hoặc so sánh các mô hình hiệu chỉnh bằng hai lệnh sau.

```powershell
python software/calibration/check_calibration.py
python software/calibration/refine_calibration.py
```

Lệnh đầu báo sai số chiếu lại theo từng ảnh. Lệnh thứ hai cần ít nhất 11 ảnh hợp lệ và có thể tạo bản thử `camera_params_trial_*.npz` riêng. Sai số chiếu lại được tính bằng pixel. Để đánh giá sai số theo centimet, hãy so sánh Z với thước ở nhiều khoảng cách, tại tâm và hai bên ảnh.
