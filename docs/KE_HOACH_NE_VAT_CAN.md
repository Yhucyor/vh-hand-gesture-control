# Kế hoạch bổ sung tính năng né vật cản cho VH-Smart Car

## Mục tiêu và độ khó

Giữ cử chỉ làm đầu vào điều khiển. Khi người dùng ra lệnh tiến, camera trên xe quan sát đường phía trước. Mốc đầu tiên là phát hiện vật chắn trong hành lang xe chạy và gửi `S`. Mốc tiếp theo là tự chọn hướng né nếu quan sát được đủ khoảng trống cho toàn bộ thân xe và người dùng vẫn giữ lệnh tiến.

Phạm vi đề xuất là xe mô hình chạy chậm trong nhà, sàn phẳng, camera trước gắn cố định, vật cản đứng yên. Bản đầu tập trung vào các vật như hộp, chai đục, ghế hoặc vách trong khu vực đã khảo sát. Camera chỉ nhìn phía trước nên chế độ hỗ trợ giới hạn ở chuyển động về trước. Đi lùi vẫn thuộc chế độ tay. Vật đang di chuyển, bậc thang, mặt kính và thay đổi lớn về ánh sáng cần bộ thử và phương án quan sát riêng trước khi mở rộng phạm vi.

| Mức | Kết quả | Độ khó |
| --- | --- | --- |
| Quan sát | Hiện hành lang chạy và cảnh báo trên video đã quay | Vừa |
| Tự dừng | Xe nhận lệnh tay và dừng khi vật chắn, ảnh quá cũ hoặc luồng ảnh bị ngắt | Vừa đến khó, chủ yếu ở tích hợp và đo độ trễ |
| Tự né có hỗ trợ | Xe chọn bên đủ chỗ, rẽ, đánh giá lại và tiếp tục theo yêu cầu của người điều khiển | Khó hơn vì phải kiểm tra quỹ đạo và điều khiển motor thực tế |

## Hiện trạng trong repo

- [main.py](../main.py) mở webcam cục bộ bằng `cv2.VideoCapture(0)`, lật ảnh để nhìn như gương, dùng MediaPipe nhận diện ngón rồi ánh xạ thành `F`, `B`, `L`, `R`, `S`. `get_gesture()` trả về `S` khi mất tay. Lệnh hiện được hiển thị trực tiếp và chưa qua bộ lọc thời gian.
- Luồng chạy hiện tại chưa có camera xe, bộ phân tích vật cản, điểm phân xử lệnh hay đoạn gửi lệnh ra cổng COM. [requirements.txt](../requirements.txt) hiện khai báo OpenCV và MediaPipe. `src/` mới có `__init__.py`, còn [test.py](../test.py) là chương trình thử đọc webcam và vẽ điểm mốc tay.
- [Hướng dẫn Python–Arduino–HC-05](HUONG_DAN_KET_NOI_PYTHON_ARDUINO_HC05.md) có mẫu bộ gửi Serial, firmware và quy trình thử. Có thể dùng lại giao thức một ký tự. Tình trạng phần cứng và firmware đã nạp cần xác nhận trên xe.

## Kiến trúc đề xuất

```mermaid
flowchart LR
    HAND[Webcam máy tính] --> GESTURE[MediaPipe và lọc cử chỉ]
    CAR[Camera nhìn đường trên xe] --> VIDEO[Nhận ảnh mới nhất]
    VIDEO --> PERCEPTION[Đánh giá hành lang trái, giữa, phải]
    GESTURE --> CONTROL[Phân xử lệnh]
    PERCEPTION --> CONTROL
    CONTROL --> SERIAL[Serial qua USB hoặc HC-05]
    SERIAL --> MOTOR[Arduino và motor]
```

