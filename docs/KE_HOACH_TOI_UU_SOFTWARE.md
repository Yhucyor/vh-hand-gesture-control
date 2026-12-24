# Kế hoạch tối ưu phần mềm VH-Smart Car

**Mốc khảo sát** · 22/12/2026 · Git `1b683ff` · Phạm vi `software/` và hướng dẫn chạy liên quan.

Ưu tiên đầu tiên là để người dùng chạy đúng bản MANUAL/AUTO bằng lệnh trong README. Sau đó đo độ trễ, loại tính toán lặp và kiểm tra độ ổn định của lệnh trên cùng dữ liệu. Phạm vi nghiệm thu là mô phỏng trên PC. Kết nối xe và né vật cản có kế hoạch riêng.

## 1. Đường chạy hiện tại và vấn đề cần giải quyết

| Ưu tiên | Quan sát từ mã nguồn | Ảnh hưởng và việc cần làm |
|---|---|---|
| P0 | [README](../README.md) dùng `software/main.py --test`. [main.py](../software/main.py) gọi thẳng `main()`, mở camera 0 và chỉ hiện cử chỉ thô. | Người dùng chạy kiểm thử có thể mở webcam. Chuyển đầu vào chính sang bản tích hợp và kiểm tra bằng tiến trình thực. |
| P0 | [manual_atuo_controller.py](../software/manual_atuo_controller.py) đã có CLI, hai chế độ, phím điều khiển, quản lý tài nguyên và 60 kiểm tra. Tên file viết nhầm `atuo`. | Dùng lại bản này làm nền. Giữ đường chạy cũ trong giai đoạn chuyển, tránh sao chép thêm một bản điều khiển. |
| P0 | `main.py` cho phép hai tay nhưng lấy tay đầu tiên. Bản tích hợp yêu cầu đúng một tay. Bản cũ có thể gọi `round(None, 2)` khi các điểm trùng nhau và dùng biến toàn cục `angle_cai`. | Dùng quy tắc của bản tích hợp. Góc lỗi hiện `--`, lệnh dừng. Giữ khả năng phát hiện tay thứ hai. |
| P0 | [requirements.txt](../software/requirements.txt) ghi `opencv-python`, `mediapipe`. Môi trường chạy thử có `opencv-contrib-python 5.1.0.95`, `mediapipe 1.3.0`, `numpy 2.5.5`. | Khai báo NumPy dùng trực tiếp. Xác minh một gói cung cấp `cv2` có GUI và ArUco trong môi trường sạch. |
| P1 | Bản cũ in từng chuỗi khớp trong `draw_hand()`, tính góc nhiều lần, đặt giá trị PIP vào hàng DIP và ngược lại. Bản tích hợp vẫn tính lại góc khi bật `I`. | Dùng chung kết quả đo cho phân loại và hiển thị. Đo chi phí khi bật/tắt chi tiết trên bản tích hợp. |
| P1 | [auto_control.py](../software/auto_control.py) và `read_auto()` cùng tìm ID, tính lệch tâm và gọi `solve_z_cm()`. [aruco_distance.py](../software/aruco_distance.py) dựng lại bốn góc vật thể mỗi lần đo. | Gom đường đo chung, chuẩn bị hình học marker một lần cho mỗi kích thước. Giữ kiểm tra kích thước ảnh và Z. |
| P1 | `elapsed` đo khoảng cách giữa hai lần xử lý xong. FPS hiển thị lấy nghịch đảo một khoảng thời gian. | Tách thời gian chờ camera, nhận diện, quyết định và vẽ. Theo dõi cả các khung chậm. |
| P2 | [test.py](../software/test.py) mở webcam, [hand.py](../software/hand.py) dùng API MediaPipe cũ, [thu_aruco.py](../software/thu_aruco.py) có cờ vật cản giả lập. | Ghi rõ mục đích từng demo. Tách kiểm thử tự động khỏi chương trình cần thiết bị. |

## 2. Mốc kiểm thử đã xác minh

