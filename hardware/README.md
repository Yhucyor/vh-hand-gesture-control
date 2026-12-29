# Phần cứng VH Smart Car

Hai dự án PlatformIO độc lập do **Ma Dai Vi** viết trong [FinalProject_DIP_DocDao_SangTao](https://github.com/MaDaiVi/FinalProject_DIP_DocDao_SangTao/commit/1dcb857b521cca77dccb5e93ee93cd35a9750480). Bản tích hợp đổi đường dẫn, bỏ cấu hình VS Code và tách thông tin Wi-Fi khỏi mã nguồn.

## [Arduino Uno R3](arduino/car_controller/)

Mở `arduino/car_controller/` trong PlatformIO. Chọn môi trường `uno` và nhấn Upload.
Gửi lệnh qua USB hoặc Bluetooth ở 9600 baud. Arduino dùng D2 để nhận và D3 để truyền qua Bluetooth.

| Tiến | Lùi | Quay trái | Quay phải | Dừng |
| --- | --- | --- | --- | --- |
| F hoặc 1 | B hoặc 2 | L hoặc 3 | R hoặc 4 | S, 5 hoặc 0 |

**Khi thử xe, hãy kê bánh khỏi mặt đất.** Firmware giữ lệnh cuối khi mất kết nối. Gửi `S` để dừng trước khi ngắt kết nối.

## [ESP32-S3 CAM](esp32_s3_cam/)

1. Mở `esp32_s3_cam/` trong PlatformIO.
2. Sao chép `include/wifi_config.example.h` thành `include/wifi_config.h`. Điền `ssid` và `password` trong bản sao. Git bỏ qua tệp này.
3. Chọn môi trường `freenove_esp32_s3_wroom`, nhấn Upload rồi mở Serial Monitor ở 115200 baud để xem địa chỉ IP.
4. Trên cùng mạng Wi-Fi, mở `http://<IP>/` để xem camera hoặc dùng `http://<IP>/stream` cho luồng MJPEG.
