# VH-Smart Car · Điều khiển bằng cử chỉ tay và bám đích ArUco

VH-Smart Car dùng webcam để tạo lệnh điều khiển xe bốn bánh. Chương trình có hai chế độ trong cùng một cửa sổ. Người dùng có thể giơ tay để chọn hướng hoặc đưa mã ArUco vào khung hình để thử thuật toán tự căn hướng và dừng trước đích.

![Xe VH-Smart Car thực tế với bốn bánh, bộ pin và mạch điều khiển](docs/img/vh-smart-car.png)

![Bảng điều khiển VH-Smart Car ở chế độ MANUAL với các điểm mốc trên bàn tay](docs/img/vh-smart-car-manual.png)

*Ở chế độ MANUAL, webcam nhận diện bàn tay và hiển thị các điểm mốc trên từng ngón. Trong ảnh, chương trình đang tạm dừng.*

![Thử nghiệm VH-Smart Car ở chế độ AUTO](docs/img/vh-smart-car-auto.png)

*Bên trái là bảng điều khiển khi camera ESP32-S3 nhận diện mã ArUco ID 7. Bên phải là xe trên đường thử.*

| Chế độ | Đầu vào | Cách tạo lệnh |
|---|---|---|
| **MANUAL** | Một bàn tay | MediaPipe xác định 21 điểm mốc. Chương trình phân loại tư thế từng ngón và tra bảng cử chỉ. |
| **AUTO** | Một mã ArUco ID `7` và thông số camera | OpenCV xác định tâm mã, tính độ lệch ngang và ước lượng độ sâu để chọn hướng hoặc dừng. |

> **Phạm vi hiện tại** — [Chương trình chính](software/manual_atuo_controller.py) hiển thị lệnh và lý do trên PC. Chương trình chưa gửi lệnh qua HC-05, chưa điều khiển động cơ. Thêm `--road-camera 1` để bật [hỗ trợ né vật cản bằng camera](docs/CAMERA_AVOID.md). Trạng thái `ARRIVED` chỉ xác nhận điều kiện bằng hình ảnh.

