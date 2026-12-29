# VH-Smart Car

Ứng dụng Python điều khiển xe bằng **cử chỉ tay (MANUAL)** hoặc **bám mã ArUco (AUTO)**. MediaPipe nhận diện bàn tay, OpenCV tìm mã và ước lượng độ sâu. Dashboard hiển thị lệnh, lý do chọn lệnh và tốc độ xử lý ảnh.

Để thử cử chỉ bằng webcam mà không gửi lệnh đến xe, chạy `python main.py --local` trong thư mục `software/`. Nếu chưa có camera, bạn vẫn có thể chạy [bộ kiểm thử](software/tests/).

> **Phạm vi phần cứng**
> Dashboard mặc định dò Bluetooth và có thể gửi lệnh qua HC-05. Xem [hướng dẫn nạp firmware Arduino Uno R3 và ESP32-S3 CAM](hardware/README.md). Firmware Arduino giữ lệnh cuối khi mất kết nối. Chức năng né vật cản chỉ có trong mô phỏng cục bộ với camera đường.

![Xe VH-Smart Car thực tế với bốn bánh, bộ pin và mạch điều khiển](docs/images/vh-smart-car.png)

![Bảng điều khiển VH-Smart Car ở chế độ MANUAL với các điểm mốc trên bàn tay](docs/images/vh-smart-car-manual.png)

*Ở chế độ MANUAL, webcam nhận diện bàn tay và hiển thị các điểm mốc trên từng ngón. Trong ảnh, chương trình đang tạm dừng.*

![Thử nghiệm VH-Smart Car ở chế độ AUTO](docs/images/vh-smart-car-auto.png)

*Bên trái là bảng điều khiển khi camera ESP32-S3 nhận diện mã ArUco ID 7. Bên phải là xe trên đường thử.*

## 1. Cài đặt trên Windows

