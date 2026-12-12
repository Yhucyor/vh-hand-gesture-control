# VH-Smart Car — Hướng dẫn kết nối Python, Arduino, HC-05 và xe bốn bánh

Tài liệu dành cho dự án nhận diện cử chỉ bàn tay bằng Python, OpenCV và MediaPipe trên Windows. Phần cứng theo thiết kế gồm Arduino Uno R3, HC-05, một module L298N và bốn motor DC, mỗi bánh một motor.

Tài liệu đi từ kiểm tra giao tiếp đến thử motor và ghép webcam. Các đoạn code là bản triển khai tham khảo. Chúng chưa được chạy trên chiếc xe của bạn. Chân đấu nối, jumper nguồn và tốc độ motor cần đối chiếu thiết bị thực tế.

## Mục lục

1. Mục tiêu và trình tự thực hiện
2. Kiến trúc và vai trò từng thành phần
3. Chuẩn bị thiết bị, nguồn và môi trường
4. Quy ước cử chỉ và giao thức
5. Kiểm tra giao tiếp qua USB
6. Đấu HC-05 và ghép nối Bluetooth
7. Kiểm tra giao tiếp Bluetooth
8. Đấu L298N và bốn motor
9. Firmware điều khiển xe hoàn chỉnh
10. Giải thích firmware
11. Bộ gửi lệnh Python
12. Kiểm tra motor bằng bàn phím
13. Ghép vào chương trình webcam
14. Bộ lọc thời gian làm sau
15. Quy trình kiểm thử và ghi nhận kết quả
16. Xử lý lỗi
17. Cấu trúc repo và quản lý phiên bản
18. Thuật ngữ và nguồn tham khảo

## 1. Mục tiêu và trình tự thực hiện

Làm từng giai đoạn và ghi lại kết quả trước khi thay đổi thêm một thành phần.

| Giai đoạn | Đầu vào | Kết quả cần thấy |
|---|---|---|
| A. USB | Nhập F/B/L/R/S trên Python | Arduino trả ACK tương ứng |
| B. Bluetooth | Cùng chương trình Python, đổi cổng COM | ACK được nhận qua HC-05 |
| C. Motor | Chọn lệnh bằng bàn phím và gửi định kỳ | Bánh quay đúng chiều, dừng khi mất lệnh |
| D. Webcam thử trên bàn | Cử chỉ bàn tay | Quan sát lệnh và phản ứng khi bánh được kê khỏi mặt đất |
| E. Hoàn thiện | Hiệu chỉnh nhận diện và thêm bộ lọc | Thử xe trên sàn với tốc độ thấp |

Bạn đã chọn làm bộ lọc cử chỉ theo thời gian sau. Vì vậy các phép thử ban đầu sử dụng bàn phím hoặc hiển thị lệnh thô. Watchdog trên Arduino có thể triển khai ngay vì nó xử lý việc mất dữ liệu truyền đến xe.

## 2. Kiến trúc và vai trò từng thành phần

### 2.1. Dữ liệu đi như thế nào?

```mermaid
flowchart TD
    A["Webcam"] --> B["Python nhận diện cử chỉ"]
    B --> C["Tạo ký tự F/B/L/R/S"]
    C --> D{"Đường truyền được chọn"}
    D -- USB --> E["Cổng USB Arduino"]
    D -- Bluetooth --> F["HC-05"]
    F --> G["SoftwareSerial D2/D3"]
    E --> H["Arduino xử lý lệnh"]
    G --> H
    H --> I["L298N"]
    I --> J["Hai motor trái"]
    I --> K["Hai motor phải"]
```

### 2.2. Vai trò từng khối

| Thành phần | Công việc |
|---|---|
| Python | Nhận ảnh, xác định cử chỉ, tạo và gửi lệnh |
| pySerial | Mở cổng COM, ghi byte, đọc dữ liệu phản hồi |
| Bluetooth laptop | Tạo liên kết không dây với HC-05 |
| HC-05 | Chuyển dữ liệu Bluetooth SPP thành UART và ngược lại |
| Arduino Uno R3 | Đọc ký tự, quản lý timeout, đặt chiều quay và PWM |
| L298N | Điều khiển dòng điện cấp tới hai nhóm motor |
| Nguồn motor | Cung cấp năng lượng cho bốn motor |

Số motor là bốn nhưng thiết kế điều khiển có hai nhóm. Hai motor cùng bên nhận cùng tín hiệu. Điều khiển độc lập từng bánh cần thêm kênh công suất.

## 3. Chuẩn bị thiết bị, nguồn và môi trường

### 3.1. Danh sách thiết bị

| Thiết bị | Số lượng | Ghi chú |
|---|---:|---|
| Laptop Windows có webcam | 1 | Đã chạy chương trình nhận diện |
| Arduino Uno R3 | 1 | Phiên bản dùng ATmega328P |
| Cáp USB truyền dữ liệu | 1 | Kiểm tra board xuất hiện thành cổng COM |
| HC-05 dạng breakout | 1 | Xác minh điện áp cấp trên module thực tế |
| L298N dạng module | 1 | Có ENA, ENB, IN1–IN4, OUT1–OUT4 |
| Motor DC giảm tốc | 4 | Xác minh điện áp định mức và dòng khởi động/kẹt trục |
| Khung xe bốn bánh | 1 | Mỗi bánh một motor |
| Điện trở 1 kΩ và 2 kΩ | Mỗi loại 1 | Hạ tín hiệu TX Arduino trước RXD HC-05 |
| Nguồn motor, công tắc, dây | Theo xe | Phù hợp điện áp và dòng của cả hệ thống |
| Nguồn USB cho Arduino | 1 | USB laptop khi thử, nguồn USB phù hợp khi chạy không dây |

### 3.2. Xác minh nguồn trước khi đấu

Arduino cấp tín hiệu điều khiển. Dòng chạy motor đi từ nguồn motor qua L298N. Nối chung GND của Arduino, HC-05, L298N và nguồn motor.

