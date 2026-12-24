# VH-Smart Car | Thiết kế phần mềm

**Một khung hình → một chế độ → một cặp lệnh và lý do.** Với MANUAL, người dùng chọn hướng bằng tư thế một bàn tay. Với AUTO, camera quan sát mã ArUco ID 7 để chọn hướng và xác nhận đến đích. Kết quả hiện trên PC. Chưa có đường truyền lệnh tới xe, phản hồi vận tốc, cảm biến vật cản hay điều khiển từng bánh.

[Kiến trúc](#kien-truc) · [Vòng đời](#vong-doi) · [MANUAL](#manual) · [Hiệu chỉnh](#hieu-chinh) · [AUTO](#auto) · [Mô phỏng](#mo-phong) · [Kiểm thử](#kiem-thu)

Các hình dùng Mermaid. Mở tệp trên GitHub hoặc trong trình xem Markdown hỗ trợ Mermaid. Trong lưu đồ quyết định, mỗi nút trả lệnh kết thúc xử lý **khung hiện tại**. Vòng camera vẫn tiếp tục nếu chưa thoát.

<a id="kien-truc"></a>
## 1. Kiến trúc và luồng dữ liệu

**Hình 1. Các thành phần chạy trên PC**

```mermaid
flowchart LR
    Cam[Webcam] --> Loop["run_camera"]
    Key[Bàn phím] --> Drive["DriveController"]
    Loop --> Mode{Chế độ}
    Model["hand_landmarker.task"] --> Hand
    Mode -->|MANUAL| Hand["read_manual<br/>MediaPipe và hình học ngón"]
    Mode -->|AUTO| Marker["aruco.py<br/>Chọn bốn góc ID 7"]
    Marker -->|Tâm mã| Offset["Sai lệch ngang"]
    Marker --> Pose["aruco_distance.py<br/>solvePnP"]
    Cal["Hiệu chỉnh camera"] --> NPZ[("K, D, kích thước ảnh")]
    NPZ --> Pose
    Side["Cạnh mã đo bằng mm"] --> Pose
    Offset --> Read["read_auto"]
    Pose --> Read
    Hand -->|hands, pattern| Drive
    Read -->|error_x, z_cm| Drive
    Loop -->|late, chiều rộng| Drive
    Drive -->|MANUAL| Filter["Lọc cử chỉ"]
    Drive -->|AUTO| Auto["AutoController.update"]
    Drive -->|Lỗi hoặc tạm dừng| Stop["S và lý do"]
    Filter --> View["draw_panel và nhật ký"]
    Auto --> View
    Stop --> View
```

[manual_atuo_controller.py](manual_atuo_controller.py) là điểm vào tích hợp. Giữ đúng cách viết `atuo` khi chạy. Hàm `project_module` tìm mô-đun ở thư mục hiện tại trước rồi mới tới `src/`. Việc tách hàm đọc ảnh khỏi bộ quyết định cho phép kiểm thử bằng dữ liệu số mà không mở webcam.

| Tầng | Dữ liệu và quy ước |
|---|---|
| Thu ảnh | OpenCV trả ảnh BGR, kích thước mảng theo thứ tự H, W, kênh. Cấu hình lưu theo W, H. |
| Nhận thức MANUAL | `hands` là số tay phát hiện. `pattern` gồm 5 giá trị 0, 1 hoặc `None`. Cả mẫu có thể vắng. |
| Nhận thức AUTO | `error_x` tính bằng pixel, âm bên trái. `z_cm` là độ sâu dương theo trục nhìn. Giá trị thiếu dùng `None`. |
| Giám sát | `problem` biểu thị lỗi cấu hình. `late` đánh dấu khoảng thời gian xử lý quá dài. |
| Quyết định | `(command, reason)` gồm ký tự S, L, R, B, F và lý do. AUTO chỉ dùng S, L, R, F. |
| Hiển thị | Vẽ ảnh, chế độ, lệnh, lý do, thông tin đo và FPS. Chỉ in lại khi bộ ba chế độ, lệnh, lý do thay đổi. |

<a id="vong-doi"></a>
## 2. Vòng đời và quyền điều khiển

**Hình 2. Khởi tạo, xử lý liên tục và giải phóng tài nguyên**

```mermaid
flowchart TD
    Start([Khởi động]) --> Test{Có --test?}
    Test -->|Có| Unit[Chạy run_test rồi thoát]
    Test -->|Không| Init["Kiểm tra tham số<br/>MANUAL, enabled = false"]
    Init --> Cal{Có --params?}
    Cal -->|Có| Load["Nạp K, D, size và tạo ArUcoDetector"]
    Load -->|Lỗi| Fail([Báo lỗi và thoát])
    Load -->|Đạt| Model[Thử nạp mô hình tay]
    Cal -->|Không| Model
    Model --> Any{Có ít nhất một chế độ khả dụng?}
    Any -->|Không| Fail
    Any -->|Có| Open["Mở webcam theo size hoặc 640 × 480"]
    Open -->|Lỗi| Close
    Open -->|Đạt| Read{Đọc được ảnh khác rỗng?}
    Read -->|Không| Close
    Read -->|Có| Mode{MANUAL?}
    Mode -->|Có| Hand["Lật ngang và đọc tay<br/>hoặc NO_HAND_MODEL"]
    Mode -->|Không| Tag["Giữ ảnh gốc và đọc mã<br/>hoặc NO_CALIBRATION, SIZE_MISMATCH"]
    Hand --> Time["Tính thời gian, FPS và late"]
    Tag --> Time
    Time --> Run["DriveController.update"]
    Run --> Show["Ghi thay đổi, vẽ bảng và imshow"]
    Show --> Quit{Q, Esc hoặc đóng cửa sổ?}
    Quit -->|Có| Close["ExitStack đóng các tài nguyên đã mở"]
    Quit -->|Không| Key["I đổi chi tiết hoặc handle_key"]
    Key --> Read
```

Thời gian lấy từ đồng hồ đơn điệu. Với MANUAL, dấu thời gian video bằng giá trị lớn hơn giữa số mili giây từ lúc bắt đầu và mốc trước cộng 1. Sau bước nhận diện, chương trình tính Δt giữa hai lần cập nhật, lần đầu tính từ lúc bắt đầu vòng lặp. FPS = 1/Δt khi Δt dương, còn lại bằng 0. Chỉ Δt **lớn hơn** 0,5 giây mới đặt `late=True`. Kiểm tra này chạy sau khi có ảnh nên không thể phát lệnh trong lúc hàm đọc camera đang bị treo.

**Hình 3. Trạng thái của bộ điều phối**

```mermaid
stateDiagram-v2
    [*] --> Cho
    state "Chờ, giữ S" as Cho
    state "MANUAL đang bật" as Tay
    state "AUTO đang bật" as Ma
    state "AUTO đã đến đích, giữ S" as Dich
    Cho --> Cho : M hoặc A chọn chế độ
    Cho --> Tay : N khi chọn MANUAL
    Cho --> Ma : N khi chọn AUTO
    Tay --> Tay : N bắt đầu lại
    Ma --> Ma : N bắt đầu lại
    Tay --> Cho : Space, M, A hoặc problem
    Ma --> Cho : Space, M, A hoặc problem
    Ma --> Dich : đủ ba ảnh gần và giữa
    Dich --> Ma : N
    Dich --> Cho : Space, M, A hoặc problem
```

- `reset` xóa cử chỉ trước, bộ đếm MANUAL và trạng thái AUTO gồm `paused, arrived, near, count, arrival_count`. Chỉ N đặt lại với `enabled=True`. Bấm lại chính chế độ đang dùng cũng đưa về chờ.
- Khi cập nhật, `problem` ưu tiên cao nhất và gọi reset. Sau khi khắc phục phải nhấn N. Nếu chỉ mất tay, mất mã hoặc ảnh trễ khi đang chạy, bộ đếm bị xóa nhưng chế độ vẫn bật và có thể tự xác nhận lại.
- Khi chờ, phần nhận diện vẫn chạy để xem trước. Các phím được đọc sau khi vẽ nên tác động lên lần xử lý kế tiếp. I bật/tắt số điểm và góc khớp trong MANUAL. Q, Esc hoặc đóng cửa sổ thoát từ mọi trạng thái.

<a id="manual"></a>
## 3. MANUAL — từ 21 điểm mốc đến lệnh

**Hình 4. Sơ đồ nối điểm và vị trí các khớp**

```mermaid
flowchart BT
    W["0 · Cổ tay"] --- C1["1 · CMC"] --- C2["2 · MCP"] --- C3["3 · IP"] --- C4["4 · Đầu ngón cái"]
    W --- I5["5 · MCP"] --- I6["6 · PIP"] --- I7["7 · DIP"] --- I8["8 · Trỏ"]
    I5 --- M9["9 · MCP"] --- M10["10 · PIP"] --- M11["11 · DIP"] --- M12["12 · Giữa"]
    M9 --- R13["13 · MCP"] --- R14["14 · PIP"] --- R15["15 · DIP"] --- R16["16 · Áp út"]
    R13 --- P17["17 · MCP"] --- P18["18 · PIP"] --- P19["19 · DIP"] --- P20["20 · Út"]
    P17 --- W
```

MediaPipe Hand Landmarker chạy ở chế độ VIDEO với tối đa hai tay để phát hiện trường hợp nhiều tay. Ảnh lật ngang được đổi BGR → RGB và đóng gói thành `mp.Image`. Mỗi điểm chuẩn hóa được đổi thành **Pᵢ = (xᵢW, yᵢH)**. Bộ phân loại dùng tọa độ thực 2D. Khi vẽ mới chuyển sang số nguyên và mở rộng khung bao 16 px mỗi phía.

### 3.1. Cơ sở hình học

Gọi d(A,B) là khoảng cách Euclid. Với u = A − B và v = C − B, góc tại B tính theo độ bằng

```text
θ(A,B,C) = (180/π) × acos(clamp((u·v) / (‖u‖ × ‖v‖), −1, 1))
```

Nếu một vectơ ngắn hơn 10⁻⁶ hoặc cosin không hữu hạn, góc chưa xác định. Giới hạn cosin tránh sai số làm tròn vượt miền của acos.

Với bốn ngón dài, A là khớp gốc MCP, B là khớp gần PIP, C là khớp xa DIP, D là đầu ngón. Tính α = θ(A,B,C), β = θ(B,C,D) và **r = d(A,D) / [d(A,B) + d(B,C) + d(C,D)]**. Đường thẳng nối hai đầu ngắn hơn hoặc bằng đường gấp khúc. Khi ngón thẳng, r tiến gần 1. Tỉ số giảm phụ thuộc vào kích thước tay trên ảnh, nhưng phối cảnh và che khuất vẫn có thể làm sai góc.

Ngón cái dùng góc γ = θ(P₂,P₃,P₄) và độ mở **q = d(P₄,P₁₇) / d(P₅,P₁₇)**. Mẫu số là bề rộng lòng bàn tay. Các ngưỡng dưới đây là quy tắc thực nghiệm trong mã nguồn.

**Hình 5. Phân loại từng ngón trong get_hand_pattern**

```mermaid
flowchart TD
    A{Ngón cái?} -->|Có| B{"Góc IP hợp lệ và rộng lòng tay ≥ 10⁻⁶?"}
    B -->|Không| U["None · Chưa rõ"]
    B -->|Có| C{"q ≥ 1,35 và γ ≥ 150°?"}
    C -->|Có| One["1 · Duỗi"]
    C -->|Không| Zero["0 · Gập"]
    A -->|Không| D{Cả hai góc hợp lệ?}
    D -->|Không| U
    D -->|Có| E{"α ≥ 160° và β ≥ 150°<br/>và r ≥ 0,85?"}
    E -->|Có| One
    E -->|Không| F{"r ≤ 0,70 và<br/>ít nhất một góc ≤ 140°?"}
    F -->|Có| Zero
    F -->|Không| U
```

### 3.2. Bảng cử chỉ và lọc thời gian

Đọc từ trái sang phải theo thứ tự **cái, trỏ, giữa, áp út, út**. Vị trí từng ngón quyết định lệnh. Ví dụ cùng duỗi hai ngón nhưng chỉ mẫu 01100 cho lệnh R.

| Mẫu | Tư thế | Lệnh thô | Lý do |
|---|---|---|---|
| 00000 | Nắm tay | S · Dừng | FIST |
| 01000 | Trỏ | L · Trái | LEFT |
| 01100 | Trỏ và giữa | R · Phải | RIGHT |
| 01110 | Trỏ, giữa và áp út | B · Lùi | BACKWARD |
| 01111 | Bốn ngón dài | F · Tiến | FORWARD |
| Thiếu mẫu hoặc có ? | Không đủ dữ liệu | S | UNCLEAR |
| Mẫu khác, kể cả 11111 | Ngoài bảng | S | UNKNOWN_GESTURE |

**Hình 6. Quyết định MANUAL khi đã bật**

```mermaid
flowchart TD
    A{Ảnh trễ?} -->|Có| T[FRAME_DELAY]
    A -->|Không| B{Số tay?}
    B -->|0| N[NO_HAND]
    B -->|2| M[MULTIPLE_HANDS]
    B -->|1| C{Đủ 21 điểm hữu hạn?}
    C -->|Không| U[UNCLEAR]
    C -->|Có| D["Ghép 5 trạng thái và tra GESTURES"]
    D -->|S| Clear["Xóa last_gesture và count<br/>Trả S ngay kèm lý do"]
    T --> Clear
    N --> Clear
    M --> Clear
    U --> Clear
    D -->|L, R, B, F| E{Giống lệnh trước?}
    E -->|Không| Reset["Ghi lệnh mới, count = 0"]
    E -->|Có| Inc["Tăng count, tối đa 3"]
    Reset --> Inc
    Inc --> Enough{"count = 3?"}
    Enough -->|Chưa| Wait["S · CONFIRM_GESTURE"]
    Enough -->|Đủ| Move[Trả lệnh và lý do]
```

Ví dụ lệnh thô `L L L R R R S` cho đầu ra `S S L S S R S`. Tại 30 FPS ổn định, từ lần đầu thấy L đến lần thứ ba cách hai chu kỳ, xấp xỉ 67 ms, chưa tính độ trễ thu và xử lý ảnh. Đây là bộ đếm liên tiếp, không lấy đa số trong cửa sổ trượt.

<a id="hieu-chinh"></a>
## 4. Hiệu chỉnh camera và kiểm tra sai số

### 4.1. Mô hình chiếu

Điểm trên vật thể P chuyển sang hệ camera qua **(X,Y,Z)ᵀ = RP + t**. Với mô hình lỗ kim, x = X/Z, y = Y/Z. Sau khi áp dụng hệ số méo D ta được (x′, y′), rồi chiếu ra pixel **u = fₓx′ + cₓ, v = fᵧy′ + cᵧ**.

```text
    ┌ fₓ  0  cₓ ┐
K = │ 0  fᵧ  cᵧ │      D = (k₁, k₂, p₁, p₂, k₃) cho bộ dữ liệu hiện có
    └ 0   0   1 ┘
```

K lưu tiêu cự theo pixel và điểm chính. Các k mô tả méo xuyên tâm, các p mô tả méo tiếp tuyến. Với nhiều ảnh bảng ở các tư thế khác nhau, `calibrateCamera` ước lượng K, D và tư thế từng ảnh sao cho hình chiếu của lưới gần các góc quan sát. RMS = √(Σ‖điểm đo − điểm chiếu lại‖² / số điểm), tính bằng pixel.

**Hình 7. Tạo và kiểm tra bộ thông số**

```mermaid
flowchart TD
    Start["Đo cạnh ô, mở camera, cố định W và H"] --> Gray[Ảnh xám]
    Gray --> Find{"findChessboardCorners<br/>đủ 9 × 6 góc trong?"}
    Find -->|Không| Gray
    Find -->|Có| Refine["cornerSubPix<br/>tối đa 30 vòng, epsilon 0,001"]
    Refine --> Save["Space lưu ảnh PNG và tọa độ"]
    Save --> Check{"Nhấn C và có ít nhất 10 ảnh?"}
    Check -->|Chưa| Gray
    Check -->|Đủ| Grid["Tạo 54 điểm dạng i × s, j × s, 0"]
    Grid --> Fit[calibrateCamera]
    Fit --> Valid{RMS, K và D hữu hạn?}
    Valid -->|Không| Retry[Kiểm tra bộ ảnh và chụp lại]
    Valid -->|Có| File[("camera_params.npz")]
    File --> Inspect["check_calibration.py<br/>đọc lại ảnh và tìm góc"]
    Inspect --> Pose["solvePnP cho từng ảnh"]
    Pose --> Reproject["projectPoints và tính sai số mỗi góc"]
    Reproject --> Report["Xem ảnh có sai số lớn"]
```

[calibrate_camera.py](calibration/calibrate_camera.py) mặc định s = 20 mm. Cần nhập kích thước thực. Đổi vị trí, góc nghiêng và đưa bảng tới vùng rìa để quan sát méo. [check_calibration.py](calibration/check_calibration.py) có thể tạo bộ thông số khi chưa có tệp và đủ ảnh hợp lệ cùng kích thước.

**Hình 8. Tinh chỉnh tùy chọn bằng [refine_calibration.py](calibration/refine_calibration.py)**

```mermaid
flowchart TD
    A["Đọc bản gốc 5 hệ số và ít nhất 11 ảnh hợp lệ"] --> B["Thử k1, k1+k2, k1+k2+k3<br/>mỗi loại giữ hết hoặc lọc góc"]
    B --> C["Ước lượng K, D trên tập huấn luyện"]
    C --> D{Bật lọc?}
    D -->|Có| E["Chỉ bỏ góc lỗi trên 2,5 px nếu<br/>số góc lỗi từ 1 đến 1/4 số góc ảnh"]
    E --> F[Tính lại nếu đã bỏ góc]
    D -->|Không| G{Ánh xạ vùng ảnh đạt kiểm tra?}
    F --> G
    G -->|Không| X[Loại ứng viên]
    G -->|Có| H["Lặp theo các tập kiểm tra<br/>ước lượng tư thế và chiếu lại"]
    H --> I{Các lần chia đều hợp lệ?}
    I -->|Không| X
    I -->|Có| J["Tính RMS kiểm tra chéo"]
    J --> K["Sau khi xét hết, chọn điểm thấp nhất"]
    K --> L[("Lưu camera_params_trial_*.npz riêng")]
```

Chia 5 nhóm từ 13 ảnh trở lên, với 11–12 ảnh lần lượt giữ lại một ảnh để kiểm tra. Hàm `check_mapping` xét tiêu cự, điểm chính, độ phủ tới góc ảnh và tính đơn điệu của phép biến dạng bằng cách lấy mẫu theo bán kính. Nếu mọi ứng viên bị loại thì không lưu bản thử.

**Số liệu đọc từ [phiên cam0](calibration/images/cam0_640x480_20261221_203831_984275/)** — cả hai tệp ghi 21 ảnh, 640 × 480, cạnh ô 7 mm.

| Tệp | fₓ, fᵧ (px) | cₓ, cᵧ (px) | RMS khớp (px) | RMS kiểm tra chéo (px) |
|---|---|---|---|---|
| camera_params.npz | 545,01 · 547,17 | 308,77 · 256,34 | 0,502 | Không lưu |
| Bản thử 204819, k1 có lọc | 516,95 · 516,81 | 303,53 · 244,69 | 0,370 | 0,506 |

Bản thử đã lọc góc nên hai RMS khớp dùng tập điểm khác nhau. Muốn đánh giá sai số Z theo cm cần đo đối chứng ở nhiều độ sâu và vị trí ảnh. Chương trình dùng đúng tệp truyền qua `--params`.

<a id="auto"></a>
## 5. AUTO — bám tâm mã và dừng theo độ sâu

### 5.1. Phát hiện và đo

**Hình 9. Luồng từ ảnh gốc tới hai đại lượng điều khiển**

```mermaid
flowchart TD
    A["Ảnh không lật"] --> B{W, H trùng hiệu chỉnh?}
    B -->|Không| Err["SIZE_MISMATCH và reset"]
    B -->|Có| C["Ảnh xám → ArucoDetector<br/>DICT_4X4_50"]
    C --> D{"Có đúng một ID 7?"}
    D -->|Không| Lost["error_x và z_cm đều None"]
    D -->|Có| P["Bốn góc ảnh theo thứ tự phát hiện"]
    P --> Mean["Trung bình tọa độ bốn góc"]
    Mean --> X["error_x = ū − W/2"]
    P --> Solve["solvePnP ITERATIVE"]
    Model["Bốn góc vật thể, K và D"] --> Solve
    Solve --> Good{"Thành công, t hữu hạn và t_z dương?"}
    Good -->|Có| Z["z_cm = t_z / 10"]
    Good -->|Không hoặc lỗi| Invalid["z_cm = None"]
    X --> Out["Trả dữ liệu và vẽ vùng giữa"]
    Z --> Out
    Invalid --> Out
    Lost --> Out
```

[aruco.py](aruco.py) cho phép các ID khác cùng xuất hiện. Thiếu ID 7 hoặc có hai mã cùng ID 7 đều làm mất mục tiêu. Tâm dùng trung bình số học bốn đỉnh. Bộ lái so sánh với **W/2**, còn phép đo độ sâu dùng điểm chính trong K. Hai giá trị này có thể khác nhau.

Trong [aruco_distance.py](aruco_distance.py), gọi a bằng nửa cạnh ngoài viền đen đo theo mm, bỏ lề trắng. Bốn điểm vật thể lần lượt là (−a,a,0), (a,a,0), (a,−a,0), (−a,−a,0). Bài toán PnP tìm R và t để hình chiếu các điểm này khớp với các góc ảnh. Vì gốc đặt ở tâm mã, t_z là độ sâu tâm mã theo trục quang học. Khoảng cách xiên tới tâm là ‖t‖. Vị trí cản trước xe chưa được đưa vào phép tính.

Khi chạy riêng công cụ đo **không có hiệu chỉnh**, cạnh ảnh ℓ là trung bình bốn cạnh. Nhấn R lưu trung vị tối đa 5 mẫu cạnh gần nhất ở độ sâu mốc Z₀ (mặc định 50 cm). Từ quan hệ gần đúng ℓ ≈ f × cạnh thật / Z, suy ra **Z ≈ Z₀ × ℓ₀ / ℓ**. Ví dụ mốc 180 px tại 50 cm, ảnh hiện tại 120 px cho khoảng 75 cm. Cần giữ nguyên camera, zoom, kích thước mã và hướng mã gần song song mặt cảm biến. Bộ tích hợp chỉ dùng PnP.

### 5.2. Quyết định theo thứ tự ưu tiên

**Hình 10. Kiểm tra đầu vào trong [AutoController.update](auto_control.py)**

```mermaid
flowchart TD
    A{paused?} -->|Có| PS["S · PAUSED"]
    A -->|Không| B{arrived?}
    B -->|Có| AR["S · ARRIVED"]
    B -->|Không| C{Ảnh trễ?}
    C -->|Có| D[FRAME_DELAY]
    C -->|Không| E{"W dương, e và W hữu hạn<br/>và trị tuyệt đối e ≤ W/2?"}
    E -->|Không| F[NO_TARGET]
    E -->|Có| G{Z hữu hạn và dương?}
    G -->|Không| H[INVALID_Z]
    D --> Stop["Xóa hai bộ đếm, giữ near<br/>trả S với lý do tương ứng"]
    F --> Stop
    H --> Stop
    G -->|Có| Next["Xét độ sâu ở hình 11"]
```

Trong bản tích hợp, Space gọi reset và khóa ở `DriveController`. Bản chạy riêng `auto_control.py` bắt đầu ngay, Space đặt `auto.paused`, N đặt lại trạng thái. Trong cả hai bản, trạng thái đến đích được xét trước dữ liệu mất hoặc trễ ở tầng AUTO.

**Hình 11. Dừng gần, xác nhận đến đích và cho phép di chuyển**

Quy ước e = error_x, b = 0,05W, T = stop_cm (mặc định 30 cm), n = count, m = arrival_count.

```mermaid
flowchart TD
    A{"Z ≤ T?"} -->|Có| B["near = true, n = 0"]
    B --> C{"|e| ≤ b?"}
    C -->|Không| D["m = 0<br/>S · NEAR_OFF_CENTER"]
    C -->|Có| E["m tăng 1"]
    E --> F{"m ≥ 3?"}
    F -->|Chưa| G["S · CHECK_ARRIVAL"]
    F -->|Đủ| H["arrived = true<br/>S · ARRIVED"]
    A -->|Không| I["m = 0"]
    I --> J{"near và Z ≤ T + 3 cm?"}
    J -->|Có| K["n = 0<br/>S · HOLD_NEAR"]
    J -->|Không| L["Tăng n, tối đa 3"]
    L --> M{"n = 3?"}
    M -->|Chưa| N["S · CONFIRM_ID"]
    M -->|Đủ| O["near = false"]
    O --> P{"e nhỏ hơn −b?"}
    P -->|Có| Q["L · LEFT"]
    P -->|Không| R{"e lớn hơn b?"}
    R -->|Có| S["R · RIGHT"]
    R -->|Không| T["F · FORWARD"]
```

**Vùng giữa** giảm đổi hướng do rung ngang. Khi W = 640 px, b = 32 px. Sau xác nhận, tâm mã bên trái 288 px cho L, từ 288 đến 352 px kể cả hai biên cho F, bên phải 352 px cho R. AUTO đếm **khung đủ điều kiện di chuyển**, không yêu cầu cùng hướng. Khi n đã bằng 3, hướng thay đổi ngay theo e.

**Vùng trễ theo độ sâu** phụ thuộc lịch sử. Với T = 30 cm, Z = 32 cm có thể cho tiến nếu chưa từng vào gần. Sau khi Z ≤ 30 cm, cùng giá trị 32 cm sẽ giữ S. Muốn rời vùng gần trước khi đến đích cần ba khung hợp lệ liên tiếp trên 33 cm. Lúc gần mà lệch, chương trình dừng ngay, không tự quay chỉnh.

**Hình 12. Một lượt AUTO ở 640 × 480, T = 30 cm**

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant D as DriveController
    participant A as AutoController
    participant V as Màn hình
    U->>D: A rồi N
    D->>A: Reset cho lượt mới
    loop Hai ảnh đầu, Z = 50 cm
        D->>A: e = −40 px
        A-->>V: S · CONFIRM_ID qua bộ điều phối
    end
    D->>A: e = −40, Z = 50
    A-->>V: L · LEFT
    D->>A: e = 0, Z = 42
    A-->>V: F · FORWARD
    D->>A: e = 45, Z = 29
    A-->>V: S · NEAR_OFF_CENTER
    D->>A: e = 0, Z = 32
    A-->>V: S · HOLD_NEAR
    loop Hai ảnh gần và giữa
        D->>A: e = 0, Z = 29
        A-->>V: S · CHECK_ARRIVAL
    end
    D->>A: e = 0, Z = 30
    A-->>V: S · ARRIVED
    D->>A: Mất mã
    A-->>V: S · ARRIVED
```

<a id="mo-phong"></a>
## 6. Giao diện mô phỏng và các chương trình độc lập

**Hình 13. Vòng lặp Tkinter của [demo_gui.py](demo_gui.py)**

```mermaid
flowchart TD
    User["Phím, nút, kéo mã hoặc thanh Z"] --> State["Cập nhật trạng thái giả lập"]
    State --> Tick["tick tính Δt và gọi step"]
    Tick --> Approach{"AUTO, bật tự tiến, lệnh trước F,<br/>không trễ, mã hiện ở giữa và Z trên 30?"}
    Approach -->|Có| Step["Giảm Z đúng 1 cm"]
    Approach -->|Không| Decide
    Step --> Decide["decide kiểm tra bật, đến đích, trễ, mất tín hiệu"]
    Decide -->|Dừng| Out["Ghi lệnh và lý do"]
    Decide -->|MANUAL| Hand["Kiểm tra hai tay, tra mẫu giả lập<br/>và xác nhận cử chỉ"]
    Decide -->|AUTO| Auto["So sánh X với 320 ± 32<br/>xét Z, vùng trễ và bộ đếm"]
    Hand --> Out
    Auto --> Out
    Out --> Draw["Đồng bộ thanh Z và cập nhật giao diện"]
    Draw -->|Hẹn sau 100 ms| Tick
```

Chạy `python software/demo_gui.py` từ thư mục gốc. Chọn M hoặc A rồi N. Dùng 0–5 để chọn tư thế, H để ẩn/hiện, các phím mũi tên để dịch mã và đổi Z trong AUTO. Space dừng. Bản này tự cài đặt logic với đầu vào giả lập. Mỗi bước giảm Z minh họa tiến gần, chưa mô hình hóa động lực học xe.

| Tệp | Luồng thử riêng và khác biệt cần lưu ý |
|---|---|
| [hand.py](hand.py) | Lớp handDetector tìm tay, vẽ và lấy vị trí điểm bằng findHands, findPosition. |
| [test.py](test.py) | Mở video, chạy bộ phát hiện một tay và hiển thị kết quả. |
| [main.py](main.py) | Lật ảnh → nhận tối đa hai tay → vẽ khớp, góc và khung bao → lấy tay đầu tiên → hiện lệnh thô. Không có bước xác nhận ba ảnh hay chuyển AUTO. |
| [aruco.py](aruco.py) | Phát hiện, chọn đích, tính tâm và độ lệch, vẽ kết quả. |
| [thu_aruco.py](thu_aruco.py) | Ưu tiên tạm dừng → vật cản giả → thiếu đích → chưa đủ ba ảnh → gần giả → hướng. N đổi cờ gần, O đổi cờ vật cản, Space bật/tắt tạm dừng. |
| [aruco_distance.py](aruco_distance.py) | Thử đo theo mốc hoặc PnP. |
| [auto_control.py](auto_control.py) | Thử riêng AUTO với camera đã hiệu chỉnh. Sai kích thước ảnh làm chương trình riêng thoát. |

<a id="kiem-thu"></a>
## 7. Chạy và kiểm chứng

Xem [hướng dẫn cài đặt](../README.md). Trong PowerShell ở thư mục gốc, sau khi kích hoạt môi trường Python, chọn một lệnh chạy tại một thời điểm.

```powershell
# Chỉ thử MANUAL
python software/manual_atuo_controller.py

# Ví dụ dùng phiên hiệu chỉnh có sẵn nếu đúng camera và mã có cạnh 45 mm
$params = "software/calibration/images/cam0_640x480_20261221_203831_984275/camera_params.npz"
python software/manual_atuo_controller.py --camera 0 --params "$params" --marker-mm 45 --stop-cm 30
```

Trong bản tích hợp, mặc định cạnh mã là 45 mm. Nếu cạnh đo khác, phải truyền số đo thực tế. Nhầm cạnh ô bàn cờ với cạnh mã sẽ làm sai tỉ lệ Z.

| Kiểm tra không cần camera | Phạm vi | Kết quả khi lập tài liệu |
|---|---|---|
| `python software/manual_atuo_controller.py --test` | Chuyển chế độ và quyết định | 60/60 |
| `python software/auto_control.py --test` | Biên ngang, Z, bộ đếm, giữ dừng | 45/45 |
| `python software/aruco_distance.py --test` | Độ sâu tổng hợp 30, 50, 75, 100 cm | 4/4 |
| `python software/thu_aruco.py --test` | Mã mẫu và cờ mô phỏng | 12/12 |
| `python software/demo_gui.py --test` | Trạng thái mô phỏng GUI | 57/57 |

### Kịch bản kiểm tra với webcam

| Thao tác | Kết quả cần quan sát |
|---|---|
| Khởi động, giơ tay trước khi nhấn N | Có thể thấy điểm mốc nhưng vẫn giữ S |
| Nhấn N, giơ ngón trỏ ổn định rồi đưa tay thứ hai vào | L sau ba mẫu hợp lệ, sau đó S với MULTIPLE_HANDS khi phát hiện hai tay |
| Đang có lệnh, nhấn A khi đã nạp hiệu chỉnh | Dừng và chờ N, bộ đếm cũ bị xóa |
| Che mã hoặc đưa hai mã ID 7 vào khung khi đang tiến | S với NO_TARGET, cần xác nhận lại khi mã xuất hiện |
| Giữ mã gần nhưng lệch, sau đó đưa về giữa | S ngay khi gần, ARRIVED sau ba ảnh liên tiếp gần và giữa |
| Đã ARRIVED, đưa mã ra xa | Giữ S đến khi bắt đầu lượt mới hoặc đặt lại chế độ |

Để đánh giá thực nghiệm, ghi riêng số lần nhận đúng từng cử chỉ, tỉ lệ dừng nhầm, FPS, thời gian từ đổi tư thế tới đổi lệnh và sai số tuyệt đối |Z đo − Z chuẩn| theo từng khoảng cách. Các kiểm thử trên dùng dữ liệu mô phỏng, chưa đo những chỉ số này trên camera hay xe thật.