[Cài đặt](#cài-đặt) · [Phím điều khiển](#2-phím-điều-khiển) · [Hiệu chỉnh camera](#hiệu-chỉnh-camera) · [Chạy hai chế độ](#chạy-hai-chế-độ) · [Xử lý lỗi](#xử-lý-lỗi-thường-gặp)

## 1. Chạy thử trên máy tính

Mở PowerShell tại thư mục gốc của dự án, nơi có `software/`, `hardware/` và `docs/`. Để thử MANUAL, bạn cần Python, webcam và mô hình nhận diện tay. Có thể chạy toàn bộ bản demo mà không cần kết nối xe.

### Cài đặt

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\software\requirements.txt
```

Bản demo cần NumPy, MediaPipe và bản OpenCV hỗ trợ mở cửa sổ cũng như nhận diện ArUco. Kiểm tra các thư viện trong môi trường đang dùng bằng lệnh sau.

```powershell
python -c "import cv2, mediapipe, numpy; print(cv2.__version__, cv2.aruco.ArucoDetector)"
```

Nếu chưa có `software/models/hand_landmarker.task`, tải mô hình bằng PowerShell. Đoạn lệnh này giữ nguyên file đã có.

```powershell
$model = ".\software\models\hand_landmarker.task"
if (-not (Test-Path -LiteralPath $model)) {
    New-Item -ItemType Directory -Force .\software\models | Out-Null
    $url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
    Invoke-WebRequest -Uri $url -OutFile $model
}
```

### Thử MANUAL trước

```powershell
python software/manual_atuo_controller.py --test
python software/manual_atuo_controller.py
```

Lệnh đầu kiểm tra logic chọn lệnh và chuyển chế độ, không mở webcam. Bản hiện tại trả về `OK - 60/60 (Task 7 - MANUAL / AUTO)` khi tất cả kiểm tra đều đạt.

Lệnh sau mở cửa sổ ở **MANUAL** và giữ `S`. Bấm vào cửa sổ camera, nhấn **N**, giơ ngón trỏ rồi nắm tay. Lệnh sẽ chuyển từ `L` sang `S`. Nếu chạy không có `--params`, bạn vẫn có thể thử MANUAL. Xem [phần thiết lập AUTO](#4-thiết-lập-auto) để chạy cả hai chế độ.

## 2. Phím điều khiển

| Phím | Chức năng |
|:---:|---|
| `M` | Chọn MANUAL, xóa lệnh cũ và giữ dừng |
| `A` | Chọn AUTO, xóa lệnh cũ và giữ dừng |
| `N` | Bắt đầu lượt mới trong chế độ đang chọn |
| `Space` | Dừng và giữ `S` cho đến khi nhấn `N` |
| `I` | Bật hoặc tắt chỉ số điểm mốc, góc khớp và trạng thái ngón trong MANUAL |
| `Q` hoặc `Esc` | Thoát và giải phóng camera |

Mỗi khung hình chỉ có một chế độ quyết định lệnh. Ví dụ, khi đang đi tới bằng cử chỉ, nhấn **A** sẽ đưa lệnh về `S`. Nhấn **N** để bắt đầu bám mã.

```mermaid
flowchart TD
    Start["Mở webcam ở MANUAL"] --> Wait["Giữ S · Chọn M hoặc A"]
    Wait -->|N| Mode{"Chế độ đã chọn"}
    Mode -->|MANUAL| Hand["Đọc tư thế một bàn tay"]
    Mode -->|AUTO| Tag["Đọc ID 7 và độ sâu Z"]
    Hand --> Cmd["Hiển thị lệnh và lý do"]
    Tag --> Cmd
    Cmd -->|Khung hình mới| Mode
    Cmd -->|M, A hoặc Space| Wait
```

## 3. MANUAL · Nhận diện cử chỉ

Ảnh được lật ngang như gương. Mỗi mẫu gồm năm vị trí theo thứ tự **cái, trỏ, giữa, áp út, út**. Giá trị `1` là duỗi, `0` là gập và `?` là chưa xác định.

| Cử chỉ | Mẫu ngón | Lệnh | Hành động |
|---|:---:|:---:|---|
| Nắm tay | `00000` | `S` | Dừng |
| Duỗi ngón trỏ | `01000` | `L` | Rẽ trái |
| Duỗi ngón trỏ và giữa | `01100` | `R` | Rẽ phải |
| Duỗi ngón trỏ, giữa và áp út | `01110` | `B` | Lùi |
| Duỗi bốn ngón, gập ngón cái | `01111` | `F` | Tiến |

Lệnh di chuyển chỉ có hiệu lực sau **3 khung hình liên tiếp** cùng cử chỉ. Khi đổi cử chỉ, chương trình trả về `S` trong lúc chờ xác nhận. Nắm tay, mất tay, phát hiện nhiều tay, xòe cả năm ngón hoặc có ngón chưa rõ đều cho `S` ngay.

<details>
<summary>Cách phân loại từng ngón và phân biệt tiến với lùi</summary>

![Sơ đồ 21 điểm mốc bàn tay](docs/img/hand-landmarks.png)

Với bốn ngón từ trỏ đến út, chương trình đo góc tại hai khớp PIP và DIP. Tỉ lệ duỗi bằng khoảng cách thẳng từ gốc đến đầu ngón chia cho tổng chiều dài ba đốt ngón.

| Trạng thái | Điều kiện trong mã nguồn |
|---|---|
| Duỗi | PIP ≥ 160°, DIP ≥ 150° và tỉ lệ ≥ 0,85 |
| Gập | Tỉ lệ ≤ 0,70 và ít nhất một trong hai góc ≤ 140° |
| Chưa rõ | Các trường hợp còn lại hoặc không tính được góc |

Ngón cái dùng góc IP và tỉ lệ giữa khoảng cách từ đầu ngón cái đến gốc ngón út với chiều rộng lòng bàn tay. Ngón cái được xem là duỗi khi góc IP ≥ 150° và tỉ lệ ≥ 1,35.

Hai mẫu `01110` và `01111` chỉ khác ở ngón út. Nếu chương trình nhầm giữa lùi và tiến, nhấn **I** để kiểm tra các điểm 17–20 và góc khớp của ngón út.

</details>

## 4. Thiết lập AUTO

AUTO sử dụng ảnh đúng chiều từ camera, mã **ID 7** thuộc bộ `DICT_4X4_50` và file hiệu chỉnh `.npz`. Nếu đã có file phù hợp với camera đang dùng, chuyển đến [bước chạy hai chế độ](#chạy-hai-chế-độ).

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

1. Đưa toàn bộ bảng vào ảnh. Khi thấy `OK 54/54`, nhấn **Space** để lưu một ảnh.
2. Thay đổi độ nghiêng, khoảng cách và vị trí của bảng. Chụp cả vùng giữa, hai bên và gần các góc ảnh. Nên chụp khoảng 20 ảnh rõ nét.
3. Nhấn **C** để tính thông số sau khi có ít nhất 10 ảnh hợp lệ. Chương trình lưu `camera_params.npz` trong thư mục của lần chụp và in đường dẫn ra terminal.

Có thể kiểm tra lại bộ ảnh hoặc so sánh các mô hình hiệu chỉnh bằng hai lệnh sau.

```powershell
python software/calibration/check_calibration.py
python software/calibration/refine_calibration.py
```

Lệnh đầu báo sai số chiếu lại theo từng ảnh. Lệnh thứ hai cần ít nhất 11 ảnh hợp lệ và có thể tạo bản thử `camera_params_trial_*.npz` riêng. Sai số chiếu lại được tính bằng pixel. Để đánh giá sai số theo centimet, hãy so sánh Z với thước ở nhiều khoảng cách, tại tâm và hai bên ảnh.

### Chạy hai chế độ

Dùng cùng camera, độ phân giải và mức thu phóng như lúc hiệu chỉnh. Đóng các chương trình khác đang sử dụng webcam. Trong PowerShell, liệt kê các file hiện có rồi nhập đường dẫn của bản đã kiểm tra.

```powershell
Get-ChildItem .\software\calibration\images -Recurse -Filter "camera_params*.npz" |
    Select-Object -ExpandProperty FullName

$params = (Read-Host "Duong dan file .npz").Trim('"')
if (Test-Path -LiteralPath $params -PathType Leaf) {
    python software/manual_atuo_controller.py --camera 0 --params "$params" --marker-mm 45 --stop-cm 30
} else {
    Write-Warning "Khong tim thay file .npz"
}
```

Nhấn **A**, sau đó nhấn **N**. Di chuyển mã sang trái, sang phải rồi đưa về giữa. Khi mã đã ở giữa, đưa mã lại gần để thử dừng. Nhấn **M** rồi **N** để quay lại điều khiển bằng tay.

### Cách AUTO chọn lệnh

Chương trình tính độ lệch ngang bằng hoành độ trung bình của bốn góc mã trừ nửa chiều rộng ảnh. Vùng giữa mở rộng **5% chiều rộng ảnh về mỗi phía** tính từ tâm. Với ảnh rộng 640 px, vùng này trải từ x = 288 đến x = 352. Hàm `solvePnP` ước lượng độ sâu Z dọc theo trục nhìn của camera.

| Tình huống với ngưỡng dừng 30 cm | Kết quả |
|---|---|
| Mất ID 7, thấy nhiều bản sao ID 7 hoặc Z không hợp lệ | `S`, xóa bộ đếm xác nhận |
| Mã còn xa, chưa đủ 3 khung hình hợp lệ liên tiếp | `S` · `CONFIRM_ID` |
| Đã xác nhận, mã còn xa và lệch trái hoặc phải | `L` hoặc `R` |
| Đã xác nhận, mã còn xa và nằm trong vùng giữa | `F` |
| Z ≤ 30 cm nhưng mã lệch tâm | `S` · `NEAR_OFF_CENTER` |
| Z ≤ 30 cm và mã ở giữa | Dừng ngay. Sau 3 khung hình liên tiếp đạt cả hai điều kiện, báo `ARRIVED` |
| Đã báo `ARRIVED` | Giữ `S` kể cả khi mã lùi ra xa. Nhấn `N` để bắt đầu lượt mới |

Nếu đã vào vùng dừng nhưng chưa báo `ARRIVED`, chương trình giữ `S` khi Z dao động trở lại trong khoảng `30 < Z ≤ 33 cm`. Muốn di chuyển tiếp, Z phải vượt 33 cm trong 3 khung hình liên tiếp. Khoảng đệm 3 cm giúp tránh chuyển qua lại giữa tiến và dừng.

**Z được đo từ camera.** Khoảng cách từ đầu xe tới đích còn phụ thuộc vị trí lắp camera. Một vật nằm giữa camera và mã vẫn có thể chắn đường dù mã còn nhìn thấy.

## 5. Mã nguồn và kiểm thử

| Thành phần | Vai trò |
|---|---|
| [`software/manual_atuo_controller.py`](software/manual_atuo_controller.py) | Quản lý webcam, cử chỉ, bàn phím, giao diện và chế độ hoạt động |
| [`aruco/`](software/aruco/) | Phát hiện mã, chọn đúng ID và tính tâm mã |
| `aruco_distance.py` | Đọc thông số hiệu chỉnh và ước lượng Z |
| `auto_control.py` | Chọn hướng, xác nhận đích và giữ dừng |
| [`software/calibration/`](software/calibration/) | Chụp bảng, hiệu chỉnh và đánh giá thông số camera |
| [`hardware/arduino/`](hardware/arduino/) | Các sketch thử USB, Bluetooth và bộ điều khiển xe |
| [`docs/`](docs/) | Hình minh họa, hướng dẫn kết nối và kế hoạch phát triển |

Chương trình chính tìm từng module ArUco trong `software/` trước, sau đó đến `software/src/`. Nên giữ ba module cùng thư mục và tránh để hai bản khác nhau của cùng một file.

Để kiểm tra riêng phần đo Z và điều hướng, chạy từ thư mục gốc.

```powershell
$modules = if (Test-Path .\software\auto_control.py) { ".\software" } else { ".\software\src" }
python "$modules\aruco_distance.py" --test
python "$modules\auto_control.py" --test
```

Hai bài kiểm tra này dùng dữ liệu mô phỏng để kiểm tra phép tính độ sâu và quyết định điều hướng. Khi dùng webcam, hãy thử che mã lúc AUTO đang hiện `F`, đưa hai tay vào ảnh ở MANUAL và đổi chế độ khi đang có lệnh di chuyển. Cả ba trường hợp đều phải trả về `S`.

### Xử lý lỗi thường gặp

| Hiện tượng | Cách kiểm tra |
|---|---|
| `PAUSED` sau khi mở ứng dụng hoặc đổi chế độ | Chọn cửa sổ camera và nhấn `N` |
| `NO_HAND_MODEL` | Kiểm tra môi trường Python, MediaPipe và file `software/models/hand_landmarker.task` |
| `NO_CALIBRATION` | Chạy lại chương trình với `--params` trỏ đến file `.npz` |
| `SIZE_MISMATCH` | Đối chiếu độ phân giải thực tế với `image_size` trong file hiệu chỉnh |
| `NO_TARGET` | Kiểm tra đúng bộ mã, ID 7, viền trắng và số bản sao trong ảnh |
| `FRAME_DELAY` | Thời gian giữa hai lượt xử lý vượt 0,5 giây. Kiểm tra webcam và tải xử lý trên máy |
| Camera không mở hoặc không đọc được ảnh | Đóng ứng dụng đang giữ webcam, kiểm tra quyền truy cập và chỉ số `--camera` |

## 6. Phần cứng và hướng phát triển

- Tích hợp gửi lệnh `F`, `B`, `L`, `R`, `S` qua HC-05 và cho Arduino tự dừng khi mất liên lạc.
- Lắp camera lên xe, hiệu chỉnh lại và đo quãng đường xe đi thêm sau lệnh dừng.
- Bổ sung cảm biến phía trước để phát hiện vật chắn, sau đó thử né vật cản và tìm lại ID 7.

Xem [hướng dẫn kết nối Python, Arduino và HC-05](docs/HUONG_DAN_KET_NOI_PYTHON_ARDUINO_HC05.md) và [kế hoạch né vật cản](docs/KE_HOACH_NE_VAT_CAN.md).

Ảnh webcam và thông số hiệu chỉnh gắn với từng thiết bị. Nên giữ `software/calibration/images/` ở máy cục bộ và thêm thư mục này vào `.gitignore`.

## Tài liệu tham khảo

- [MediaPipe Hand Landmarker cho Python](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python)
- [OpenCV · Phát hiện mã ArUco](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html)
- [OpenCV · Hiệu chỉnh camera](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html)
- [OpenCV · Ước lượng tư thế bằng solvePnP](https://docs.opencv.org/4.x/d5/d1f/calib3d_solvePnP.html)
