# Kế hoạch sắp xếp thư mục VH-Smart Car

Đề xuất đặt hai thư mục mã nguồn ở gốc `Project_Guester`. Thư mục `hardware/` chứa firmware nạp lên Arduino. Thư mục `software/` chứa chương trình Python chạy trên máy tính để nhận diện cử chỉ và sau này gửi lệnh cho xe. Tài liệu dùng chung nằm trong `docs/`.

## Hiện trạng

- [main.py](../main.py) đọc webcam, dùng MediaPipe Hand Landmarker để nhận diện cử chỉ và hiển thị lệnh `F`, `B`, `L`, `R`, `S`. Chương trình hiện dừng ở bước hiển thị lệnh, còn bộ lọc thời gian và gửi lệnh qua cổng COM là các bước triển khai sau.
- [test.py](../test.py) là chương trình chạy thử webcam và điểm mốc bàn tay. [hand.py](../hand.py) là mã thử nghiệm trước đó dùng `mp.solutions.hands`. Luồng chạy chính đang dùng MediaPipe Tasks trực tiếp trong `main.py`.
- [Hướng dẫn kết nối Python–Arduino–HC-05](HUONG_DAN_KET_NOI_PYTHON_ARDUINO_HC05.md) có mẫu sketch USB, Bluetooth và firmware điều khiển động cơ. Hiện các sketch nằm trong tài liệu, chưa có file `.ino` riêng. Bộ gửi Serial phía Python cũng mới có mã mẫu trong hướng dẫn.

## Cấu trúc đề xuất

```text
Project_Guester/
├── hardware/
│   └── arduino/
│       ├── usb_echo/
│       │   └── usb_echo.ino
│       ├── bluetooth_echo/
│       │   └── bluetooth_echo.ino
│       └── car_controller/
│           └── car_controller.ino
├── software/
│   ├── main.py
│   ├── hand.py
│   ├── test.py
│   ├── requirements.txt
│   ├── models/
│   │   └── hand_landmarker.task
│   └── src/
│       └── __init__.py
├── docs/
│   ├── img/
│   │   └── hand-landmarks.png
│   ├── README.md
│   ├── HUONG_DAN_KET_NOI_PYTHON_ARDUINO_HC05.md
│   ├── KE_HOACH_NE_VAT_CAN.md
│   └── KE_HOACH_SAP_XEP_THU_MUC.md
├── .gitignore
├── README.md
└── task.txt
```

Ba file `.ino` là vị trí dự kiến khi đưa các ví dụ từ hướng dẫn ra thành sketch. Mỗi sketch Arduino có một thư mục riêng trùng tên với file chính. Khi triển khai giao tiếp với xe, đặt bộ gửi Serial ở `software/src/serial_controller.py`. Phần nhận lệnh và điều khiển động cơ nằm trong `hardware/arduino/car_controller/`.

## Chuyển các file hiện có

| Vị trí hiện tại | Vị trí đề xuất | Ghi chú |
|---|---|---|
| `main.py` | `software/main.py` | Chương trình chính nhận diện cử chỉ |
| `test.py` | `software/test.py` | Chạy thủ công để kiểm tra webcam và điểm mốc |
| `hand.py` | `software/hand.py` | Mã thử nghiệm MediaPipe cũ |
| `requirements.txt` | `software/requirements.txt` | Danh sách thư viện Python |
| `models/` | `software/models/` | Mô hình MediaPipe dùng bởi `main.py` và `test.py` |
| `src/` | `software/src/` | Hiện có `__init__.py`. Dùng để đặt các module Python khi cần |

`main.py` và `test.py` đều tìm mô hình theo thư mục chứa chính file Python. Chuyển `models/` cùng hai file này để đường dẫn `models/hand_landmarker.task` tiếp tục hoạt động.

## Thứ tự thực hiện

1. Chạy thử `main.py` và `test.py` ở vị trí hiện tại để có kết quả đối chiếu, sau đó chuyển các file theo bảng trên. Giữ bước di chuyển riêng với các thay đổi thuật toán.
2. Cập nhật lệnh chạy và đường dẫn trong `README.md`. Đổi các liên kết đến `main.py`, `test.py` và `requirements.txt` trong kế hoạch né vật cản sang `../software/…`. Cập nhật cây thư mục và lệnh chạy trong hướng dẫn kết nối Arduino.
3. Thêm `.venv/`, `__pycache__/` và `*.pyc` vào `.gitignore`. Bỏ theo dõi `__pycache__/hand.cpython-314.pyc` đang có trong Git. Dùng môi trường ảo hiện tại ở gốc hoặc tạo lại nếu cần.
4. Chạy lại hai chương trình Python. Khi triển khai phần Arduino, tạo ba sketch từ các mẫu trong hướng dẫn và kiểm tra theo thứ tự USB, Bluetooth, rồi điều khiển động cơ. Bổ sung `pyserial` vào `software/requirements.txt` khi đưa phần gửi Serial vào mã nguồn.

## Kiểm tra sau khi chuyển

Từ gốc dự án trên Windows, dùng môi trường `.venv` hiện có.

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\software\requirements.txt
.\.venv\Scripts\python.exe .\software\main.py
.\.venv\Scripts\python.exe .\software\test.py
```

- `main.py` tải được mô hình, mở webcam và hiển thị lệnh theo cử chỉ. Khi bỏ tay khỏi khung hình, giao diện hiển thị `S`.
- `test.py` tải được mô hình và hiển thị điểm mốc tay.
- Các liên kết nội bộ và hình minh họa trong README và tài liệu trỏ đúng vị trí.
- Khi có file `.ino`, từng sketch mở từ thư mục tương ứng trong Arduino IDE. Kết quả giao tiếp USB, Bluetooth và điều khiển động cơ được kiểm tra theo hướng dẫn kết nối.
