# Kết nối HC-05

Chạy trong `software/` sau khi ghép đôi HC-05 với Windows. Dùng `python main.py --list-ports` để xem cổng. Chạy `python main.py --port COM5` với đúng cổng của xe. Mặc định chương trình dò cổng và dùng 9600 baud. Có thể chọn RFCOMM bằng `--rfcomm --bt-addr AA:BB:CC:DD:EE:FF` với địa chỉ thực tế.

Dashboard gửi từng ký tự ASCII S (dừng), F (tiến), B (lùi), L (trái), R (phải). Khi quay trong AUTO, chương trình phát xung 60 ms theo chu kỳ 450 ms, phụ thuộc tốc độ xử lý ảnh. Khi kết nối lại, nhấn N để tiếp tục. Với `--sim`, chương trình không tạo kết nối Bluetooth.

Xem [hướng dẫn phần cứng](../hardware/README.md) để nạp firmware Arduino và ESP32. Arduino giữ lệnh cuối khi mất kết nối. Mất kết nối có thể khiến lệnh dừng không đến được xe. Cần kiểm tra cơ chế tự dừng trên bộ điều khiển trước khi thử với động cơ.
