# VH-Smart Car — Quy ước cử chỉ điều khiển xe

Webcam nhận diện tư thế của một bàn tay. Chương trình Python ánh xạ tư thế thành ký tự gửi qua Bluetooth đến Arduino. Arduino điều khiển bốn động cơ theo hai nhóm, mỗi nhóm gồm hai động cơ cùng bên.
## Sơ đồ điểm mốc bàn tay

![Sơ đồ 21 điểm mốc bàn tay dùng để nhận diện cử chỉ](img/hand-landmarks.png)
## Bảng cử chỉ và lệnh điều khiển

Mẫu ngón được ghi theo thứ tự **[cái, trỏ, giữa, áp út, út]**. Giá trị `1` là duỗi và `0` là gập.

| Số ngón duỗi | Cử chỉ | Mẫu ngón | Lệnh | Hai động cơ trái | Hai động cơ phải | Hành vi xe |
|---:|---|:---:|:---:|---|---|---|
| 0 | Nắm bàn tay | `00000` | `S` | Ngắt lực kéo | Ngắt lực kéo | Dừng hoặc giữ xe đứng yên |
| 1 | Chỉ duỗi ngón trỏ | `01000` | `L` | Ngắt lực kéo | Quay tiến | Rẽ trái |
| 2 | Duỗi ngón trỏ và giữa | `01100` | `R` | Quay tiến | Ngắt lực kéo | Rẽ phải |
| 3 | Duỗi ngón trỏ, giữa và áp út. Gập ngón cái và út. | `01110` | `B` | Quay lùi | Quay lùi | Đi lùi |
| 4 | Duỗi ngón trỏ, giữa, áp út và út. Gập ngón cái. | `01111` | `F` | Quay tiến | Quay tiến | Đi tới |
| — | Xòe 5 ngón, mất tay hoặc cử chỉ ngoài bảng | — | `S` | Ngắt lực kéo | Ngắt lực kéo | Dừng xe |

## Điểm mốc bàn tay

| Vị trí | Cổ tay | Đầu ngón cái | Đầu ngón trỏ | Đầu ngón giữa | Đầu ngón áp út | Đầu ngón út |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Chỉ số MediaPipe | 0 | 4 | 8 | 12 | 16 | 20 |

Tra lệnh theo đúng mẫu duỗi và gập của từng ngón. Hai cử chỉ đi tới và đi lùi chỉ khác ở ngón út. Nếu chưa xác định rõ ngón út, gửi `S`. Có thể dùng 5 khung hình liên tiếp để xác nhận lệnh chạy. Khi đảo giữa `F` và `B`, cho xe dừng trước khi đảo chiều động cơ.
