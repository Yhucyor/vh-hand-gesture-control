# VH-Smart Car — Điều khiển xe bằng cử chỉ tay với Python

Phần mềm Python sử dụng webcam để nhận diện cử chỉ bàn tay và tạo lệnh điều khiển VH-Smart Car. Dự án sử dụng OpenCV để thu nhận, xử lý và hiển thị ảnh, kết hợp MediaPipe Hand Landmarker để lấy 21 điểm mốc bàn tay.

## Trạng thái và phạm vi

Dự án đang ở giai đoạn thiết kế phần mềm. Các chức năng và tham số bên dưới là kế hoạch triển khai, cần được kiểm thử trên webcam thực tế.

Giai đoạn đầu tập trung vào nhận diện và mô phỏng lệnh trên máy tính. Người dùng có thể kiểm tra các thao tác tiến, lùi, rẽ trái, rẽ phải và dừng thông qua giao diện. Kết nối Bluetooth và điều khiển Arduino được triển khai sau khi phần nhận diện hoạt động ổn định.

Phạm vi đầu vào gồm một người dùng, một bàn tay điều khiển, ánh sáng trong nhà và các ngón tay nằm trong khung hình. Cử chỉ được xác định bằng tư thế ngón tay, nên người dùng có thể giữ tay tại một vị trí để duy trì lệnh.

## Chức năng dự kiến

- Thu nhận hình ảnh liên tục từ webcam.
- Phát hiện bàn tay và lấy 21 điểm mốc.
- Hiển thị khung bao bàn tay và skeleton nối các khớp.
- Xác định trạng thái duỗi, gập hoặc chưa rõ của từng ngón.
- Nhận diện năm cử chỉ và tạo lệnh `S`, `L`, `R`, `B`, `F`.
- Lọc kết quả theo thời gian để giảm lệnh sai khi chuyển thế tay.
- Hiển thị lệnh thô, lệnh đã xác nhận, FPS và trạng thái mô phỏng bốn bánh.
- Chuyển đầu ra về `S` khi mất tay, đọc webcam thất bại hoặc cử chỉ chưa xác định.

## Bảng quy ước cử chỉ

Mẫu ngón được ghi theo thứ tự **[cái, trỏ, giữa, áp út, út]**. Giá trị `1` biểu thị duỗi và `0` biểu thị gập.

| Số ngón duỗi | Cử chỉ | Mẫu ngón | Lệnh | Hành vi |
|---:|---|:---:|:---:|---|
| 0 | Nắm bàn tay | `00000` | `S` | Dừng hoặc giữ xe đứng yên |
| 1 | Duỗi ngón trỏ | `01000` | `L` | Rẽ trái |
| 2 | Duỗi ngón trỏ và giữa | `01100` | `R` | Rẽ phải |
| 3 | Duỗi ngón trỏ, giữa và áp út. Gập ngón cái và út. | `01110` | `B` | Đi lùi |
| 4 | Duỗi ngón trỏ, giữa, áp út và út. Gập ngón cái. | `01111` | `F` | Đi tới |
| — | Xòe đủ 5 ngón, mất tay hoặc mẫu ngoài bảng | — | `S` | Dừng |

Chương trình đối chiếu đúng tổ hợp ngón của từng mẫu. Hai lệnh `B` và `F` chỉ khác nhau ở ngón út. Nếu trạng thái ngón út chưa rõ, đầu ra được đưa về `S`.

## Sơ đồ điểm mốc bàn tay

![Sơ đồ 21 điểm mốc bàn tay](docs/img/hand-landmarks.png)

Đặt ảnh `hand-landmarks.png` trong thư mục `assets`, cùng cấp với file README này, để GitHub hiển thị ảnh theo đường dẫn trên.

| Bộ phận | Chỉ số điểm mốc |
|---|---|
| Cổ tay | `0` |
| Ngón cái | `1 → 2 → 3 → 4` |
| Ngón trỏ | `5 → 6 → 7 → 8` |
| Ngón giữa | `9 → 10 → 11 → 12` |
| Ngón áp út | `13 → 14 → 15 → 16` |
| Ngón út | `17 → 18 → 19 → 20` |

Đầu ngón lần lượt là các điểm `4`, `8`, `12`, `16`, `20`. Các điểm này cùng vị trí khớp được dùng để tính đặc trưng nhận diện.

## Lưu đồ thuật toán