Mở PowerShell tại thư mục gốc của dự án. Nếu đã có `.venv`, bỏ qua lệnh đầu tiên. Môi trường đã kiểm thử dùng Python 3.14.5.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r software/requirements.txt
cd software
```

Các lệnh bên dưới chạy trong **`software/`**. Giữ model tại [models/hand_landmarker.task](software/models/hand_landmarker.task).

## 2. Chọn cách chạy

| Mục đích | Lệnh | Nguồn hình ảnh | Gửi lệnh đến xe |
|---|---|---|---|
| Thử cử chỉ | `python main.py --local` | Webcam số 0 | Không |
| Thử né vật cản | `python main.py --camera 0 --road-camera 1` | Webcam tay và camera đường | Không |
| Thử Dashboard | `python main.py --sim` | Webcam và luồng ESP32 | Không |
| Kết nối xe | `python main.py` | Webcam và luồng ESP32 | Có, khi Bluetooth kết nối |

`--sim` chỉ tắt Bluetooth. Dashboard vẫn mở webcam và kết nối luồng MJPEG. Khi truyền `--road-camera`, chương trình tự chuyển sang chế độ cục bộ. Hai camera phải có chỉ số khác nhau.

### Phím trong chương trình chính

| Phím | Tác dụng |
|---|---|
| **M** / **A** | Chọn MANUAL / AUTO, xóa bộ đếm và giữ dừng |
| **N** | Bắt đầu lượt mới hoặc chạy lại sau khi dừng |
| **Space** | Dừng và chờ nhấn N |
| **I** | Bật hoặc tắt số thứ tự điểm mốc và góc khớp tay |
| **C** | Lấy mẫu sàn trống khi dùng `--road-camera` |
| **Q** / **Esc** | Thoát |

Chương trình khởi động ở MANUAL và chờ **N**. Với hai camera, cố định camera đường, dọn trống vùng sàn rồi nhấn **C** trước **N**. Xem [hướng dẫn thử né vật cản](docs/obstacle.md).

## 3. MANUAL · Điều khiển bằng tay

Chạy `python main.py --local`, nhấn **N** và đưa một bàn tay vào khung hình. Mẫu gồm năm chữ số theo thứ tự **cái, trỏ, giữa, áp út, út**. Số 1 nghĩa là duỗi, số 0 nghĩa là gập.

| Cử chỉ | Mẫu | Lệnh | Hành động |
|---|---|---|---|
| Nắm tay | `00000` | `S` | Dừng |
| Duỗi ngón trỏ | `01000` | `L` | Rẽ trái |
| Duỗi ngón trỏ và giữa | `01100` | `R` | Rẽ phải |
| Duỗi ngón trỏ, giữa và áp út | `01110` | `B` | Lùi |
| Duỗi bốn ngón, gập ngón cái | `01111` | `F` | Tiến |

Lệnh di chuyển cần ba khung hình liên tiếp có cùng cử chỉ. Bộ điều khiển trả về `S` ngay khi không thấy tay, thấy nhiều tay, nhận dạng không rõ hoặc gặp mẫu ngoài bảng. Xem [sơ đồ 21 điểm mốc](docs/images/hand-landmarks.png).

## 4. AUTO · Bám mã ArUco

1. Dùng [mã ID 7](docs/images/aruco_id_7.png) thuộc bộ `DICT_4X4_50` hoặc [in bản A4](docs/images/aruco_id_7_A4.pdf). Đo cạnh ngoài viền đen theo mm, bỏ phần lề trắng.
2. [Hiệu chỉnh camera](docs/calibration.md) dùng để nhìn mã. File `camera_params.npz` phải đúng camera và độ phân giải.
3. Chạy với `--params`, nhấn **A** rồi **N**. Đặt một mã ID 7 trong khung hình.

Ví dụ dưới đây dùng phiên cam0 640 × 480 có sẵn trong dự án, mã cạnh 45 mm và ngưỡng dừng 30 cm. Thay các giá trị theo thiết bị thực tế.

```powershell
$params = "calibration/images/cam0_640x480_20261221_203831_984275/camera_params.npz"
python main.py --local --camera 0 --params $params --marker-mm 45 --stop-cm 30
```

Ở chế độ cục bộ, AUTO dùng webcam chính hoặc camera đường nếu có `--road-camera`. Dashboard dùng ESP32. Nếu bỏ qua `--params`, chế độ cục bộ không bật AUTO, còn Dashboard chọn đường dẫn `camera_params.npz` xếp cuối theo tên trong `calibration/`. **Hãy chỉ định file của ESP32 khi dùng Dashboard** vì hai camera cùng độ phân giải vẫn có thể cần thông số khác nhau.

Theo [cấu hình mặc định](software/config.py), xe nhận lệnh tiến khi tâm mã nằm trong vùng ±5% chiều rộng ảnh quanh trục giữa và mã còn xa. Khi độ sâu Z từ camera đến tâm mã còn 30 cm hoặc ít hơn, bộ điều khiển trả về `S` ngay cả khi mã lệch. Sau ba khung hình liên tiếp vừa gần vừa ở giữa, trạng thái chuyển sang `ARRIVED` và giữ dừng đến lượt mới.

## 5. Dashboard · ESP32 và Bluetooth

Thay URL bên dưới bằng địa chỉ luồng MJPEG thực tế. Thử Dashboard với Bluetooth tắt trước khi kết nối xe.

```powershell
python main.py --sim --esp32-url "http://192.168.100.23/stream"
python main.py --list-ports
```

Sau khi ghép đôi HC-05, dùng `python main.py --port COM5` với cổng thực tế. Mặc định chương trình tự tìm cổng và dùng 9600 baud. Dashboard yêu cầu Bluetooth kết nối trước khi nhận phím **N** nếu không có `--sim`. Khi kết nối lại, nhấn **N** để tiếp tục. Xem [kết nối HC-05, RFCOMM và giới hạn phần cứng](docs/bluetooth.md).

## 6. Kiểm thử và xử lý lỗi

```powershell
python -m unittest discover -s tests -v
python main.py --help
```

Bộ kiểm thử dùng dữ liệu mô phỏng và thiết bị giả lập. Cần kiểm tra riêng camera, kết nối Bluetooth và phản ứng của xe thực tế.

| Trạng thái | Cách kiểm tra |
|---|---|
| `PAUSED` | Nhấn N sau khi chọn chế độ. Kiểm tra Bluetooth nếu chạy với xe. |
| `NO_CALIBRATION` / `SIZE_MISMATCH` | Kiểm tra đường dẫn `--params` và kích thước ảnh đầu vào. |
| `NO_TARGET` | Đưa đúng một mã ID 7 vào ảnh, để lộ đủ bốn góc. |
| `ESP32_DISCONNECTED` | Kiểm tra mạng và URL MJPEG. Khi có hình trở lại, nhấn N. |
| `CHECK FLOOR - C` | Dọn vùng quan sát, nhấn C lấy lại mẫu sàn rồi nhấn N. |
| `STALE` / `FRAME_DELAY` | Kiểm tra khung hình bị đứng hoặc thời gian xử lý vượt 0,5 giây. |

## 7. Cấu trúc thư mục

Sơ đồ rút gọn dưới đây hiển thị các tệp chính. Chạy ứng dụng Python từ `software/`. Khi nạp firmware, mở thư mục chứa `platformio.ini` của từng bo mạch trong PlatformIO.

```text
vh-hand-gesture-control/
├── README.md
├── docs/
│   ├── architecture.md
│   ├── bluetooth.md
│   ├── calibration.md
│   ├── obstacle.md
│   ├── images/                    # Ảnh xe, Dashboard và mã ArUco
│   └── reports/
│       └── CALIBRATION_VH.html
├── hardware/
│   ├── README.md                  # Hướng dẫn nạp firmware
│   ├── arduino/
│   │   └── car_controller/        # Arduino Uno R3
│   │       ├── platformio.ini
│   │       └── src/main.cpp
│   └── esp32_s3_cam/              # Camera và luồng MJPEG
│       ├── platformio.ini
│       ├── include/wifi_config.example.h
│       └── src/main.cpp
└── software/
    ├── main.py                    # Khởi chạy Dashboard hoặc chế độ cục bộ
    ├── config.py                  # Thông số mặc định
    ├── requirements.txt
    ├── vision/
    │   ├── hand.py                # Lấy 21 điểm mốc bàn tay
    │   ├── gesture.py             # Tính góc khớp và nhận diện cử chỉ
    │   ├── aruco.py               # Phát hiện và chọn mã đích
    │   ├── distance.py            # Ước lượng độ sâu Z
    │   └── obstacle.py            # Phân tích vùng sàn và vật cản
    ├── control/
    │   ├── drive.py               # Chuyển chế độ và chọn lệnh
    │   └── auto.py                # Bám mã và xác nhận đến đích
    ├── devices/
    │   ├── camera.py
    │   └── bluetooth.py
    ├── ui/
    │   └── dashboard.py
    ├── models/
    │   └── hand_landmarker.task
    ├── calibration/
    │   ├── calibrate_camera.py
    │   ├── check_calibration.py
    │   ├── refine_calibration.py
    │   └── images/                # Ảnh bàn cờ và thông số từng phiên
    ├── demos/                     # Chế độ cục bộ và công cụ thử riêng
    └── tests/                     # Kiểm thử tự động