- Dùng hai nguồn ảnh có cấu hình riêng. Webcam máy tính tiếp tục nhìn bàn tay. Camera trên xe hướng về trước, kiểm tra chiều trái/phải theo thân xe và chạy qua mạng Wi‑Fi nếu camera cung cấp luồng IP. Chọn định dạng theo phần cứng, chẳng hạn HTTP/MJPEG hoặc RTSP. Có thể thử `VideoCapture` với file, camera USB khi thử trên bàn hoặc URL tương thích với backend OpenCV. Nếu dùng ESP32-CAM, kiểm tra ví dụ MJPEG của Espressif. HC-05 tiếp tục mang lệnh điều khiển. [OpenCV VideoCapture](https://docs.opencv.org/4.x/d8/dfe/classcv_1_1VideoCapture.html) · [Espressif esp32-camera](https://github.com/espressif/esp32-camera)
- Luồng đọc ảnh xe giữ khung mới nhất và loại backlog. Lưu số khung, thời điểm nhận, thời điểm chụp nếu nguồn cung cấp và trạng thái kết nối. Nếu chỉ có thời điểm nhận, đo trễ đầu cuối bằng cách quay đồng thời vật tham chiếu và màn hình để phát hiện ảnh bị dồn ở camera hoặc mạng. Tách khâu đọc stream khỏi vòng cử chỉ để việc mở lại kết nối không làm kẹt lệnh dừng.
- Bộ xử lý ảnh trả kết quả `trống`, `bị chặn` hoặc `chưa rõ` cho từng hành lang, kèm thời điểm của khung dùng để phân tích. Màn hình thử hiển thị cử chỉ, lệnh thực gửi, tuổi khung ảnh và lý do đổi lệnh. Bộ gửi Serial nhận lệnh từ một điểm duy nhất. Mọi lệnh chuyển động gửi lặp phải còn hiệu lực và dựa trên đầu vào đủ mới.
- Điểm ghép trong `main.py` nằm ngay sau `get_gesture()`. Có thể triển khai lần lượt `src/car_camera.py` cho nguồn video, `src/obstacle_detector.py` cho nhận biết vùng chắn, `src/drive_controller.py` cho lọc và phân xử lệnh, `src/serial_controller.py` theo mẫu trong tài liệu kết nối. Thêm cấu hình cho nguồn ảnh, độ mới tối đa, vùng quan sát và chế độ mô phỏng.

## Chọn cách nhận ra vật cản

| Phương án | Dùng khi | Việc cần xác minh |
| --- | --- | --- |
| Camera RGB và OpenCV | Bản đầu, nền sàn khá đồng nhất và có thể kiểm soát ánh sáng | Tách vùng sàn nhìn thấy, tìm vùng bị chiếm trong hành lang xe, đo ảnh hưởng của bóng và vật có màu gần sàn |
| Camera RGB và mô hình phát hiện hoặc phân đoạn | Có dữ liệu môi trường thật và xử lý ảnh theo màu bỏ sót nhiều | Đo độ trễ trên máy chạy thật, độ bao phủ vật cản và sai số vị trí. Mô hình phát hiện trả về khung bao, nhãn và độ tin cậy. Khoảng cách cần thêm hiệu chuẩn hoặc dữ liệu chiều sâu. [Ultralytics Object Detection](https://docs.ultralytics.com/tasks/detect/) |
| RGB kết hợp ToF phía trước | Cần thêm phép đo gần–xa để đối chiếu khi vật khó tách khỏi nền | Đo vùng quan sát, vùng mù và trạng thái giá trị lỗi. Một cảm biến chính diện chỉ hỗ trợ quyết định ở giữa. Để dùng số đo khi chọn bên, cần quan sát trái/phải hoặc cảm biến có trường nhìn phù hợp. [Luxonis ToF depth](https://docs.luxonis.com/hardware/platform/depth/ToF-depth) |
| Camera có bản đồ độ sâu | Mặt sàn và vật cản đa dạng, cần ước lượng khoảng trống theo nhiều hướng | Kiểm tra khoảng đo gần, bề mặt ít họa tiết, vật phản xạ và điểm đo không hợp lệ. Nếu thử mô hình một camera, kiểm tra loại đầu ra vì mô hình độ sâu tương đối cho thứ tự gần–xa. [Luxonis Stereo Depth](https://docs.luxonis.com/hardware/platform/depth/configuring-stereo-depth) · [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) |

Với phần cứng RGB thường, bắt đầu bằng vùng quan sát trên phần dưới ảnh và tách sàn trên video quay thật. Đánh dấu vài khoảng cách bằng thước để vẽ hành lang theo bề ngang xe cộng khoảng hở. Khi cần đổi điểm ảnh trên sàn sang tọa độ tương đối với xe, hiệu chuẩn méo ảnh và dùng phép biến đổi mặt phẳng phối cảnh (homography) với các mốc đã đo. Phép biến đổi chỉ áp dụng cho điểm nằm trên sàn. Với vật đứng, cần quan sát được vùng chân vật hoặc đánh dấu khoảng cách là chưa rõ. Kiểm tra lại hiệu chuẩn nếu đổi góc camera. [OpenCV Camera Calibration](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html) · [OpenCV Homography](https://docs.opencv.org/4.x/d9/dab/tutorial_homography.html)

## Luật điều khiển

| Tình huống | Lệnh hoặc hành vi |
| --- | --- |
| Nắm tay, mất tay hoặc cử chỉ chưa rõ | Ưu tiên `S` ngay trong logic phân xử, kể cả khi xe đang né. Lọc thời gian chỉ trì hoãn việc chấp nhận lệnh chạy. |
| Ảnh xe mất, đóng băng, quá cũ hoặc hành lang cần đi chưa rõ | `S` trong chế độ hỗ trợ. Sau khi dữ liệu hợp lệ trở lại, yêu cầu một cử chỉ chạy mới. Khi mất đường truyền lệnh, watchdog trên Arduino thực hiện ngắt lực kéo. |
| Giữ `F`, hành lang giữa trống | Cho `F` với mức tốc độ đã thử. |
| Giữ `F`, phát hiện vật cản | Mốc tự dừng gửi `S`. Mốc tự né dừng trước, rồi chỉ thử `L` hoặc `R` nếu vùng thân xe sẽ quét đủ rộng, khung hình còn mới và người dùng vẫn giữ `F`. |
| Đang né và mất khoảng trống, dữ liệu hoặc hết thời gian rẽ | Gửi `S`. Một bên đủ chỗ thì chọn bên đó. Nếu cả hai đủ chỗ, ưu tiên bên có khoảng hở lớn hơn và giữ lựa chọn trong lần rẽ. |
| Rẽ xong | Đánh giá lại hành lang giữa theo hướng mới và chỉ cho tiến khi hành lang trống và vẫn có yêu cầu `F` hợp lệ. |
| Người dùng chủ động rẽ hoặc lùi | Trong chế độ hỗ trợ, chỉ cho rẽ theo lệnh tay khi phần cần đi qua được quan sát đủ. Chuyển chủ động sang chế độ tay để dùng `B`. |

Nên triển khai bằng máy trạng thái hữu hạn (FSM) với các bước theo lệnh tay → dừng trước vật → rẽ có giới hạn → kiểm tra lại. Dùng vài khung nhất quán để xác nhận đường đã trống và dùng ngưỡng mở đường lớn hơn ngưỡng dừng để tránh bật tắt liên tục. Mẫu firmware hiện chạy `L/R` bằng cách cấp lực kéo cho một bên, nên xe đi theo cung và phần thân có thể quét ra ngoài hành lang ở giữa ảnh. Đo cung rẽ thật ở PWM thử nghiệm và kiểm tra khoảng hở theo vệt quét. [Hướng dẫn firmware và motor](HUONG_DAN_KET_NOI_PYTHON_ARDUINO_HC05.md)

### Đặt ngưỡng theo độ trễ và quãng dừng

Lấy `v × t_phản_ứng + d_thả_trôi + khoảng_dự_phòng` làm mức khởi đầu cho ngưỡng dừng. `v` là tốc độ lớn nhất trong chế độ thử. `t_phản_ứng` gồm lấy ảnh, phát hiện, quyết định, truyền và thời gian đến lúc driver ngắt lực kéo. `d_thả_trôi` là quãng xe lăn tiếp từ lúc ngắt lực kéo. Đo lặp cả khi rớt ảnh và mất kết nối lệnh. Với mất kết nối lệnh, ngân sách phản ứng phải tính thời gian timeout watchdog. Nếu nhìn thấy vật cản quá muộn so với ngưỡng tính được, cần giảm tốc hoặc cải thiện vùng quan sát và độ trễ trước khi chạy trên sàn.

Ví dụ minh họa, nếu xe chạy 30 cm/s, phản ứng sau 0,4 s, lăn thêm 8 cm và chừa 10 cm dự phòng, ngưỡng ban đầu là `30 × 0,4 + 8 + 10 = 30 cm` tính từ mép trước của xe. Thay các số giả định bằng số đo theo từng cấu hình tốc độ và mặt sàn.

Tài liệu hiện gợi ý gửi lặp mỗi 100 ms và watchdog 500 ms. Đây là cấu hình thử, cần đo lại trên xe. `ACK` xác nhận Arduino đã đọc lệnh. Mẫu firmware đưa chân enable L298N về thấp khi dừng, nên xe còn lăn theo quán tính và cần đo đến lúc bánh đứng hẳn. [Hướng dẫn giao tiếp Arduino](HUONG_DAN_KET_NOI_PYTHON_ARDUINO_HC05.md) · [Datasheet L298, bảng 5](https://www.st.com/resource/en/datasheet/l298.pdf#page=8)

## Các mốc triển khai và điều kiện hoàn thành

Ước lượng dưới đây tính theo ngày làm việc của một người đã biết Python/OpenCV cơ bản, có xe mô hình và phần cứng camera. Thời gian học mới, chờ linh kiện hoặc sửa phần nguồn có thể kéo dài tiến độ.

| Mốc | Công việc | Đạt khi | Ước lượng |
| --- | --- | --- | --- |
| 0. Chốt luồng điều khiển gốc | Thử `F/B/L/R/S` qua USB rồi qua HC-05, thêm bộ gửi và lọc cử chỉ, xác nhận dừng khi mất tay hoặc mất lệnh | Lệnh, ACK và trạng thái bánh khớp. Watchdog được thử trên giá kê. | 2–3 ngày |
| 1. Nhận video từ xe | Đọc file rồi đọc camera thật, giữ ảnh mới nhất, đo FPS và độ trễ, ghi clip từ góc nhìn xe | Hai nguồn ảnh chạy đồng thời. Rút nguồn camera hoặc làm treo stream khiến trạng thái ảnh chuyển sang lỗi trong giới hạn đã đặt. | 1–3 ngày |
| 2. Quan sát vật cản | Vẽ hành lang trái/giữa/phải, đặt mốc khoảng cách, thử clip có vật ngoài và trong đường chạy | Video thử riêng cho thấy phát hiện được vật trong vùng dừng và phân biệt được vật ngoài hành lang. Ghi lại ca bỏ sót và dừng nhầm. | 2–4 ngày |
| 3. Dừng trên xe | Ghép luật ưu tiên `S`, đo tổng độ trễ và quãng dừng, thử lần lượt mô phỏng, giá kê và sàn ở tốc độ thấp | Xe dừng trước vạch giới hạn đã đặt trong bộ thử, xử lý mất tay/ảnh/lệnh, và đứng yên sau khi khôi phục kết nối cho đến cử chỉ mới. | 2–4 ngày |
| 4. Né sang bên | Đo cung rẽ, chọn vùng đủ rộng và thử FSM với giới hạn thời gian | Né qua trái hoặc phải đúng với tình huống. Khi thiếu chỗ hoặc mất quan sát thì dừng. Lệnh `S` ngắt được quá trình né. | 3–6 ngày |

Tổng dự kiến **7–14 ngày làm việc đến bản tự dừng**, **10–20 ngày đến bản tự né trong phạm vi demo**. Có thể bắt đầu mốc nhận video với clip mẫu trong lúc chuẩn bị đường truyền lệnh.

## Kiểm thử và số liệu cần ghi

| Nhóm | Ca thử bắt buộc | Quan sát |
| --- | --- | --- |
| Hình ảnh | Hộp, chai, chân ghế, vật cùng màu sàn, bóng đổ, nền sáng/tối. Đặt vật ở giữa, lệch bên và ngay mép hành lang. | Số ca phát hiện đúng, bỏ sót và dừng nhầm. Đo sai số khoảng cách ở vài vị trí đã đo bằng thước. |
| Độ trễ | Phát lại video theo thời gian thực, mạng chậm, tích ảnh cũ, ảnh đóng băng, tháo kết nối camera. | Tuổi khung dùng để quyết định, FPS, độ trễ phát lệnh `S` ở phân vị 95 và ca chậm nhất. |
| Điều khiển | Nắm tay khi đang tiến hoặc rẽ, chuyển nhanh giữa 3 và 4 ngón, đóng Python, ngắt HC-05 khi đang gửi `F`, kết nối lại. | Lệnh gửi, ACK, thời gian bánh dừng và điều kiện cho phép đi lại. |
| Chuyển động | Đường hẹp cả hai bên, chỉ trống một bên, cả hai bên trống, vật cản chỉ xuất hiện trong vùng quét lúc rẽ. | Quãng dừng, khoảng hở nhỏ nhất giữa thân xe và vật, số lần né trái/phải thành công. |

Ghi kèm cấu hình camera, PWM, mặt sàn và tình trạng pin. Tách clip dùng chỉnh ngưỡng khỏi clip dùng nghiệm thu. Mục tiêu đề xuất là không có va chạm, không có ca bỏ sót vật chắn trong vùng dừng và mọi ca lỗi đã liệt kê đều đưa xe về dừng trong bộ thử đã chốt. Báo cáo cả số lần lặp và số lần dừng nhầm để thấy rõ phạm vi đã kiểm chứng.

## Kiến thức cần học theo thứ tự

1. **Python và OpenCV**. Đọc file, webcam và stream IP. Hiểu BGR/RGB, vùng quan sát, mask, xử lý hình thái và contour để làm bản phát hiện cơ bản.
2. **Hình học camera**. Hiểu phối cảnh, trường nhìn, méo ống kính, hiệu chuẩn và ánh xạ điểm trên sàn. Dùng thước và mốc sàn để kiểm tra sai số thực tế.
3. **Video thời gian thực và mạng**. Hiểu FPS, độ trễ, hàng đợi, timestamp và xử lý ngắt kết nối. Phân biệt khung vừa nhận với khung vừa được chụp.
4. **Arduino và điều khiển robot di động**. Hiểu Serial/ACK, PWM, cơ chế ngắt lực kéo khi thiếu heartbeat, cách xe rẽ với hai nhóm bánh, quán tính và quãng dừng.
5. **Thiết kế hành vi và kiểm thử**. Máy trạng thái, ưu tiên lệnh `S`, lọc cử chỉ, ngưỡng dừng/mở đường, đo độ trễ và phát lại dữ liệu để kiểm tra hành vi.
6. **Thị giác học máy và cảm biến chiều sâu**. Học tiếp nếu bản cơ bản thiếu độ bao phủ. Nắm phát hiện vật thể, phân đoạn vùng trống, dữ liệu kiểm thử độc lập và giới hạn vùng đo của cảm biến.

Bài thực hành đầu tiên là quay vài clip từ đúng vị trí lắp camera, có vạch mốc đo bằng thước và vật đặt giữa, trái, phải. Chạy clip bằng OpenCV rồi hiện `F/S` và lý do lên ảnh. Đầu ra này cho biết camera có thấy vật đủ sớm để dừng hay cần đổi góc lắp, giảm tốc hoặc bổ sung cảm biến.
