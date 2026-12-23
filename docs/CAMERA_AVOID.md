# Thử né vật cản bằng camera RGB trên PC

## Chạy trong chương trình Gesture chung

Dùng camera 0 nhìn tay, camera 1 nhìn đường. Nếu thiết bị đánh số khác, thay cả hai chỉ số tương ứng.

```powershell
python software/manual_atuo_controller.py --camera 0 --road-camera 1
```

Muốn chuyển qua AUTO trong cùng cửa sổ, thêm `--params "camera_params.npz" --marker-mm 45` với thông số của camera đường. Nhấn M hoặc A để chuyển chế độ, sau đó N để chạy lại. Bỏ tùy chọn `--road-camera` để giữ hành vi cũ.

1. Kiểm tra cửa sổ Road hiển thị đúng trái phải. Chỉ ảnh bàn tay được lật.
2. Dọn vùng sàn rồi nhấn C. Khi thấy FLOOR OK, nhấn N.
3. Giơ bốn ngón, gập ngón cái. Khi lệnh tiến ổn định, đặt hộp chắn giữa và bên phải. Quan sát S rồi L. Nắm tay khi đang rẽ để kiểm tra S ngay ở lần xử lý kế tiếp.
4. Bỏ hộp và thử lại với bên trái bị chặn. Kỳ vọng S rồi R. Che cả ba vùng thì lệnh phải giữ S.

## Luồng xử lý

DriveController xác nhận cử chỉ hoặc tính hướng ArUco trước. Avoid nhận lệnh này và ba tỷ lệ vùng bị che. Chỉ F mới được đổi thành hướng né. L và R chủ động cần vùng giữa và bên tương ứng trống. B bị chặn khi bật hỗ trợ. Khi hai phía trống bằng nhau, ưu tiên trái. Nếu bên đã chọn bị chặn trong lúc rẽ, giữ S. Hết thời gian thì nhấn N để thử lại.

Floor lấy trung vị từng kênh BGR từ vùng sàn mẫu. Cần hơn 95% pixel lệch dưới 28 mức mỗi kênh và độ sáng trung bình màu mẫu nằm giữa 25 và 243. Khi chạy, làm mượt Gaussian 5×5, đánh dấu pixel lệch hơn 38 mức ở bất kỳ kênh nào rồi đóng hình thái với nhân 5×5. Ba vùng ngang chiếm 0–35%, 28–72% và 65–100% bề rộng. Phần giao giúp phát hiện vật ở ranh giới.

## Thử độc lập với một camera
 Chạy từ thư mục gốc với môi trường Python của dự án.

```powershell
python -m pip install -r software/requirements.txt numpy
python software/test_obstacle.py
python software/camera_avoid.py --camera 0
```

Chọn một trong ba cách chạy.

- PREVIEW dùng lệnh tiến giả lập như trên. Một webcam nhìn sàn.
- AUTO dùng camera trước và ArUco ID 7. Thay đường dẫn và kích thước cạnh ngoài viền đen bằng giá trị thực. Chạy `python software/camera_avoid.py --camera 0 --params "camera_params.npz" --marker-mm 45 --stop-cm 30`. Chỉ né khi thuật toán bám đích yêu cầu tiến. Mất mã sẽ dừng.
- MANUAL dùng hai camera. Chạy `python software/camera_avoid.py --camera 1 --hand-camera 0` nếu camera 1 nhìn đường và camera 0 nhìn tay. Giữ cử chỉ tiến để né. Mất tay hoặc nắm tay sẽ dừng. Chặn đi lùi vì không có ảnh phía sau.

Cố định camera nhìn về trước, hướng xuống sao cho 45% dưới ảnh chỉ chứa sàn đồng màu. Dọn sạch sàn trước khi nhấn C lấy mẫu. Nhấn N để bắt đầu. Đưa hộp màu tương phản vào vùng giữa rồi thử che lần lượt từng bên. Space dừng, Q thoát. Sau cảnh báo STALE, chờ ảnh ổn định rồi nhấn N. Lấy mẫu lại nếu đổi sàn hoặc ánh sáng.

Các tỷ lệ là phần diện tích khác màu sàn trong ba vùng chồng lấn. Dưới 3% coi là trống, từ 6% ở giữa coi là bị chặn. Nếu đang yêu cầu tiến, chương trình dừng rồi hiển thị hướng ít bị che sau 3 khung ổn định. Sau khi vùng giữa trống 3 khung, chương trình xét lại lệnh gốc. Rẽ quá 1,5 giây sẽ khóa và yêu cầu N. Chỉnh ngưỡng trong obstacle.py dựa trên video thực nghiệm.

Chỉ hiển thị lệnh. Chưa đo đủ khoảng hở thân xe hoặc xác nhận đã vượt vật cản. Bóng, phản sáng, vật nhỏ, cùng màu sàn hoặc ngoài vùng ảnh có thể gây sai. Kiểm tra ảnh lặp dùng so sánh pixel, không phát hiện được mọi độ trễ. Không dùng để điều khiển động cơ trực tiếp.

## Spyder trong Anaconda

Giải nén toàn bộ thư mục. Trong IPython Console của Spyder, nếu thiếu thư viện, chạy
`%pip install opencv-python numpy`. Chế độ GESTURE cần thêm `%pip install mediapipe`.
Khởi động lại kernel sau khi cài. Mở software/spyder_run.py và nhấn F5.
Không cần đặt thư mục làm việc hoặc truyền tham số dòng lệnh.

- PREVIEW dùng CAMERA để thử lệnh tiến giả lập. Nhấn C trên ảnh sàn trống, N chạy, Space dừng và Q thoát.
- GESTURE dùng CAMERA nhìn tay và ROAD_CAMERA nhìn sàn. Mẫu tay phải nằm ở software/models/hand_landmarker.task. Chọn cửa sổ chính để bấm phím.
- AUTO dùng CAMERA nhìn đường và PARAMS của chính camera đó. Nhập đúng MARKER_MM. Tệp mẫu hiệu chuẩn của máy khác không phù hợp.
- TEST chạy kiểm thử không mở camera.

Thoát bằng Q trước khi chạy lại. Nếu camera không mở, đóng ứng dụng khác đang dùng webcam rồi thử chỉ số CAMERA khác.

## Phiên bản tối ưu camera

- Vùng tô đỏ đánh dấu điểm khác màu sàn. Dấu ! báo một vùng liên thông đáng chú ý dù tổng diện tích dưới 3%. Khi dấu này nằm giữa, chương trình giữ S. Khi dấu này nằm bên cạnh, hướng đó bị loại. Phần trăm vẫn là diện tích đo được.
- Mask xử lý ở chiều rộng tối đa 640 pixel, giữ nguyên ảnh gốc cho ArUco. Khi đổi độ phân giải cần bấm C lại.
- Bù tối đa 12 mức sáng khi ba kênh thay đổi gần đồng đều. Không cập nhật mẫu sàn tự động. Thay đổi ánh sáng mạnh hoặc vật gần màu sàn vẫn có thể gây nhầm.
- FPS của cửa sổ Road trong PREVIEW là tốc độ vòng lặp, gồm đọc camera và hiển thị. Thời gian đo riêng của Floor.measure không thể quy đổi trực tiếp thành FPS webcam.