```

### Liên kết nhanh

| Đường dẫn | Vai trò |
|---|---|
| [Arduino Uno R3](hardware/arduino/car_controller/) · [ESP32-S3 CAM](hardware/esp32_s3_cam/) | Điều khiển động cơ và truyền hình ảnh |
| [main.py](software/main.py) · [config.py](software/config.py) | Chọn chế độ chạy và thiết lập mặc định |
| [vision/](software/vision/) | Bàn tay, cử chỉ, ArUco, độ sâu và vật cản |
| [control/](software/control/) | Chọn lệnh, xác nhận cử chỉ, bám đích và điều tiết xung rẽ |
| [devices/](software/devices/) · [ui/](software/ui/) | Camera, luồng MJPEG, Bluetooth và giao diện |
| [calibration/](software/calibration/) · [models/](software/models/) | Công cụ hiệu chỉnh, dữ liệu camera và model bàn tay |
| [demos/](software/demos/) · [tests/](software/tests/) | Chương trình thử riêng và kiểm thử tự động |

Để thử từng tính năng, chạy `python -m demos.aruco_demo`, `python -m demos.distance_demo`, `python -m demos.auto_demo --help` hoặc `python -m demos.obstacle_demo`.

[Kiến trúc và thuật toán](docs/architecture.md) · [Báo cáo hiệu chỉnh cam0](docs/reports/CALIBRATION_VH.html)
