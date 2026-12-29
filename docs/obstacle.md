# Thử né vật cản trên PC

Trong `software/`, chạy `python -m demos.obstacle_demo --camera 1` để xem riêng camera đường. Chạy `python main.py --camera 0 --road-camera 1` để điều khiển bằng tay. Để thử AUTO, truyền thêm `--params` với file hiệu chỉnh của camera đường và `--marker-mm` với kích thước mã.

1. Cố định camera nhìn xuống sàn phẳng, đồng màu, dọn vùng quan sát và nhấn C để lấy mẫu.
2. Nhấn N để bắt đầu. Theo dõi ba vùng trái, giữa và phải khi đặt vật vào giữa khung hình.
3. Nhấn Space để dừng, Q để thoát. Lấy lại mẫu khi thay đổi ánh sáng hoặc góc máy.

Floor ước lượng tỷ lệ diện tích ảnh khác nền. Bóng, hoa văn và ánh sáng có thể làm sai kết quả. Mất mẫu sàn, khung hình cũ hoặc quá thời gian né sẽ khiến chương trình dừng. Chế độ này chỉ mô phỏng trên PC. Dashboard ESP32 chưa áp dụng né vật cản cho xe thật.