```mermaid
flowchart TD
    A(["Bắt đầu"]) --> B["Khởi tạo webcam và MediaPipe"]
    B --> C["Đọc khung hình mới"]
    C --> D{"Đọc ảnh thành công?"}
    D -- Không --> S["Đầu ra S và xóa lịch sử cử chỉ"]
    D -- Có --> E["Tiền xử lý và chuyển BGR sang RGB"]
    E --> F["Phát hiện và theo dõi bàn tay"]
    F --> G{"Bàn tay đủ rõ để xử lý?"}
    G -- Không --> S
    G -- Có --> H["Lấy 21 điểm mốc"]
    H --> I["Tính đặc trưng từng ngón"]
    I --> J["Tra mẫu ngón để tạo lệnh thô"]
    J --> K{"Lệnh dừng hoặc mẫu chưa rõ?"}
    K -- Có --> S
    K -- Không --> L{"Cử chỉ ổn định đủ thời gian?"}
    L -- Không --> M["Đầu ra S và tiếp tục xác nhận"]
    L -- Có --> N["Chấp nhận lệnh F, B, L hoặc R"]
    S --> O["Cập nhật mô phỏng và giao diện"]
    M --> O
    N --> O
    O --> P{"Kết thúc chương trình?"}
    P -- Không --> C
    P -- Có --> Q["Đặt đầu ra S và đóng webcam"]
    Q --> R(["Kết thúc"])
```

Khi giao diện được cập nhật, chương trình vẽ khung bao và skeleton nếu có kết quả bàn tay hợp lệ. Các nét vẽ được đặt trên bản sao dùng để hiển thị, sau bước nhận diện.

## Phương pháp xử lý

### 1. Thu nhận và tiền xử lý ảnh

Bắt đầu với độ phân giải `640 × 480`. Chuyển BGR sang RGB trước khi đưa ảnh vào MediaPipe. Giao diện hiển thị có thể lật ngang để người dùng quan sát như gương, đồng thời cần giữ nhất quán tọa độ dùng để vẽ.

Thử nghiệm với ảnh màu gốc trước. Gaussian nhẹ hoặc CLAHE là tùy chọn khi kiểm thử cho thấy nhiễu hoặc ánh sáng gây ảnh hưởng. Mỗi tùy chọn cần được so sánh về số lần nhận sai và thời gian xử lý.

### 2. Phát hiện bàn tay và lấy điểm mốc

Sử dụng MediaPipe Hand Landmarker ở chế độ `VIDEO`, đưa vào từng khung hình với timestamp tăng dần. Phạm vi ban đầu là một bàn tay điều khiển. Khi có nhiều tay trong ảnh, kết quả cần được xem là đầu vào không hợp lệ nếu phần mềm chưa có cơ chế chọn tay.

Trước khi phân loại, kiểm tra tay có bị cắt bởi mép ảnh, kích thước tay có quá nhỏ và hình học điểm mốc có phù hợp hay không. Các kiểm tra này giúp loại đầu vào khó nhận diện. Hiện tượng che khuất vẫn cần được đánh giá thực nghiệm vì mô hình có thể dự đoán điểm mốc của vùng bị che.

### 3. Khung bao và skeleton

Khung bao được tính từ tọa độ nhỏ nhất và lớn nhất của 21 điểm, thêm lề và giới hạn trong kích thước ảnh. Skeleton nối các điểm dọc từng ngón và các điểm gốc ở lòng bàn tay.

Hai thành phần này giúp người dùng quan sát vùng đang được theo dõi và xác định ngón nào bị nhận sai.

### 4. Trích xuất trạng thái ngón

Với ngón trỏ, giữa, áp út và út, kết hợp góc khớp PIP, DIP và khoảng cách từ đầu ngón đến gốc ngón. Ví dụ, ngón trỏ có các điểm `5, 6, 7, 8`, với PIP là điểm `6` và DIP là điểm `7`.

Góc tại điểm B được tính từ hai vectơ BA và BC. Ngón duỗi thường có góc gần `180°`. Khi tính góc và khoảng cách trên ảnh, chuyển tọa độ chuẩn hóa sang tọa độ pixel để hai trục dùng cùng đơn vị. Khoảng cách được chuẩn hóa theo kích thước bàn tay để giảm ảnh hưởng của khoảng cách tới webcam.

Ngón cái được xử lý riêng bằng góc khớp và độ mở so với lòng bàn tay. Kết quả mỗi ngón có ba trạng thái duỗi, gập và chưa rõ. Nếu có ngón chưa rõ, chưa chấp nhận lệnh chạy.

### 5. Lọc cử chỉ theo thời gian

Mỗi khung hình tạo ra một lệnh thô. Một lệnh chạy chỉ được xác nhận khi cùng một mẫu được giữ liên tục đủ thời gian. Bộ đếm thời gian được bắt đầu lại khi mẫu thay đổi.

Khi đang chờ xác nhận, đầu ra mô phỏng là `S`. Trạng thái chờ vẫn giữ mẫu ứng viên và thời điểm bắt đầu để tiếp tục xác nhận ở khung hình kế tiếp. Khi nắm tay, mất tay hoặc mẫu không hợp lệ, đầu ra chuyển ngay về `S` và lịch sử ứng viên được xóa.