Dòng cần xét trên mỗi kênh là dòng của hai motor cùng bên, bao gồm khởi động và kẹt bánh. Con số 2 A trong datasheet chip có điều kiện nhiệt và vận hành, khả năng của module thực tế còn phụ thuộc tản nhiệt và dây nối. Đo dòng hoặc tra datasheet motor trước khi quyết định một L298N có phù hợp cho bốn motor của bạn. Tham khảo [datasheet L298](https://www.st.com/resource/en/datasheet/l298.pdf).

Nguồn 4 pin AA có thể làm xe yếu khi tải lớn, đặc biệt do sụt áp của L298N. Tăng điện áp cần căn cứ định mức motor và driver. PWM giới hạn điện áp trung bình nhưng xung điện áp vẫn liên quan trực tiếp đến nguồn, nên cần chọn nguồn phù hợp định mức motor.

Trong thử nghiệm motor đầu tiên, kê chắc khung xe để bánh rời mặt bàn, dùng nguồn đúng cực và có công tắc ngắt thuận tiện. Kiểm tra dây khi đã ngắt nguồn.

### 3.3. Dùng đúng môi trường Python

Mở Terminal tại thư mục gốc repo.

```powershell
.\.venv\Scripts\python.exe -m pip install pyserial
```

Kiểm tra đúng trình thông dịch và thư viện.

```powershell
.\.venv\Scripts\python.exe -c "import sys, serial; print(sys.executable); print(serial.__version__)"
```

Nếu chưa tạo `.venv`, tạo môi trường rồi cài các thư viện dự án trước khi chạy các lệnh trên.

Gói cài là `pyserial`, tên import là `serial`. Các file trong repo nên dùng tên như `test_usb.py`, `test_keyboard.py`, `serial_controller.py` để tránh trùng tên thư viện.

### 3.4. Liệt kê cổng COM

```powershell
.\.venv\Scripts\python.exe -m serial.tools.list_ports
```

USB Arduino và Bluetooth HC-05 thường có cổng khác nhau. COM5 và COM8 trong tài liệu là ví dụ, hãy thay bằng cổng thật.

## 4. Quy ước cử chỉ và giao thức

### 4.1. Bảng cử chỉ của dự án

Mẫu theo thứ tự `[cái, trỏ, giữa, áp út, út]`. Giá trị 1 là duỗi, 0 là gập.

| Cử chỉ | Mẫu | Lệnh | Hai motor trái | Hai motor phải |
|---|:---:|:---:|---|---|
| Nắm tay | 00000 | S | Ngắt lực kéo | Ngắt lực kéo |
| Duỗi ngón trỏ | 01000 | L | Ngắt lực kéo | Tiến |
| Duỗi ngón trỏ và giữa | 01100 | R | Tiến | Ngắt lực kéo |
| Duỗi trỏ, giữa, áp út | 01110 | B | Lùi | Lùi |
| Duỗi bốn ngón, gập ngón cái | 01111 | F | Tiến | Tiến |
| Mất tay, ngón chưa rõ, mẫu ngoài bảng | — | S | Ngắt lực kéo | Ngắt lực kéo |

Ngón út phân biệt F và B. Khi nó chưa rõ, đầu ra là S.

### 4.2. Gói dữ liệu

| Chiều truyền | Dạng dữ liệu | Ví dụ |
|---|---|---|
| Python → Arduino | Một ký tự ASCII in hoa | F |
| Arduino → Python | Một dòng kết thúc bằng xuống dòng | ACK:F |

Baud rate ban đầu là 9600, 8 bit dữ liệu, không parity, một stop bit. HC-05 phải có UART data baud phù hợp. Baud chế độ AT có thể khác baud truyền dữ liệu.

`ACK:F` xác nhận Arduino đã đọc F. Để biết bánh đang quay đúng, cần kiểm tra đầu ra, nguồn và chuyển động thực tế.

### 4.3. Gửi lặp và timeout

| Tham số | Giá trị khởi tạo |
|---|---:|
| Gửi nhắc lại lệnh hiện tại | Mỗi 100 ms |
| Arduino tự ngắt lực kéo khi mất lệnh | 500 ms |
| Ngắt lực kéo trước khi áp dụng lệnh chạy mới | 120 ms |

Gửi lặp còn gọi là heartbeat. Khi giữ cử chỉ F, Python tiếp tục gửi F khoảng 10 lần/giây. Chỉ gửi lúc đổi lệnh sẽ khiến watchdog tự dừng sau 500 ms dù bạn vẫn giữ tay.

Các mốc này là giá trị thiết kế thử nghiệm. Thời gian từ mất tay đến dừng cơ học còn gồm thời gian xử lý ảnh, truyền dữ liệu và quán tính.

## 5. Kiểm tra giao tiếp qua USB

### 5.1. Nạp sketch USB

1. Cắm Uno bằng cáp USB.
2. Chọn board Arduino Uno và cổng tương ứng trong Arduino IDE.
3. Tạo sketch `usb_echo` và nạp code sau.
4. Đóng Serial Monitor sau khi nạp để Python mở cổng.

```cpp
void setup() {
  Serial.begin(9600);
}

void loop() {
  if (Serial.available() > 0) {
    char command = Serial.read();

    if (command == 'F' || command == 'B' ||
        command == 'L' || command == 'R' || command == 'S') {
      Serial.print("ACK:");
      Serial.println(command);
    }
  }
}
```

`setup()` chạy một lần khi khởi động. `loop()` chạy lặp. `available()` kiểm tra byte đang chờ, `read()` đọc một byte, `println()` gửi dữ liệu kèm xuống dòng. Tham khảo [Arduino Serial](https://docs.arduino.cc/language-reference/en/functions/communication/serial/).

### 5.2. Tạo `test_usb.py`

```python
import time
import serial


def main():
    port = "COM5"  # Thay bằng cổng USB Arduino.

    with serial.Serial(
        port=port,
        baudrate=9600,
        timeout=1,
        write_timeout=1,
    ) as connection:
        # Uno thường reset khi mở cổng USB.
        time.sleep(2)
        connection.reset_input_buffer()

        print("Nhap F/B/L/R/S. Nhap Q de thoat.")

        while True:
            command = input("Lenh: ").strip().upper()

            if command == "Q":
                break

            if command not in ("F", "B", "L", "R", "S"):
                print("Lenh khong hop le.")
                continue

            connection.write(command.encode("ascii"))
            response = connection.readline().decode(
                "ascii", errors="replace"
            ).strip()

            if response == f"ACK:{command}":
                print("Arduino da nhan:", command)
            else:
                print("Chua co ACK dung:", repr(response))


if __name__ == "__main__":
    main()
```

Chạy bằng môi trường đã cài.

```powershell
.\.venv\Scripts\python.exe test_usb.py
```

Kết quả cần đạt.

```text
Lenh: F
Arduino da nhan: F
Lenh: S
Arduino da nhan: S
```

`encode()` tạo byte ASCII. `decode()` đổi byte phản hồi thành chuỗi. `readline()` đợi xuống dòng hoặc timeout. Phép thử dùng `input()` để học giao tiếp từng lệnh. Phần điều khiển motor bên dưới dùng vòng lặp gửi lặp để đáp ứng watchdog. Tham khảo [pySerial introduction](https://pyserial.readthedocs.io/en/stable/shortintro.html).

## 6. Đấu HC-05 và ghép nối Bluetooth

### 6.1. Xác định dạng HC-05

Hướng dẫn đấu VCC 5 V áp dụng cho breakout HC-05 có bộ ổn áp và cho phép đầu vào 5 V. Module trần hoặc carrier khác cần theo thông số riêng. Điện áp cấp VCC và mức logic RXD là hai thông số cần kiểm tra riêng.

### 6.2. Bảng nối UART

| HC-05 | Arduino Uno R3 | Mục đích |
|---|---|---|
| VCC | 5 V nếu đúng breakout cho phép | Nguồn module |
| GND | GND | Mass chung |
| TXD | D2 | Arduino nhận dữ liệu |
| RXD | D3 qua chia áp | Arduino gửi dữ liệu |
| KEY/EN | Để chế độ truyền dữ liệu theo module | Cấu hình tùy carrier |
| STATE | Có thể để trống | Firmware hiện tại dùng timeout |

Trong code `SoftwareSerial bluetooth(2, 3)`, đối số đầu là RX của Arduino, đối số sau là TX. TX của thiết bị này nối RX của thiết bị kia. Sơ đồ D2/D3 và chia áp tham khảo [NIMH HC-05](https://monkeylogic.nimh.nih.gov/docs_BluetoothRewardTrigger_HC05.html).

### 6.3. Mạch chia áp D3 → RXD

| Đầu linh kiện | Nối tới |
|---|---|
| Đầu thứ nhất R1 = 1 kΩ | Arduino D3 |
| Đầu thứ hai R1 | Nút tín hiệu nối RXD HC-05 |
| Đầu thứ nhất R2 = 2 kΩ | Cùng nút RXD phía trên |
| Đầu thứ hai R2 | GND |

Điện áp tại RXD xấp xỉ `5 × 2 / (1 + 2) = 3.33 V` khi D3 ở mức cao. HC-05 TXD thường nối trực tiếp sang D2 theo sơ đồ tham chiếu. Kiểm tra module thực tế trước khi cấp nguồn. Tham khảo [NIMH HC-05](https://monkeylogic.nimh.nih.gov/docs_BluetoothRewardTrigger_HC05.html).

### 6.4. Ghép đôi trên Windows

1. Cấp nguồn đúng cho HC-05, để module ở chế độ dữ liệu.
2. Mở cài đặt Bluetooth của Windows và thêm thiết bị.
3. Chọn HC-05 hoặc tên module đã được cấu hình.
4. Nếu được hỏi PIN, dùng PIN của module. Module phổ biến thường dùng 1234 hoặc 0000, nhưng thiết bị của bạn có thể đã đổi.
5. Tìm cổng Serial Bluetooth được Windows tạo. Vị trí giao diện tùy bản Windows, có thể xem Device Manager hoặc phần cổng COM Bluetooth.
6. Nếu có hai cổng, xác định cổng outgoing đến dịch vụ SPP của HC-05 và kiểm tra bằng ACK.

Trạng thái đã pair chưa chứng minh ứng dụng đã mở đường truyền Serial. Kết nối dữ liệu được kiểm tra bằng sketch echo và phản hồi ACK ở bước sau.

Baud UART data được đặt thành 9600 trong tài liệu. Nếu module đã được cấu hình baud khác, đổi cấu hình module hoặc code cho khớp. Lệnh AT phụ thuộc firmware HC-05, nên cần dùng tài liệu đúng module trước khi thay đổi.

## 7. Kiểm tra giao tiếp Bluetooth

Tạo sketch `bluetooth_echo` và nạp qua USB.

```cpp
#include <SoftwareSerial.h>

SoftwareSerial bluetooth(2, 3);  // RX, TX cua Arduino

void setup() {
  Serial.begin(9600);
  bluetooth.begin(9600);
}

void loop() {
  if (bluetooth.available() > 0) {
    char command = bluetooth.read();

    if (command == 'F' || command == 'B' ||
        command == 'L' || command == 'R' || command == 'S') {
      bluetooth.print("ACK:");
      bluetooth.println(command);

      Serial.print("BT received: ");
      Serial.println(command);
    }
  }
}
```

Copy `test_usb.py` thành `test_bluetooth.py`, chỉ đổi `port` sang cổng Bluetooth, ví dụ COM8. Thử F/B/L/R/S và xác nhận từng ACK. Cáp USB có thể tiếp tục cấp nguồn cho Uno khi kiểm tra Bluetooth.

SoftwareSerial cho phép tạo UART trên chân số của Uno R3. Khi mở rộng chương trình, tránh tác vụ chặn lâu và kiểm tra lại độ ổn định truyền dữ liệu. Tham khảo [Arduino SoftwareSerial](https://docs.arduino.cc/learn/built-in-libraries/software-serial).

## 8. Đấu L298N và bốn motor

### 8.1. Chia nhóm motor

| Nhóm | Motor |
|---|---|
| Trái | Bánh trước trái và sau trái |
| Phải | Bánh trước phải và sau phải |

Hai motor cùng nhóm mắc song song vào một cặp OUT. Kiểm tra cực tính riêng từng motor vì lắp đối xứng trên khung có thể cần đảo dây để cùng tạo chiều tiến.

### 8.2. Bảng chân cố định cho firmware

| Chân module | Arduino / thiết bị | Chức năng |
|---|---|---|
| ENA | D5 | PWM nhóm trái |
| IN1 | D7 | Chiều nhóm trái |
| IN2 | D8 | Chiều nhóm trái |
| ENB | D6 | PWM nhóm phải |
| IN3 | D9 | Chiều nhóm phải |
| IN4 | D10 | Chiều nhóm phải |
| OUT1, OUT2 | Hai motor trái mắc song song | Công suất nhóm trái |
| OUT3, OUT4 | Hai motor phải mắc song song | Công suất nhóm phải |
| VS hoặc cọc ghi +12V | Cực dương nguồn motor phù hợp | Nguồn công suất |
| GND | Cực âm nguồn motor và GND Arduino | Mass chung |

Tên cọc +12V trên một số board biểu thị đường nguồn motor. Điện áp sử dụng cần theo motor và module thực tế.

### 8.3. Phân biệt ba jumper

| Jumper | Cách sử dụng trong hướng dẫn |
|---|---|
| ENA | Tháo để D5 điều khiển PWM |
| ENB | Tháo để D6 điều khiển PWM |
| 5V-EN / regulator | Xác định theo tài liệu board để chọn nguồn logic |

Với board phổ biến có jumper 5V-EN cho ổn áp tích hợp, phương án nguồn logic ngoài thường là tháo jumper này rồi cấp 5 V ổn định vào chân logic 5V. Xác minh đúng sơ đồ board trước khi làm. Khi jumper còn nối và chân 5V đang là đầu ra ổn áp, việc ghép thêm một nguồn 5V khác có thể nối hai đầu ra nguồn với nhau.

Arduino được cấp bằng USB trong giai đoạn thử. Nguồn motor nối vào VS. Dòng motor đi qua driver. Tham khảo sơ đồ và jumper theo [SunFounder L298N](https://docs.sunfounder.com/projects/sf-components/en/latest/component_l298n_module.html).

### 8.4. Ý nghĩa dừng

Firmware sau đặt ENA và ENB về 0 khi S hoặc timeout. Theo bảng điều khiển L298, đây là chế độ thả trôi, bánh giảm tốc theo quán tính. Phanh điện dùng một cấu hình khác và có yêu cầu dòng, nên cần đo riêng nếu sau này muốn bổ sung. Tham khảo [datasheet L298, bảng điều khiển motor](https://www.st.com/resource/en/datasheet/l298.pdf).

Rẽ trái ở đây là ngắt lực kéo nhóm trái và cho nhóm phải chạy tiến. Đầu xe đổi hướng về trái. Bánh bên trong có thể lăn theo quán tính hoặc bị mặt sàn kéo. Kiểm tra bán kính rẽ thực tế khi hạ xe xuống sàn.

## 9. Firmware điều khiển xe hoàn chỉnh

Tạo sketch `car_controller/car_controller.ino`. Nạp sketch này thay cho echo khi bắt đầu kiểm tra motor.

Hai lựa chọn đầu file quyết định cách thử.

| Hằng số | Giá trị | Mục đích |
|---|---|---|
| USE_BLUETOOTH | false | Nhận lệnh từ USB Serial |
| USE_BLUETOOTH | true | Nhận lệnh từ HC-05 trên D2/D3 |
| RUN_MOTORS | false | Chạy logic, ACK, giữ ngõ ra motor tắt |
| RUN_MOTORS | true | Cho phép điều khiển motor đã đấu đúng |

Bắt đầu với RUN_MOTORS=false. Khi đã kiểm tra ACK và dây, sửa thành true rồi nạp lại. Mỗi lần thay hằng số đều cần nạp firmware.

```cpp
#include <SoftwareSerial.h>

const bool USE_BLUETOOTH = false;
const bool RUN_MOTORS = false;

const byte ENA = 5;
const byte ENB = 6;
const byte IN1 = 7;
const byte IN2 = 8;
const byte IN3 = 9;
const byte IN4 = 10;

const int DRIVE_PWM = 120;
const int TURN_PWM = 110;
const unsigned long COMMAND_TIMEOUT_MS = 500;
const unsigned long CHANGE_PAUSE_MS = 120;

SoftwareSerial bluetooth(2, 3);

char requestedCommand = 'S';
char activeCommand = 'S';
bool waitingToStart = false;
unsigned long changedAtMs = 0;
unsigned long lastValidCommandMs = 0;

Stream& commandPort() {
  if (USE_BLUETOOTH) {
    return bluetooth;
  }
  return Serial;
}

bool validCommand(char command) {
  return command == 'F' || command == 'B' ||
         command == 'L' || command == 'R' || command == 'S';
}

void stopOutputs() {
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, LOW);
  activeCommand = 'S';
}

void stopCar() {
  stopOutputs();
  requestedCommand = 'S';
  waitingToStart = false;
}

void driveSide(byte enablePin, byte pinA, byte pinB,
               int direction, int pwm) {
  analogWrite(enablePin, 0);

  if (direction == 0) {
    digitalWrite(pinA, LOW);
    digitalWrite(pinB, LOW);
    return;
  }

  digitalWrite(pinA, direction > 0 ? HIGH : LOW);
  digitalWrite(pinB, direction > 0 ? LOW : HIGH);
  analogWrite(enablePin, pwm);
}

void applyCommand(char command) {
  if (!RUN_MOTORS) {
    stopOutputs();
    return;
  }

  switch (command) {
    case 'F':
      driveSide(ENA, IN1, IN2, 1, DRIVE_PWM);
      driveSide(ENB, IN3, IN4, 1, DRIVE_PWM);
      break;
    case 'B':
      driveSide(ENA, IN1, IN2, -1, DRIVE_PWM);
      driveSide(ENB, IN3, IN4, -1, DRIVE_PWM);
      break;
    case 'L':
      driveSide(ENA, IN1, IN2, 0, 0);
      driveSide(ENB, IN3, IN4, 1, TURN_PWM);
      break;
    case 'R':
      driveSide(ENA, IN1, IN2, 1, TURN_PWM);
      driveSide(ENB, IN3, IN4, 0, 0);
      break;
    default:
      stopOutputs();
      return;
  }

  activeCommand = command;
}

void acceptCommand(char command, unsigned long now) {
  if (command == '\r' || command == '\n') {
    return;
  }

  if (!validCommand(command)) {
    stopCar();
    commandPort().println("ERR");
    return;
  }

  lastValidCommandMs = now;

  if (command == 'S') {
    stopCar();
  } else if (command != requestedCommand) {
    stopOutputs();
    requestedCommand = command;
    changedAtMs = now;
    waitingToStart = true;
  }

  commandPort().print("ACK:");
  commandPort().println(command);
}

void updateMotors(unsigned long now) {
  if (now - lastValidCommandMs >= COMMAND_TIMEOUT_MS) {
    stopCar();
    return;
  }

  if (waitingToStart && now - changedAtMs >= CHANGE_PAUSE_MS) {
    waitingToStart = false;
    applyCommand(requestedCommand);
  }
}

void setup() {
  pinMode(ENA, OUTPUT);
  pinMode(ENB, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  stopCar();

  Serial.begin(9600);
  if (USE_BLUETOOTH) {
    bluetooth.begin(9600);
  }
}

void loop() {
  Stream& port = commandPort();

  while (port.available() > 0) {
    char command = port.read();
    acceptCommand(command, millis());
  }

  updateMotors(millis());
}
```

## 10. Giải thích firmware

### 10.1. Ba trạng thái cần phân biệt

| Biến | Ý nghĩa |
|---|---|
| requestedCommand | Lệnh hợp lệ mới nhất từ Python |
| activeCommand | Lệnh đang được áp dụng ra motor |
| waitingToStart | Đang ngắt lực kéo chờ đổi chuyển động |

ACK được gửi sau khi nhận hợp lệ. Trong khoảng chờ 120 ms hoặc khi RUN_MOTORS=false, ACK vẫn phản hồi nhưng motor đang tắt. Biến activeCommand phục vụ theo dõi trong code, phiên bản giao thức này chưa gửi nó về laptop.

### 10.2. Khi giữ F

Lần đầu nhận F, Arduino tắt ngõ ra và bắt đầu đợi. Các heartbeat F tiếp theo cập nhật thời điểm nhận nhưng giữ nguyên thời điểm bắt đầu chờ. Sau 120 ms, motor nhận F. Những lần F sau duy trì watchdog mà không làm xe khởi động lại chu trình chờ.

### 10.3. Khi đổi F sang B

Arduino tắt cả hai nhóm, đổi requestedCommand thành B và đợi 120 ms. Sau đó mới áp dụng B nếu vẫn đang nhận lệnh hợp lệ. Thời gian chờ áp dụng cho mọi lần đổi sang một lệnh chạy khác, bao gồm S → F, L → R. Có thể hiệu chỉnh thời gian theo motor và quán tính xe.

### 10.4. Khi nhận S hoặc mất lệnh

S tắt ngõ ra ngay khi được đọc. Nếu 500 ms không nhận được ký tự hợp lệ, Arduino tự tắt. Khi Bluetooth mất liên kết hoặc Python bị dừng, Arduino vẫn chạy vòng loop để thực hiện timeout.

`millis()` tính mili giây từ khi Arduino khởi động. Phép trừ số nguyên không dấu trong code hỗ trợ tình huống bộ đếm quay vòng. Firmware dùng thời gian không chặn thay cho delay trong quá trình vận hành.

### 10.5. PWM

DRIVE_PWM=120 và TURN_PWM=110 là mức thử ban đầu trên thang 0–255. Có motor cần PWM cao hơn để thắng ma sát. Tăng từng bước sau khi kiểm tra nguồn và dòng, đồng thời ghi lại giá trị. Hai nhóm có thể chạy lệch do sai khác motor và ma sát. Điều khiển tốc độ chính xác cần phản hồi như encoder.

### 10.6. Dữ liệu lỗi và giới hạn giao thức

CR/LF được bỏ qua để dùng được Serial Monitor. Ký tự khác bảng sẽ đưa xe về S. ACK phản ánh từng ký tự được chấp nhận. Giao thức một ký tự chưa có số thứ tự, timestamp hoặc checksum cấp ứng dụng. Nếu cần phát hiện gói cũ do đệm trễ, có thể mở rộng giao thức sau khi bản cơ bản ổn định.

## 11. Bộ gửi lệnh Python

Tạo `src/serial_controller.py`, cùng thư mục với các module phần mềm. Tạo `src/__init__.py` rỗng nếu chưa có.

```python
import time
import serial


class SerialController:
    def __init__(self, port, baudrate=9600, send_interval=0.10):
        self.connection = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=0,
            write_timeout=0.20,
        )
        self.send_interval = send_interval
        self.last_sent_command = None
        self.last_sent_time = None

        try:
            # Cho Uno khoi dong khi mo USB; cung dung duoc khi thu BT.
            time.sleep(2)
            self.connection.reset_input_buffer()
            self.send("S", force=True)
        except BaseException:
            self.connection.close()
            raise

    def send(self, command, force=False):
        if command not in ("F", "B", "L", "R", "S"):
            raise ValueError(f"Lenh khong hop le: {command!r}")

        now = time.monotonic()
        command_changed = command != self.last_sent_command
        interval_elapsed = (
            self.last_sent_time is None
            or now - self.last_sent_time >= self.send_interval
        )

        if force or command_changed or interval_elapsed:
            written = self.connection.write(command.encode("ascii"))
            if written != 1:
                raise serial.SerialException("Khong gui du 1 byte lenh")
            self.last_sent_command = command
            self.last_sent_time = now

    def read_feedback(self):
        data = self.connection.read_all()
        return data.decode("ascii", errors="replace")

    def close(self):
        if self.connection.is_open:
            try:
                self.send("S", force=True)
            finally:
                self.connection.close()
```

### 11.1. Vì sao dùng class?

Đối tượng nhớ cổng đang mở, lệnh trước và thời điểm gửi trước. Tạo một đối tượng trước vòng lặp. Mỗi vòng gọi send với lệnh hiện tại. Tránh mở/đóng cổng theo từng khung hình.

### 11.2. Hàm send hoạt động thế nào?

- Lệnh thay đổi thì gửi ngay.
- Lệnh giữ nguyên được gửi lại sau khoảng 100 ms.
- force=True dùng để gửi S khi khởi động hoặc đóng.
- Thời điểm gửi được cập nhật sau khi write thành công.

timeout=0 để đọc phản hồi không chặn webcam. write_timeout giới hạn thời gian chờ ghi. Lỗi kết nối được truyền ra ngoài để vòng điều khiển kết thúc và chạy khối giải phóng tài nguyên. Tham khảo [pySerial API](https://pyserial.readthedocs.io/en/latest/pyserial_api.html).

### 11.3. Phản hồi có thể bị chia nhỏ

read_all có thể trả một phần như `ACK:` rồi lần sau mới có `F\r\n`. Code bàn phím dưới đây in các mảnh liên tiếp để theo dõi. Một giao diện cần phân tích từng dòng phải giữ bộ đệm chuỗi và tách khi đủ ký tự xuống dòng.

Phiên bản này dùng ACK để quan sát. Watchdog Arduino giám sát chiều Python → xe. Muốn phát hiện mất riêng chiều phản hồi cần bổ sung quản lý ACK ở Python.

## 12. Kiểm tra motor bằng bàn phím

### 12.1. Tạo `test_keyboard.py`

Chương trình này dùng msvcrt có sẵn trên Windows. Nhấn một phím để chọn lệnh, chương trình tiếp tục gửi heartbeat cho lệnh đó. Q hoặc Esc thoát, phím Space chọn dừng.

```python
import msvcrt
import time
import serial

from src.serial_controller import SerialController


def main():
    # COM USB neu USE_BLUETOOTH=false, COM BT neu true.
    controller = SerialController(port="COM5")
    command = "S"

    print("F: tien | B: lui | L: trai | R: phai")
    print("S/Space: dung | Q/Esc: thoat")
    print("Lenh da chon duoc duy tri den khi bam phim khac.")

    try:
        while True:
            if msvcrt.kbhit():
                key = msvcrt.getwch().upper()

                if key in ("Q", "\x1b"):
                    break

                if key == " ":
                    command = "S"
                elif key in ("F", "B", "L", "R", "S"):
                    command = key

            controller.send(command)
            feedback = controller.read_feedback()
            if feedback:
                print(feedback, end="", flush=True)

            time.sleep(0.01)

    except (serial.SerialException, OSError) as error:
        print("Loi ket noi:", error)

    finally:
        try:
            controller.close()
        except (serial.SerialException, OSError) as error:
            print("Khong gui duoc S khi dong:", error)
            print("Arduino se dung theo watchdog neu mat lenh.")


if __name__ == "__main__":
    main()
```

```powershell
.\.venv\Scripts\python.exe test_keyboard.py
```

Chạy file từ thư mục gốc repo để import được src. Đóng Serial Monitor nếu dùng cùng cổng USB.

### 12.2. Trình tự thử

1. Firmware RUN_MOTORS=false, chọn đúng đường truyền. Thử ACK cho tất cả lệnh.
2. Tắt nguồn motor, kiểm tra dây và kê khung xe.
3. Nạp lại với RUN_MOTORS=true.
4. Cấp nguồn logic và nguồn motor. Chạy chương trình, trạng thái ban đầu là S.
5. Nhấn F rất ngắn rồi S. Kiểm tra cả bốn bánh tạo chiều tiến.
6. Nếu một bánh ngược chiều, ngắt nguồn rồi đổi hai dây của đúng motor đó.
7. Thử B rồi S.
8. Thử L và R rồi S, kiểm tra đúng nhóm được cấp lực kéo.
9. Để lệnh F đang hoạt động và dừng tiến trình Python. Kiểm tra ngõ ra tắt sau timeout, đo thêm thời gian bánh dừng cơ học.
10. Lặp phép thử qua Bluetooth trước khi hạ xe xuống sàn.

Phím chọn lệnh duy trì chuyển động, nên thử trên bàn bằng các lần nhấn F → S ngắn. Timeout bảo vệ trường hợp mất gửi heartbeat, còn khi chương trình vẫn đang chạy và giữ F thì watchdog tiếp tục được gia hạn.

### 12.3. Nếu motor chỉ rung hoặc không chạy

Xác minh RUN_MOTORS, jumper ENA/ENB, nguồn motor, nguồn logic và GND chung trước. Sau đó kiểm tra cực tính và PWM. Mức PWM quá thấp có thể thiếu lực khởi động. Nguồn yếu, sụt áp driver hoặc tải quá lớn cũng có thể gây hiện tượng tương tự.

## 13. Ghép vào chương trình webcam

### 13.1. Dữ liệu từ phần nhận diện

Các hàm đã học trả về.

```python
pattern, raw_command, description = get_gesture(frame, result)
```

raw_command thuộc F/B/L/R/S, S được chọn khi mất tay hoặc mẫu chưa rõ. Các hàm get_finger_state và get_thumb_state phải giữ nguyên kiểu trả về 0/1/None nếu đang dùng get_hand_pattern theo hướng dẫn trước.

### 13.2. Chọn chế độ thử

| Chế độ | Python | Firmware | Mục đích |
|---|---|---|---|
| Mô phỏng | SEND_TO_CAR=false | Tùy | Quan sát mẫu ngón và lệnh |
| Giao tiếp | SEND_TO_CAR=true | RUN_MOTORS=false | Nhận ACK theo cử chỉ |
| Thử bánh trên bàn | SEND_TO_CAR=true | RUN_MOTORS=true | Kiểm tra phản ứng cơ bản |
| Chạy trên sàn | Có lọc và kiểm thử | RUN_MOTORS=true | Thực nghiệm đầy đủ |

Đoạn tích hợp bên dưới tiếp tục dùng lệnh thô theo lựa chọn làm bộ lọc sau. Các chuyển thế tay có thể tạo ra lệnh ngoài ý muốn, nên giai đoạn đó phù hợp để quan sát hoặc thử khi bánh đã kê rời mặt sàn.

### 13.3. Mẫu main tích hợp

Bổ sung import và hằng số ở đầu file main.py. Các hàm nhận diện và vẽ bạn đã viết vẫn cần có trong file hoặc được import từ module tương ứng.

```python
# Dat o dau main.py, cung cac import da co.
import time
import cv2
from src.serial_controller import SerialController

SEND_TO_CAR = False
CAR_PORT = "COM8"
```

Thay hàm main bằng mẫu dưới đây sau khi đối chiếu tên hàm đang có trong dự án. create_detector phải báo FileNotFoundError khi thiếu mô hình. Nếu bạn đổi tên các hàm thì sửa đúng tên trong mẫu.

```python
def main():
    cam = cv2.VideoCapture(0)
    controller = None
    window_name = "Hand Gesture Controller"

    if not cam.isOpened():
        cam.release()
        raise RuntimeError("Khong mo duoc camera")

    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    try:
        if SEND_TO_CAR:
            controller = SerialController(port=CAR_PORT)

        with create_detector() as detector:
            start_time = time.monotonic()
            previous_timestamp_ms = -1
            previous_frame_time = None

            while True:
                ok, frame = cam.read()
                if not ok:
                    print("Khong doc duoc camera")
                    break

                frame = cv2.flip(frame, 1)
                current_time = time.monotonic()
                timestamp_ms = max(
                    int((current_time - start_time) * 1000),
                    previous_timestamp_ms + 1,
                )
                previous_timestamp_ms = timestamp_ms

                result = hand_detector(frame, detector, timestamp_ms)
                pattern, raw_command, description = get_gesture(
                    frame, result
                )

                # Sau nay thay bang lenh da qua bo loc.
                command_to_send = raw_command

                if controller is not None:
                    controller.send(command_to_send)
                    feedback = controller.read_feedback()
                    if feedback:
                        print(feedback, end="", flush=True)

                draw_bbox(frame, result)
                draw_hand(frame, result)
                show_gesture(frame, pattern, raw_command, description)

                now = time.monotonic()
                fps = 0.0
                if previous_frame_time is not None:
                    elapsed = now - previous_frame_time
                    if elapsed > 0:
                        fps = 1.0 / elapsed
                previous_frame_time = now

                mode = "CAR LINK" if controller is not None else "SIMULATION"
                cv2.putText(
                    frame, f"FPS: {fps:.1f} | {mode}", (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2,
                )
                cv2.putText(
                    frame, f"Output: {command_to_send}", (20, 420),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2,
                )
                cv2.imshow(window_name, frame)

                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), ord("Q"), 27):
                    break
                if cv2.getWindowProperty(
                    window_name, cv2.WND_PROP_VISIBLE
                ) < 1:
                    break

    finally:
        try:
            if controller is not None:
                controller.close()
        finally:
            cam.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
```

### 13.4. Vì sao đọc phản hồi không chờ từng ACK?

Vòng webcam phải tiếp tục nhận ảnh. read_feedback đọc dữ liệu hiện có với timeout=0. Đợi readline timeout một giây trong từng khung sẽ làm ảnh giật và ảnh hưởng heartbeat. Phép thử echo ban đầu dùng readline để dễ học, phần tích hợp dùng đọc không chặn.

### 13.5. Nếu xử lý ảnh chậm

send chỉ được gọi khi vòng xử lý đi tới nó. Khi MediaPipe, camera hoặc tác vụ khác bị chặn quá lâu, heartbeat cũng ngừng và Arduino timeout. Hành vi này đưa ngõ ra motor về dừng. Nếu cần giao diện mượt hơn, đo từng bước trước khi chuyển sang kiến trúc luồng. Một luồng gửi riêng cần kiểm tra độ mới của kết quả webcam để tránh tiếp tục gửi lệnh cũ khi nhận diện đã treo.

## 14. Bộ lọc thời gian làm sau

Bộ lọc xác nhận cử chỉ và watchdog xử lý hai vấn đề riêng.

| Cơ chế | Vị trí | Công việc |
|---|---|---|
| Nhận diện | Python | Chuyển điểm mốc thành mẫu và lệnh thô |
| Lọc thời gian | Python | Chấp nhận lệnh khi giữ mẫu ổn định |
| Heartbeat | Python | Gửi lặp lệnh hiện tại |
| Watchdog | Arduino | Ngắt lực kéo khi mất lệnh |
| Tạm ngắt khi đổi chuyển động | Arduino | Cho motor có khoảng nghỉ trước áp dụng lệnh chạy mới |

Khi muốn làm bộ lọc, thay vị trí command_to_send trong mẫu tích hợp.

```python
# Vi du vi tri ghep sau khi da viet va kiem tra CommandFilter.
# command_to_send = command_filter.update(
#     raw_command, time.monotonic()
# )
```

Dự kiến bắt đầu bằng thời gian xác nhận 250 ms. S do mất tay, nắm tay hoặc ngón chưa rõ đi thẳng về dừng. Tạo đối tượng lọc một lần ngoài vòng lặp để giữ được lịch sử. Những nhận diện sai ổn định cần sửa ngưỡng hoặc dữ liệu đặc trưng, vì bộ lọc cũng có thể xác nhận một cử chỉ bị nhận sai kéo dài.

## 15. Quy trình kiểm thử và ghi nhận kết quả

### 15.1. Kiểm tra giao tiếp

| Mã | Thao tác | Kỳ vọng |
|---|---|---|
| COM-01 | USB, gửi lần lượt 5 ký tự | ACK trùng ký tự gửi |
| COM-02 | HC-05, thử cùng 5 ký tự | ACK đúng qua cổng Bluetooth |
| COM-03 | Mở sai COM | Có lỗi rõ, sửa cấu hình |
| COM-04 | Đóng/mở chương trình | Khởi động với S |
| COM-05 | Gửi ký tự ngoài bảng bằng công cụ Serial | ERR và đầu ra motor tắt |

### 15.2. Kiểm tra motor trên giá kê

| Mã | Thao tác | Kỳ vọng |
|---|---|---|
| MOT-01 | RUN_MOTORS=false, chọn F | Có ACK, ngõ ra motor giữ tắt |
| MOT-02 | RUN_MOTORS=true, chọn F | Cả hai nhóm tạo chiều tiến |
| MOT-03 | Chọn B | Cả hai nhóm tạo chiều lùi |
| MOT-04 | Chọn L | Nhóm trái ngắt lực kéo, nhóm phải tiến |
| MOT-05 | Chọn R | Nhóm phải ngắt lực kéo, nhóm trái tiến |
| MOT-06 | Chọn S | Hai enable về 0 |
| MOT-07 | Đổi F sang B | Có khoảng ngắt trước khi đảo chuyển động |
| MOT-08 | Giữ F bằng heartbeat hơn 5 giây | Không reset thời gian chờ trên mỗi heartbeat |
| MOT-09 | Ngắt gửi heartbeat | Timeout ngắt lực kéo |

### 15.3. Kiểm tra nhận diện ghép truyền lệnh

| Mã | Thao tác | Kỳ vọng |
|---|---|---|
| CV-01 | Giữ từng mẫu hợp lệ | Mẫu, lệnh Python và ACK nhất quán |
| CV-02 | Nắm tay | S được gửi ngay khi nhận diện được |
| CV-03 | Rút tay | S được gửi ở khung không thấy tay |
| CV-04 | Đổi 3 ↔ 4 ngón | Đánh giá ngón út và chuyển F/B |
| CV-05 | Che tay hoặc đưa sát mép | Đánh giá nhận diện chưa rõ, đối chiếu lệnh S |
| CV-06 | Đóng cửa sổ | Cố gắng gửi S rồi giải phóng thiết bị |
| CV-07 | Ngắt tiến trình đột ngột | Arduino vẫn timeout khi thiếu heartbeat |

Trường hợp ngắt tiến trình hoặc mất kết nối có thể làm lệnh S cuối không tới nơi. Watchdog vẫn hoạt động nếu Arduino còn nguồn và firmware đang chạy. Khi Arduino khởi động lại, setup đặt ngõ ra về tắt.

### 15.4. Bảng ghi thực nghiệm

| Ngày thử | Kết nối | PWM | Cử chỉ/lệnh | Lệnh nhận được | Thời gian phản ứng | Kết quả/lỗi |
|---|---|---:|---|---|---|---|
| Điền thực tế | USB/BT | Điền | F/B/L/R/S | Điền | Điền | Điền |

Đo riêng độ trễ nhận diện, độ trễ đến ACK và thời gian bánh dừng. Có thể dùng video quay cả tay và xe để đối chiếu. ACK chưa đo được độ trễ cơ học.

## 16. Xử lý lỗi

| Hiện tượng | Kiểm tra và cách xử lý |
|---|---|
| No module named serial | Cài pyserial bằng đúng Python trong .venv |
| Import nhầm serial | Kiểm tra file serial.py trong repo và đường dẫn import |
| Could not open port / Access denied | Đóng Serial Monitor, tiến trình Python cũ và ứng dụng đang giữ cùng COM |
| Không thấy Arduino COM | Kiểm tra cáp truyền dữ liệu, USB, driver đúng chip USB-to-serial của board |
| Pair HC-05 nhưng chưa có ACK | Kiểm tra cổng outgoing SPP, nguồn, baud data, TX/RX và chia áp |
| Ký tự rác | Kiểm tra baud hai đầu, GND và nhiễu nguồn |
| Có ACK nhưng bánh đứng | Kiểm tra RUN_MOTORS, VS, nguồn logic, ENA/ENB, PWM và dây OUT |
| Chạy khoảng nửa giây rồi dừng | Python mới gửi một lần hoặc vòng xử lý bị chặn, kiểm tra heartbeat |
| Nhấn giữ lệnh mà motor không khởi động | Kiểm tra thời gian chờ có bị reset trên từng heartbeat trong code đã sửa hay không |
| Một bánh quay ngược | Ngắt nguồn và đổi hai dây motor đó |
| Cả nhóm trái/phải bị đảo | Kiểm tra OUT theo bảng và cực tính từng motor |
| Arduino reset khi motor chạy | Đo nguồn logic và motor, kiểm tra dòng khởi động, dây nguồn, GND và nhiễu |
| L298N nóng nhanh | Ngắt nguồn, kiểm tra tải, dòng motor, chập dây và tản nhiệt |
| Webcam bị giật khi kết nối | Kiểm tra readline hoặc sleep dài trong vòng webcam, đo thời gian xử lý |
| Đóng Python nhưng xe còn lăn | Kiểm tra enable đã tắt chưa và quán tính, đo riêng timeout với dừng cơ học |
| Xòe tay mà lệnh sai | Xem mẫu năm ngón và góc/ratio, kiểm tra nhận diện trước đường truyền |
| Giơ 3 ngón nhưng ra F | Kiểm tra riêng ngón út, các ngưỡng và góc nhìn |
| Lỗi putText fontFace | Kiểm tra thứ tự tham số, fontFace phải là hằng kiểu chữ phù hợp |

Khi báo lỗi, lưu traceback, cổng COM, trạng thái USE_BLUETOOTH/RUN_MOTORS, nguồn đang dùng và kết quả phép thử gần nhất đã chạy được.

## 17. Cấu trúc repo và quản lý phiên bản

Cấu trúc gợi ý sau khi triển khai các bước trong tài liệu.

```text
vh-hand-gesture-control/
├── main.py
├── test_usb.py
├── test_bluetooth.py
├── test_keyboard.py
├── requirements.txt
├── README.md
├── .gitignore
├── models/
│   └── hand_landmarker.task
├── src/
│   ├── __init__.py
│   ├── serial_controller.py
│   ├── hand_detector.py
│   └── gesture_recognizer.py
├── docs/
│   └── hardware-guide.md
└── arduino/
    ├── usb_echo/
    │   └── usb_echo.ino
    ├── bluetooth_echo/
    │   └── bluetooth_echo.ino
    └── car_controller/
        └── car_controller.ino
```

Bạn có thể để các hàm nhận diện trong main.py trong lúc học, rồi tách dần sang src sau khi kiểm thử. Nếu có repo Arduino riêng, đặt các sketch trong repo đó và liên kết từ README của repo Python.

Bổ sung pyserial vào requirements.txt đang có. Môi trường hiện dùng MediaPipe có thể cài opencv-contrib-python cung cấp cv2. Kiểm tra gói đang cài trước khi ghi lại phiên bản để tránh để nhiều gói OpenCV cùng cung cấp cv2 trong một môi trường.

```powershell
.\.venv\Scripts\python.exe -m pip show mediapipe opencv-python opencv-contrib-python pyserial
.\.venv\Scripts\python.exe -m pip check
```

Trong .gitignore, thêm .venv/, __pycache__/ và *.pyc. Đóng các cửa sổ COM khi nạp lại firmware. Sau mỗi giai đoạn chạy được, commit phần đã kiểm tra cùng ghi chú kết quả.

Các tên commit có thể dùng.

```text
feat: verify USB serial command exchange
feat: add HC-05 Bluetooth command transport
feat: add motor control with command timeout
feat: integrate gesture commands with serial controller
```

## 18. Thuật ngữ và nguồn tham khảo

### 18.1. Thuật ngữ

| Thuật ngữ | Ý nghĩa trong dự án |
|---|---|
| COM | Tên cổng Serial trên Windows |
| UART | Giao tiếp nối tiếp qua TX/RX |
| SPP | Dịch vụ Bluetooth Classic mô phỏng đường truyền Serial |
| Baud rate | Tốc độ ký hiệu truyền, cần cấu hình phù hợp hai đầu UART |
| ASCII | Mã ký tự, F/B/L/R/S mỗi ký tự chiếm một byte |
| ACK | Dòng phản hồi xác nhận đã nhận ký tự |
| PWM | Chuỗi xung điều khiển công suất trung bình tới motor |
| Heartbeat | Gửi nhắc lại lệnh theo chu kỳ |
| Watchdog lệnh | Dừng ngõ ra khi quá lâu không nhận lệnh hợp lệ |
| Timeout đọc Python | Thời gian tối đa chờ dữ liệu đọc |
| Lọc cử chỉ | Xác nhận kết quả nhận diện qua nhiều khung/thời gian |
| Thả trôi | Ngắt lực kéo, bánh có thể tiếp tục lăn theo quán tính |

### 18.2. Nguồn chính

- [pySerial introduction](https://pyserial.readthedocs.io/en/stable/shortintro.html)
- [pySerial API](https://pyserial.readthedocs.io/en/latest/pyserial_api.html)
- [Arduino Serial.begin](https://docs.arduino.cc/language-reference/en/functions/communication/serial/begin/)
- [Arduino Serial.available](https://docs.arduino.cc/language-reference/en/functions/communication/serial/available/)
- [Arduino Serial.read](https://docs.arduino.cc/language-reference/en/functions/communication/serial/read/)
- [Arduino SoftwareSerial](https://docs.arduino.cc/learn/built-in-libraries/software-serial)
- [HC-05, chia áp và Uno D2/D3 — NIMH MonkeyLogic](https://monkeylogic.nimh.nih.gov/docs_BluetoothRewardTrigger_HC05.html)
- [Module L298N và jumper — SunFounder](https://docs.sunfounder.com/projects/sf-components/en/latest/component_l298n_module.html)
- [L298 datasheet — STMicroelectronics](https://www.st.com/resource/en/datasheet/l298.pdf)

### 18.3. Phạm vi xác minh

Các hướng dẫn API và đặc tính chính được đối chiếu tài liệu tham khảo. Các đoạn Python được kiểm tra cú pháp. Cả ba sketch được kiểm tra cú pháp C++ bằng stub Arduino. Logic firmware được kiểm tra với các ca heartbeat lặp, đổi F/B, L/R, S, ký tự lỗi và timeout 500 ms. Bộ gửi Python được kiểm tra bằng cổng Serial giả, gồm gửi khi đổi lệnh, gửi nhắc lại và đóng với S. Việc biên dịch bằng Arduino core Uno, đo nguồn/dòng, kiểm tra driver Bluetooth Windows, thử webcam và thử xe thật cần được thực hiện trên thiết bị của bạn.