Chạy từ gốc dự án bằng PowerShell. Đây là lệnh dùng được **trước khi tái cấu trúc**.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 software/thu_aruco.py --test
.\.venv\Scripts\python.exe -B -X utf8 software/aruco_distance.py --test
.\.venv\Scripts\python.exe -B -X utf8 software/auto_control.py --test
.\.venv\Scripts\python.exe -B -X utf8 software/manual_atuo_controller.py --test
```

| Bộ kiểm tra | Kết quả | Phạm vi |
|---|---:|---|
| ArUco cơ bản | 12/12 | Chọn hướng, mất/trùng đích, dừng mô phỏng |
| Đo Z | 4/4 | Khoảng cách tổng hợp 30, 50, 75, 100 cm |
| AUTO | 45/45 | Xác nhận ID, biên vùng giữa, mất dữ liệu, gần đích, giữ dừng |
| MANUAL/AUTO | 60/60 | Cử chỉ, đổi chế độ, tạm dừng, lỗi và xác nhận đích |

Tổng cộng **121 lượt kiểm tra** trong bốn chương trình, có một số tình huống trùng nhau. Bộ nhận diện đọc được ID 7 từ [ảnh mẫu](img/aruco_id_7.png). Hàm `load_params()` đọc được cả bản gốc và bản thử trong [thư mục hiệu chuẩn](../software/calibration/images/) với kích thước 640 × 480. Chưa đo FPS webcam, độ chính xác cử chỉ thực tế hay sai số Z ngoài thực địa.

## 3. Hành vi cần bảo toàn

| Tình huống | Kết quả mong đợi của bản tích hợp |
|---|---|
| Mở chương trình, nhấn M hoặc A | Chọn chế độ và giữ `S`. Xóa lịch sử của lượt trước. Nhấn N để chạy. |
| Space, Q, Esc hoặc đóng cửa sổ | Space giữ dừng tới khi nhấn N. Khi thoát, kết thúc mô phỏng ở `S`, giải phóng camera, detector và cửa sổ. |
| MANUAL | Lật ngang ảnh, dùng đúng một tay gồm 21 điểm hợp lệ. Thứ tự ngón là cái, trỏ, giữa, áp út, út. |
| Ánh xạ cử chỉ | `00000 → S`, `01000 → L`, `01100 → R`, `01110 → B`, `01111 → F`. Mẫu khác hoặc có ngón chưa rõ trả `S`. |
| Xác nhận MANUAL | Ba khung liên tiếp cùng lệnh chạy. Đổi mẫu bắt đầu đếm lại. Mất tay, nhiều tay hoặc trễ trả `S` ngay và xóa ứng viên. |
| AUTO | Dùng ảnh đúng chiều, đúng độ phân giải hiệu chuẩn, từ điển `DICT_4X4_50`, đúng một ID 7. Chỉ xử lý chế độ đang chọn. |
| Căn hướng | Ba khung hợp lệ xác nhận đích. Sau xác nhận, hướng được cập nhật theo từng khung. Ở chiều rộng 640 px, từ −32 đến +32 px là vùng tiến, ngoài vùng này rẽ theo dấu độ lệch. |
| Độ sâu | Z đo theo trục nhìn của camera. Với ngưỡng mặc định 30 cm, Z ≤ 30 trả `S` ngay. Nếu lệch tâm thì giữ dừng. Nếu đúng tâm ba khung gần liên tiếp thì khóa `ARRIVED`. |
| Rời vùng gần | Khi đã gần và chưa khóa đích, giữ dừng đến hết 33 cm. Trên 33 cm cần xác nhận lại. Khi đã khóa đích, cần bắt đầu lượt mới. |
| Dữ liệu lỗi | Mất/trùng ID 7, Z vô hạn, rỗng hoặc không dương, khoảng cách giữa lần cập nhật vượt 0,5 giây đều phải dừng. Lỗi cấu hình khiến chế độ tương ứng không thể chạy phải có thông báo cụ thể. |

Các mốc ba khung và 0,5 giây là hành vi hiện tại. Các mốc 250 ms và 150 ms trong tài liệu thiết kế trước đây chỉ đưa vào thử nghiệm riêng ở giai đoạn 5.

## 4. Cấu trúc đích và luồng dữ liệu

Cây dưới đây thể hiện phần cần tổ chức lại. Giữ các chương trình độc lập ở đường dẫn hiện tại trong lúc chuyển từng phần.

```text
software/
├── main.py                     # Đọc tham số, chọn chạy demo hoặc kiểm thử
├── src/
│   ├── __init__.py
│   ├── app.py                  # Vòng lặp, tài nguyên, phím, timestamp
│   ├── gestures.py             # MediaPipe, hình học ngón và bảng cử chỉ
│   ├── marker.py               # Phát hiện ArUco, chọn đích, tính lệch và Z
│   ├── control.py              # DriveController và AutoController
│   └── display.py              # Vẽ tay, marker, thông tin, trạng thái
├── tests/                      # Kiểm thử logic, CLI, ảnh và phát lại
├── models/                     # hand_landmarker.task
├── calibration/                # Công cụ, ảnh và thông số hiệu chuẩn
└── requirements.txt
```

1. `app.py` đọc ảnh một lần, ghi thời điểm nhận và chọn MANUAL hoặc AUTO. Đặt đường dẫn mô hình theo thư mục `software/` khi chuyển file vào `src/`. Giữ đường dẫn `--params` do người dùng nhập.
2. `gestures.py` trả số tay, tọa độ, góc, tỷ lệ và mẫu ngón. `marker.py` trả trạng thái ID, bốn góc, độ lệch theo pixel, Z theo cm và lỗi nếu có. Dữ liệu chỉ có hiệu lực cho khung hiện tại.
3. `control.py` nhận kết quả nhận diện, kích thước ảnh, trạng thái trễ và phím điều khiển. Mỗi lần cập nhật trả một lệnh cuối và lý do. Kiểm thử phần này bằng dữ liệu giả, không phụ thuộc cửa sổ hay webcam.
4. `display.py` vẽ từ kết quả đã tính sau khi quyết định. Bật chi tiết chỉ thay đổi phần hiển thị. Tách lệnh thô, lệnh cuối và lý do dừng để dễ điều tra.
5. Dùng hằng số có đơn vị rõ ràng như `stop_cm`, `marker_mm`, `max_gap_s`. Giữ tham số từng thuật toán gần nơi sử dụng. Chỉ chia sẻ cấu hình thực sự dùng chung.

## 5. Kế hoạch triển khai theo từng đợt

### Đợt 0 · Ghi nhận hành vi trước khi sửa

- [ ] Lưu kết quả bốn lệnh ở mục 2, phiên bản Python và thư viện, camera, độ phân giải thực đọc được, kích thước cạnh ngoài viền đen của marker và tên file hiệu chuẩn.
- [ ] Dùng bản tích hợp làm mốc hiệu năng. Chuẩn bị các đoạn video có nhãn thời gian cho cử chỉ, chuyển F/B, mất tay, hai tay, marker ở biên và tiến sát đích. Ghi cả thời điểm nhấn M, A, N và Space để phát lại.
- [ ] Tách dữ liệu dùng chỉnh ngưỡng khỏi dữ liệu đánh giá theo phiên quay. Ghi kết quả từng khung gồm thời gian, chế độ, mẫu hoặc ID, độ lệch, Z, lệnh và lý do.
- [ ] Lưu những tình huống bản cũ nhận sai để làm ca hồi quy. Ghi rõ lỗi được phép thay đổi khi so sánh.

**Hoàn thành khi** có thể lặp lại bốn bộ kiểm tra và đối chiếu chuỗi lệnh trên một đầu vào cố định. Khi chưa có video, bắt đầu với dữ liệu tổng hợp và đánh dấu phần webcam chờ đo.

### Đợt 1 · Thống nhất chương trình chính và môi trường

- [ ] Chuyển phần chạy của `manual_atuo_controller.py` vào `src/app.py`. Cho `main.py` gọi bản tích hợp. Giữ tên cũ như một file gọi chuyển tiếp. Bảo tồn các hàm đang được chương trình khác import sau khi rà soát nơi gọi.
- [ ] Giữ cách xem lệnh thô và thông tin góc của bản cũ bằng chế độ chẩn đoán. Giữ các phím M/A/N/Space/I/Q/Esc, tùy chọn `--camera`, `--params`, `--marker-mm`, `--stop-cm` và `--test`.
- [ ] Xử lý `--test` trước khởi tạo camera, GUI hoặc mô hình. Thay `project_module()` tìm file động bằng import rõ ràng sau khi chốt vị trí module. Thử chạy dạng script và dạng module từ gốc dự án.
- [ ] Khai báo trực tiếp NumPy, MediaPipe và một bản OpenCV có GUI cùng `aruco.ArucoDetector`. Thử trước với bản contrib đang dùng. Kiểm tra môi trường mới bằng `pip check`, import, khởi tạo hai detector và đọc ảnh ID 7 trước khi chốt phiên bản.
- [ ] Đồng bộ README, ví dụ đầu file và tài liệu còn trỏ đến `../main.py` hoặc `software.src.aruco_distance`. Ghi rõ cách chạy demo hai chế độ và các công cụ độc lập.

**Nghiệm thu sau đợt 1** bằng ba lệnh sau. Mỗi lệnh phải chạy đủ kiểm tra tích hợp, thoát mã 0 và không gọi `VideoCapture`. Kiểm tra thêm trường hợp tham số âm, NaN hoặc thiếu giá trị phải báo lỗi rõ ràng.

```powershell
.\.venv\Scripts\python.exe -B software/main.py --test
.\.venv\Scripts\python.exe -B -m software.main --test
.\.venv\Scripts\python.exe -B software/manual_atuo_controller.py --test
```

### Đợt 2 · Tách bộ điều khiển và đo thời gian

- [ ] Chuyển `DriveController` và `AutoController` vào `control.py`. Cho demo AUTO độc lập dùng cùng lớp. Giữ khác biệt khởi động giữa demo độc lập và bản tích hợp đang chờ N.
- [ ] Dùng `time.monotonic()` cho điều kiện trễ và `time.perf_counter_ns()` cho các đoạn cần đo. Duy trì timestamp tăng nghiêm ngặt khi gọi MediaPipe VIDEO, kể cả sau khi đổi chế độ.
- [ ] Đặt mốc trước và sau `cam.read()`, sau tiền xử lý, nhận diện, tính đặc trưng/Z, chọn lệnh, vẽ và `waitKey()`. Giữ phép đo khoảng cách giữa hai lần quyết định xuyên suốt quá trình chuyển phần vẽ.
- [ ] Tách giá trị FPS hiển thị theo cửa sổ một giây khỏi thời gian kiểm tra trễ. Ghi số liệu vào bộ đệm có giới hạn và xuất theo đợt. Nhật ký thường chỉ ghi khi trạng thái thay đổi.
- [ ] Khi đọc ảnh lỗi, kết thúc rõ ràng ở trạng thái dừng. Kiểm tra giải phóng tài nguyên khi thoát bình thường, lỗi khởi tạo, lỗi trong vòng lặp và ngắt bàn phím.

**Hoàn thành khi** bốn bộ kiểm tra vẫn đạt, chuỗi lệnh và lý do trùng mốc trên dữ liệu phát lại với cùng timestamp. Có số đo riêng cho MANUAL, MANUAL bật I và AUTO.

### Đợt 3 · Giảm công việc lặp trong MANUAL

- [ ] Chuyển tọa độ chuẩn hóa sang pixel thực một lần cho mỗi tay. Dùng số thực tính hình học, chỉ làm tròn khi vẽ. Kiểm tra đủ 21 điểm hữu hạn trước khi truy cập chỉ số.
- [ ] Tính bốn cặp góc PIP/DIP và một góc IP ngón cái một lần trên tay hợp lệ. Dùng lại cho trạng thái ngón, bảng góc và mẫu lệnh. Không dùng biến toàn cục để chuyển góc sang giao diện.
- [ ] Giữ ngưỡng gốc khi tách hàm. Bốn ngón duỗi nếu PIP ≥ 160°, DIP ≥ 150° và tỷ lệ ≥ 0,85. Gập nếu tỷ lệ ≤ 0,70 và ít nhất một góc ≤ 140°. Ngón cái duỗi khi tỷ lệ ≥ 1,35 và IP ≥ 150°. Ghi nhận riêng góc suy biến và lòng bàn tay có chiều rộng gần 0.
- [ ] Khi có hai tay, trả lý do `MULTIPLE_HANDS`. Có thể vẽ khung tay để giải thích, bỏ phân loại chi tiết. Chỉ vẽ số điểm và bảng góc khi bật I. Loại in từng đoạn xương trong vòng lặp.
- [ ] Dùng mô hình đã khởi tạo cho cả phiên. Tái sử dụng mã tạo detector trong `test.py` với cấu hình số tay phù hợp mục đích demo.

**Hoàn thành khi** mỗi tay đơn hợp lệ cần tối đa chín lần tính góc kể cả bật I. Kết quả lệnh khớp khi bật/tắt I trên cùng chuỗi điểm và timestamp. Dữ liệu suy biến trả `S` và phần vẽ không phát sinh ngoại lệ.

### Đợt 4 · Dùng chung đường đo AUTO và kiểm tra hiệu chuẩn

- [ ] Tái sử dụng [aruco.py](../software/aruco.py) để chuyển xám một lần, nhận diện một lần và chọn đúng một ID 7. Tách phần vẽ khỏi phần đo. Trường hợp có ID khác cùng một ID 7 vẫn chấp nhận đích.
- [ ] Gom kiểm tra ma trận, hệ số méo và kích thước vào `load_params()`. Yêu cầu chiều rộng và chiều cao là hai số nguyên dương. Xác minh kích thước khung thực trước khi gọi giải tư thế.
- [ ] Chuẩn bị trước bốn góc vật thể theo `marker_mm` trong phiên chạy. Giữ đúng thứ tự góc ảnh và góc vật. Chỉ gọi `solvePnP` một lần khi đích hợp lệ. Kiểm tra bốn góc hữu hạn, diện tích khác 0, kết quả hữu hạn và Z dương.
- [ ] Khi giải tư thế lỗi, trả `INVALID_Z` và dừng. Phân biệt trường hợp mất đích và trùng ID trong dữ liệu chẩn đoán. Tránh dùng lại độ sâu từ khung trước.
- [ ] Giữ chế độ ước lượng theo tỷ lệ và lịch sử hiển thị của demo đo khoảng cách. Quyết định dừng dùng Z hợp lệ của khung hiện tại. Kiểm tra riêng cờ vật cản giả lập trong `thu_aruco.py`.
- [ ] Dùng [check_calibration.py](../software/calibration/check_calibration.py) và [refine_calibration.py](../software/calibration/refine_calibration.py) so sánh bản gốc với bản thử. Giữ riêng hai file. Đo ID 7 tại 25, 30, 33, 40, 60 và 100 cm, ở giữa và hai bên, mỗi vị trí tối thiểu 30 khung. Đo Z theo trục camera và nhập cạnh viền đen thực tế.
- [ ] Ghi sai số tuyệt đối trung vị, p95, tỷ lệ mất ID và số lần cho tiến khi đã ở trong vùng dừng. Chọn bản hiệu chuẩn bằng kết quả trên bộ đo độc lập, kèm RMS chiếu lại và kiểm tra méo vùng biên.

**Hoàn thành khi** demo AUTO và bản tích hợp trả cùng độ lệch, Z và lệnh cho cùng đầu vào, trạng thái chạy và tham số. Bốn mốc Z tổng hợp vẫn đạt. Chỉ thay bản hiệu chuẩn mặc định sau khi có bảng đo thực tế.

### Đợt 5 · Tối ưu theo số đo và thử điều chỉnh thuật toán

Thử riêng từng thay đổi để quy được kết quả về đúng nguyên nhân. Mỗi thử nghiệm cần có bản đối chứng và cách quay về cấu hình trước.

| Dấu hiệu quan sát được | Thử nghiệm | Điều kiện giữ thay đổi |
|---|---|---|
| Chi phí vẽ cao | Giảm chữ ở chế độ thường, lưu sẵn kích thước nhãn cố định, thử tái sử dụng vùng ảnh bảng thông tin | p95 phần vẽ giảm, thông tin lệnh và lý do vẫn đọc được |
| Chờ camera hoặc ảnh dồn hàng | Đo độ trễ bằng đồng hồ trong cảnh. Nếu xác nhận bị dồn ảnh, thử luồng đọc riêng chỉ giữ khung mới nhất | Tuổi ảnh giảm, mỗi khung có số thứ tự và chỉ được đếm một lần, thoát được luồng khi camera lỗi |
| MANUAL xác nhận quá nhanh hoặc quá chậm khi FPS đổi | So sánh ba khung với giữ mẫu 250 ms, xóa ứng viên khi cách khung vượt 150 ms. Phát lại ở 10, 15 và 30 FPS, thêm đoạn gián đoạn | Giảm lệnh nhầm, độ trễ chấp nhận được. Mất tay và lệnh dừng vẫn có hiệu lực ngay |
| Ngón cái đổi trạng thái quanh ngưỡng | Thử vùng chưa rõ quanh tỷ lệ 1,35 và góc 150°. Đánh giá riêng ngón út khi đổi F/B | Giảm nhầm F/B trên phiên quay độc lập, báo cả tỷ lệ dừng nhầm |
| AUTO đảo L/F/R liên tục ở biên | Thử ngưỡng vào và ra khác nhau quanh ±5% chiều rộng. Đo số lần đảo hướng khi marker đứng yên | Giảm rung lệnh, không làm chậm dừng khi gần, mất mã hoặc Z lỗi |

Nếu tốc độ nhận diện là phần chiếm nhiều thời gian nhất, đo riêng tiền xử lý và suy luận trước khi thử đổi kích thước ảnh. Với AUTO, duy trì kích thước đã hiệu chuẩn trong đường tính Z. Khi thử thu nhỏ ảnh để tìm mã, phải quy đổi góc về hệ tọa độ gốc và so lại sai số Z.

## 6. Đo hiệu năng và tiêu chí chấp nhận

**Quy trình đề xuất** dùng cùng máy, chế độ nguồn, độ phân giải, mô hình, file hiệu chuẩn và video. Mỗi cấu hình chạy ba lượt, bỏ 5 giây khởi động rồi đo 60 giây mỗi lượt. Ghi chi phí khởi tạo riêng. Dùng thời gian video cho logic phát lại và đồng hồ thực để đo chi phí xử lý.

| Chỉ số | Cách tính | Mục tiêu ban đầu |
|---|---|---|
| FPS thực | Số khung phân biệt hoàn tất chia cho thời gian đo | Thử đạt 25 FPS ở 640 × 480 nếu nguồn cấp đủ ảnh |
| Độ trễ xử lý | Từ khi nhận ảnh đến khi có lệnh, báo trung vị và p95, tức mốc mà 95% mẫu nằm dưới hoặc bằng | Thử đạt p95 ≤ 40 ms. Ghi riêng thời gian chờ camera và giao diện |
| Độ trễ xác nhận | Từ khung đầu tiên mang nhãn cử chỉ ổn định đến lệnh chạy đúng đầu tiên | Báo theo từng FPS và từng lệnh, kể cả các lần không xác nhận được |
| Phản ứng dừng | Từ khung đầu tiên phát hiện điều kiện dừng đến lệnh S | Ngay trong lần cập nhật đó ở mọi ca bắt buộc dừng |
| Độ chính xác MANUAL | Ma trận nhầm lẫn S/L/R/B/F, tỷ lệ đúng từng lớp, số lần F ↔ B, số lần dừng nhầm | Giữ kết quả mốc khi chỉ tái cấu trúc. Mọi thay đổi ngưỡng cần bảng so sánh |
| Độ ổn định AUTO | Tỷ lệ nhận đúng ID, sai số Z, số lần đổi hướng và số lần tiến sai vùng dừng | Không có lệnh chạy ở ca mất/trùng đích, Z lỗi hoặc Z đã chạm ngưỡng dừng trong bộ thử |

Các chỉ tiêu tốc độ là mục tiêu thử nghiệm. Nếu máy chưa đạt, ghi số thực đo và công đoạn chiếm nhiều thời gian nhất. Chỉ kết luận có cải thiện khi mức chênh vượt dao động giữa các lượt, với cùng chất lượng đầu ra. Phép đo từ lúc nhận ảnh chưa bao gồm thời gian ảnh nằm trong bộ đệm webcam.

### Mẫu bảng ghi kết quả

| Bản Git | Chế độ | Dữ liệu | FPS | p50/p95 xử lý (ms) | p95 vẽ (ms) | Khung trễ | Lệnh sai | Ghi chú |
|---|---|---|---:|---:|---:|---:|---:|---|
| 1b683ff | MANUAL | Một tay | — | — | — | — | — | Bản tích hợp |
| 1b683ff | MANUAL + I | Cùng video | — | — | — | — | — | Đo chi phí vẽ góc |
| 1b683ff | AUTO | ID 7 | — | — | — | — | — | Ghi tên file hiệu chuẩn |

Thêm một dòng cho từng bản tối ưu và từng cấu hình tương ứng. Lưu số liệu theo lượt để truy được các khung chậm hoặc lệnh sai.

## 7. Kiểm thử hồi quy cần bổ sung

Dùng `unittest` cho các ca tự động trong `software/tests/`. Giữ khả năng chạy nhanh bằng `--test`. Tách dữ liệu kỳ vọng khỏi thứ tự khai báo của bảng `GESTURES`.

| Nhóm | Ca kiểm tra | Kết quả cần thấy |
|---|---|---|
| CLI | Chạy script, module, tên cũ với `--test`, giả lập camera không khả dụng | Cùng kết quả, không khởi tạo webcam |
| Hình học | Điểm trùng, NaN, vô hạn, thiếu điểm, chiều rộng lòng bàn tay bằng 0 | Góc hoặc mẫu chưa rõ, hiển thị an toàn, trả S |
| Cử chỉ | Duyệt 32 mẫu nhị phân và lần lượt thay mỗi ngón bằng giá trị chưa rõ | Chỉ bốn mẫu chạy hợp lệ, mọi mẫu còn lại trả S |
| Thời gian | Hai khung F rồi mất tay, tiếp tục F. Thử khoảng cách 499, 500, 501 ms | Bắt đầu xác nhận lại khi mất tay. Với điều kiện hiện tại chỉ 501 ms vượt ngưỡng |
| Chuyển chế độ | Đang F → A → N, AUTO đã đến đích → M, nhấn Space giữa lúc xác nhận | Không kế thừa lệnh hoặc bộ đếm của phiên cũ |
| ArUco | Ảnh ID 7 có sẵn, ảnh trống, hai ID 7, ID 7 kèm ID khác, bốn góc suy biến | Chỉ đo khi có một đích hợp lệ |
| Hiệu chuẩn | Thiếu khóa, sai dạng ma trận, hệ số méo lỗi, ảnh 1280 × 720 với file 640 × 480 | Báo lỗi cụ thể, giữ dừng và bỏ qua tính Z |
| Vùng gần | Z lần lượt 30, 31, 33, 34 cm, ba khung gần đúng tâm, sau đó mất mã | Kiểm tra giữ dừng, xác nhận lại và khóa ARRIVED theo từng chuỗi độc lập |
| Tài nguyên | Mở camera thất bại, mất ảnh giữa phiên, đóng cửa sổ, Ctrl+C | Giải phóng tài nguyên đã mở và cho phép chạy lại |

## 8. Thứ tự commit và điều kiện kết thúc

1. `test: ghi nhận hành vi điều khiển và bổ sung kiểm tra đường chạy`
2. `fix: thống nhất chương trình MANUAL và AUTO với hướng dẫn chạy`
3. `build: đồng bộ thư viện xử lý ảnh và môi trường kiểm thử`
4. `refactor: tách bộ điều khiển khỏi webcam và giao diện`
5. `perf: đo thời gian xử lý từng khung hình theo công đoạn`
6. `perf: dùng lại kết quả tính góc và trạng thái ngón tay`
7. `refactor: dùng chung nhận diện ArUco và đo độ sâu`
8. `docs: cập nhật cách chạy và kết quả đo trước sau tối ưu`

Mỗi commit chạy lại các bộ kiểm tra liên quan. Nếu kết quả đổi ngoài dự kiến, giữ lại đầu vào lỗi và sửa phần vừa thay đổi trước khi tiếp tục. Chỉ đưa thử nghiệm thay ngưỡng hoặc luồng camera vào commit riêng khi có số liệu xác nhận.

**Điều kiện kết thúc** gồm cài được từ môi trường sạch, chạy đúng lệnh README, đạt các ca hồi quy, có bảng đo trước và sau cho cả hai chế độ, xác minh webcam và độ sâu thực tế. Ghi riêng các mục chưa đo nếu thiếu thiết bị. Khi mở rộng sang [giao tiếp Arduino](HUONG_DAN_KET_NOI_PYTHON_ARDUINO_HC05.md) hoặc [né vật cản](KE_HOACH_NE_VAT_CAN.md), dùng lệnh cuối của bộ điều khiển làm đầu vào tích hợp.