Nếu thời gian giữa hai khung hình quá dài, xóa lịch sử ứng viên và bắt đầu xác nhận lại. Điều này tránh chấp nhận một lệnh chỉ dựa vào các khung hình nằm cách xa nhau.

## Tham số khởi tạo đề xuất

| Tham số | Giá trị ban đầu | Mục đích |
|---|---|---|
| Độ phân giải | `640 × 480` | Cân bằng chi tiết và tốc độ |
| Thời gian xác nhận cử chỉ | `250 ms` | Giảm lệnh sai khi chuyển tư thế |
| Khoảng cách tối đa giữa hai khung hợp lệ | `150 ms` | Phát hiện chuỗi nhận diện bị gián đoạn |
| Góc tham khảo cho trạng thái duỗi | Trên `160°` | Kết hợp với khoảng cách và khớp còn lại |
| Góc tham khảo cho trạng thái gập | Dưới `135°` | Kết hợp với khoảng cách và khớp còn lại |
| Trạng thái trung gian | Chưa rõ | Đưa đầu ra về `S` |

Các ngưỡng cần được hiệu chỉnh qua thực nghiệm. Độ chính xác và FPS sẽ được ghi nhận sau khi có chương trình chạy trên webcam.

## Mô phỏng chuyển động trên máy tính

| Lệnh | Hai bánh bên trái | Hai bánh bên phải | Kết quả mô phỏng |
|:---:|---|---|---|
| `F` | Quay tiến | Quay tiến | Đi tới |
| `B` | Quay lùi | Quay lùi | Đi lùi |
| `L` | Ngắt lực kéo | Quay tiến | Đầu xe rẽ trái |
| `R` | Quay tiến | Ngắt lực kéo | Đầu xe rẽ phải |
| `S` | Ngắt lực kéo | Ngắt lực kéo | Dừng |

Giao diện dự kiến gồm ảnh webcam có khung bao và skeleton, mẫu ngón hiện tại, lệnh thô, lệnh đã xác nhận, thời gian xác nhận và trạng thái bốn bánh. Khi kết nối xe thật, quán tính và độ bám mặt đường sẽ ảnh hưởng đến chuyển động thực tế.

## Công nghệ dự kiến

| Công nghệ | Vai trò |
|---|---|
| Python | Xử lý luồng chương trình và luật nhận diện |
| OpenCV | Thu webcam, tiền xử lý và hiển thị |
| MediaPipe Hand Landmarker | Phát hiện và theo dõi 21 điểm mốc |
| NumPy | Tính góc, vectơ và khoảng cách |

Mô hình Hand Landmarker cần được chuẩn bị khi triển khai. Hướng dẫn cài đặt và chạy sẽ được bổ sung cùng mã nguồn có thể kiểm thử.

## Kế hoạch triển khai

- [ ] Đọc webcam và hiển thị ảnh.
- [ ] Tích hợp MediaPipe, vẽ điểm mốc, khung bao và skeleton.
- [ ] Tính trạng thái từng ngón và nhận diện năm mẫu cử chỉ.
- [ ] Thêm lọc theo thời gian và đầu ra dừng khi mất tay.
- [ ] Hiển thị mô phỏng bốn bánh và lệnh đã xác nhận.
- [ ] Kiểm thử, ghi nhận sai số và hiệu chỉnh ngưỡng.
- [ ] Tích hợp Bluetooth và Arduino sau khi phần mềm ổn định.

[Kế hoạch bổ sung camera trên xe và tính năng né vật cản](docs/KE_HOACH_NE_VAT_CAN.md)

## Kịch bản kiểm thử phần mềm

| Kịch bản | Kết quả cần kiểm tra |
|---|---|
| Giữ từng cử chỉ hợp lệ | Lệnh đúng được xác nhận sau thời gian quy định |
| Đổi nhanh giữa các cử chỉ | Đầu ra về `S` trong thời gian chờ xác nhận |
| Đổi giữa 3 và 4 ngón | Phân biệt đúng trạng thái ngón út |
| Nắm bàn tay | Đầu ra chuyển về `S` ngay khi nhận diện được |
| Rút tay khỏi webcam | Đầu ra `S` và xóa lịch sử ứng viên |
| Xòe cả 5 ngón hoặc dùng mẫu ngoài bảng | Đầu ra `S` |
| Đưa tay sát mép hoặc xa webcam | Kiểm tra khả năng loại tư thế khó xác định |
| Thay đổi ánh sáng và nền | Ghi nhận số lần đúng, sai và FPS |
| Webcam lỗi hoặc xử lý bị gián đoạn | Đầu ra về `S`, không giữ lệnh chạy cũ |

Đánh giá bằng tỷ lệ nhận diện đúng từng cử chỉ, số lần chuyển nhầm giữa `F` và `B`, FPS và độ trễ từ lúc giữ cử chỉ đến lúc lệnh được xác nhận.

## Tài liệu tham khảo

- [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker)
- [Hand Landmarker cho Python](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python)
