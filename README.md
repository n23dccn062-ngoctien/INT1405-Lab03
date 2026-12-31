# BÀI TẬP 03 – LOGICAL CLOCK SIMULATOR (LAMPORT & VECTOR CLOCKS)

## 1. Thông tin chung

| Mục | Thông tin |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông – Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Học phần | INT1405 – Hệ thống Phân tán (Nhóm 2) |
| Giảng viên hướng dẫn | Lê Hà Thanh |
| Họ và tên | Trần Ngọc Tiến |
| Mã sinh viên | N23DCCN062 |
| Lớp | D23CQCNPM01-N |
| Email trường | n23dccn062@student.ptithcm.edu.vn |

**[Bài làm Assessment cuối Lecture 03 (PDF)](Cau_hoi_lecture03.pdf)**

## 2. Mô tả bài tập

### Đề bài gốc

> Lecture 03, slide 52–54, *Programming Lab — Logical Clock Simulator*
>
> Architecture & Core Technical Task:
> 3 concurrent thread processes (`P0`, `P1`, `P2`) communicating via thread-safe queues with Lamport & Vector clocks.
>
> Key Deliverables:
> - Executable source code.
> - Event execution log showing Lamport/Vector updates & conflicts.
>
> 1. Mỗi luồng tự duy trì thanh ghi đồng hồ cục bộ: bộ đếm vô hướng **Lamport** và mảng **Vector** kích thước 3.
> 2. Mỗi luồng thực hiện ngẫu nhiên ba loại sự kiện: tính toán cục bộ, gửi thông điệp và nhận thông điệp qua hàng đợi an toàn luồng (tránh dùng biến nhớ toàn cục dùng chung).
> 3. Phát hiện và ghi nhật ký tự động khi có hai sự kiện xảy ra đồng thời (`||`).

### Diễn giải và mục tiêu

Bài thực hành mô phỏng thứ tự nhân quả của các sự kiện trong hệ thống phân tán không có đồng hồ vật lý chung. Ba tiến trình `P0`, `P1`, `P2` chạy trên ba luồng độc lập, trao đổi thông điệp kèm cả timestamp Lamport và Vector thông qua các hàng đợi `queue.Queue`. Mục tiêu là kiểm chứng cách đồng hồ Lamport bảo toàn chiều nhân quả, cách Vector Clock lưu lịch sử nhân quả chính xác và phát hiện xung đột đồng thời khi hai tiến trình xử lý độc lập nhau.

## 3. Cơ sở lý thuyết

| Khái niệm | Ý nghĩa trong bài |
|---|---|
| Lamport Logical Clock | Mỗi tiến trình giữ một số nguyên `L`. Khi tính toán/gửi: `L = L + 1`. Khi nhận tin mang `L_msg`: `L = max(L, L_msg) + 1`. |
| Vector Clock (kích thước 3) | Mảng `[v0, v1, v2]` lưu số sự kiện gần nhất mà tiến trình biết từ `P0`, `P1`, `P2`. |
| Quy tắc gộp Vector | Khi nhận tin mang `V_msg`: gộp từng thành phần `V[k] = max(V[k], V_msg[k])` rồi tự tăng `V[pid] += 1`. |
| Quan hệ nhân quả (`->`) | `A < B` khi mọi thành phần của `A <= B` và có ít nhất một thành phần nhỏ hơn thực sự. |
| Toán tử đồng thời (`\|\|`) | `A \|\| B` xảy ra khi không có vector nào nhỏ hơn hoặc bằng vector kia (`not (A <= B) and not (B <= A)`). |
| Message-Passing Synchronization | Mỗi luồng giữ trạng thái đồng hồ riêng tư, chỉ giao tiếp qua hàng đợi an toàn luồng để mô phỏng đúng hệ phân tán. |

## 4. Thiết kế kiến trúc hệ thống

### Kiến trúc luồng và hàng đợi

```mermaid
flowchart TD
    Q0["Inbox Queue P0"] --> P0["Worker P0<br/>Lamport, Vector[3]"]
    Q1["Inbox Queue P1"] --> P1["Worker P1<br/>Lamport, Vector[3]"]
    Q2["Inbox Queue P2"] --> P2["Worker P2<br/>Lamport, Vector[3]"]
    P0 -->|send_event| Q1
    P0 -->|send_event| Q2
    P1 -->|send_event| Q0
    P1 -->|send_event| Q2
    P2 -->|send_event| Q0
    P2 -->|send_event| Q1
    P0 --> OUT["Output Queue Pipe"]
    P1 --> OUT
    P2 --> OUT
    OUT --> LOG["Logger Thread"]
```

### Trình tự phát hiện xung đột tại nút nhận

```mermaid
sequenceDiagram
    participant P0 as Worker P0
    participant P1 as Worker P1
    participant P2 as Worker P2
    P0->>P0: local_event -> L=1, V=[1,0,0]
    P0->>P1: SEND L=2, V=[2,0,0]
    P1->>P1: RECV -> L=3, V=[2,1,0]
    P2->>P2: local_event -> L=1, V=[0,0,1]
    P1->>P2: SEND L=4, V=[2,2,0]
    P2->>P2: Kiểm tra [0,0,1] || [2,2,0] -> Ghi CONFLICT DETECTED
    P2->>P2: Merge -> L=5, V=[2,2,2]
```

| Thành phần | Mã nguồn | Trách nhiệm |
|---|---|---|
| Thông điệp | `simulator.py` (`Message`) | Đối tượng bất biến (`frozen dataclass`) chứa `sender`, `receiver`, `lamport`, `vector` và `payload`. |
| Phép so sánh vector | `is_less_or_equal`, `is_concurrent`, `compare_vectors` | Xác định quan hệ `EQUAL`, `BEFORE`, `AFTER` hoặc `CONCURRENT` (`\|\|`). |
| Tiến trình nút | `ProcessNode` | Lưu thanh ghi `lamport`, `vector` cục bộ và thực hiện `local_event`, `send_event`, `receive_event`, `process_message`. |
| Bộ điều phối | `LogicalClockSimulator` | Khởi tạo 3 `inboxes`, `output_queue`, `threading.Barrier` cho chạy song song và luồng `Logger` riêng. |

## 5. Quy tắc cập nhật và phát hiện xung đột

1. **Sự kiện cục bộ (`local_event`):** Tiến trình `Pi` tăng `lamport += 1` và `vector[i] += 1`.
2. **Sự kiện gửi (`send_event`):** Tăng `lamport += 1` và `vector[i] += 1`, đóng gói bản sao `tuple(vector)` vào `Message` và đưa vào `inboxes[target_pid]`.
3. **Sự kiện nhận (`process_message`):**
   - Lưu `local_before = list(self.vector)` trước khi gộp.
   - Đánh giá `is_concurrent(local_before, msg.vector)`; nếu đúng thì ghi log dạng `[P2] CONFLICT DETECTED with P1! Vector [0,0,1] || [2,2,0]`.
   - Cập nhật `lamport = max(lamport, msg.lamport) + 1`, gộp `vector[k] = max(vector[k], msg.vector[k])` cho `k = 0..2`, rồi tăng `vector[i] += 1`.

Hai sự kiện ở hai tiến trình có thể trùng giá trị Lamport. Nếu cần sắp toàn bộ sự kiện, có thể dùng cặp `(Lamport, pid)` để phân xử trường hợp trùng. Thứ tự đó không chứng minh hai sự kiện có quan hệ nhân quả.

Việc so sánh `local_before` với `msg.vector` trước khi gộp là bắt buộc vì sau khi gộp, vector của nút nhận luôn lớn hơn vector trong thông điệp gửi đến.

## 6. Công nghệ sử dụng

- **Python 3.10+ (thư viện chuẩn):** `threading`, `queue`, `dataclasses`, `random`, `time`, `unittest`.
- **GitHub Actions:** Chạy demo và unittest với Python 3.12 trên Ubuntu qua `.github/workflows/macos.yml`.

## 7. Cấu trúc thư mục

```text
INT1405-Lab03/
├── simulator.py             # ProcessNode, LogicalClockSimulator và hàm so sánh vector
├── demo.py                  # Chạy 9 kịch bản mô phỏng đồng hồ Lamport và Vector
├── test_lab03.py            # 10 kiểm thử đơn vị và tích hợp đa luồng
├── results/
│   ├── demo_trace.txt       # Nhật ký sự kiện đầy đủ của demo.py
│   └── unit_tests.txt       # Nhật ký chạy 10 kiểm thử
├── screenshots/             # 6 ảnh chụp kết quả trong terminal
├── Cau_hoi_lecture03.pdf    # Bài làm Assessment cuối Lecture 03
├── .github/workflows/macos.yml
└── README.md
```

## 8. Hướng dẫn cài đặt

Cài đặt [Python 3.10 trở lên](https://www.python.org/downloads/). Chương trình chạy hoàn toàn bằng thư viện chuẩn, không cần cài thêm gói ngoài.

```sh
git clone https://github.com/n23dccn062-ngoctien/INT1405-Lab03.git
cd INT1405-Lab03
```

## 9. Hướng dẫn chạy chương trình

| Mục đích | Windows | macOS và Linux |
|---|---|---|
| Chạy mô phỏng | `py demo.py` | `python3 demo.py` |
| Chạy kiểm thử | `py -m unittest -v` | `python3 -m unittest -v` |

`demo.py` tự khởi chạy và thu dọn toàn bộ luồng worker cùng luồng ghi log trước khi kết thúc.

## 10. Kết quả thực nghiệm

### Kịch bản 1. Chuỗi tuần tự minh họa xung đột `[0,0,1] || [2,2,0]`

`P0` thực hiện một sự kiện cục bộ rồi gửi cho `P1`, đưa vector của `P1` lên `[2, 1, 0]`. Trong lúc đó `P2` tự thực hiện một sự kiện cục bộ lên `[0, 0, 1]`. Khi `P1` gửi thông điệp `[2, 2, 0]` cho `P2`, `P2` phát hiện xung đột `[0,0,1] || [2,2,0]` trước khi gộp thành `[2, 2, 2]` (`Lamport = 5`), rồi gửi tiếp về `P0` kết thúc ở `Lamport = 7`, `Vector = [3, 2, 3]`.

![Kết quả kịch bản tuần tự](screenshots/01_deterministic_trace.png)

### Kịch bản 2. Mô phỏng 3 luồng chạy song song

Ba luồng `P0`, `P1`, `P2` xuất phát đồng thời qua `threading.Barrier` (`seed=42`, 7 bước mỗi luồng). Trong lần chạy đã lưu, tổng số gói gửi là `6` (`P0: 4`, `P1: 1`, `P2: 1`) và tổng số gói nhận là `6` (`P0: 1`, `P1: 3`, `P2: 2`), không mất gói tin và phát hiện được `3` xung đột đồng thời (`P0: 1`, `P1: 1`, `P2: 1`). Lịch thực thi do hệ điều hành quyết định nên số sự kiện có thể thay đổi dù giữ nguyên seed. Nhật ký chi tiết lưu tại [demo_trace.txt](results/demo_trace.txt).

![Kết quả mô phỏng đa luồng](screenshots/02_concurrent_simulation.png)

### Khi nào cả ba luồng có thể dừng?

Mỗi worker ghi sự kiện gửi vào hàng đợi log trước khi chuyển thông điệp cho bên nhận. Sau bước ngẫu nhiên cuối cùng, cả ba worker chờ nhau ở `Barrier` rồi mới vét inbox riêng. Vì lúc đó mọi thao tác gửi đã kết thúc, phép kiểm tra cuối demo có thể so sánh tổng số lần gửi, số lần nhận và số thông điệp còn chờ. Trong lần chạy lưu ở đây, kết quả là 6 gửi, 6 nhận và cả ba inbox rỗng.

![Khi nào cả ba luồng có thể dừng?](screenshots/04_delivery_check.png)

Các ảnh chụp terminal hiển thị từng đoạn của [nhật ký demo](results/demo_trace.txt) và [nhật ký kiểm thử](results/unit_tests.txt).

### Kịch bản 4–6. Trùng Lamport, gói tin trễ và chuỗi nhân quả thuần túy

- **Trùng giá trị Lamport nhưng đồng thời (`||`):** `P0` và `P1` cùng đạt `Lamport = 2` (`[2, 0, 0]` và `[0, 2, 0]`), `compare_vectors` trả về `CONCURRENT` (`concurrent=True`).
- **Nhận gói tin trễ khi `L_local > L_msg`:** `P1` ở `L=5, [0, 5, 0]` nhận thông điệp `L=2, [2, 0, 0]` từ `P0`, báo xung đột trước khi cập nhật `L = max(5, 2) + 1 = 6` và `V = [2, 6, 0]`.
- **Chuỗi nhân quả `P0 -> P1 -> P2 -> P0`:** cả ba bước đều trả quan hệ `BEFORE`, tổng số xung đột bằng `0`.

![Trùng Lamport, gói tin trễ và chuỗi nhân quả](screenshots/05_edge_cases.png)

### Kịch bản 7–9. Gửi chéo 3 chiều, kiểm tra ngoại lệ và nhiều seed

- **Đồng thời 3 chiều:** `P0`, `P1`, `P2` cùng tạo sự kiện cục bộ rồi gửi chéo trước khi nhận, phát sinh đủ `3` xung đột (`P0=[3, 0, 2]`, `P1=[2, 3, 0]`, `P2=[0, 2, 3]`).
- **Ngoại lệ và inbox rỗng:** gửi tới chính mình (`0`) hoặc ID ngoài phạm vi (`3`) ném `ValueError`; nhận từ inbox rỗng trả về `None` sau `0.01s`.
- **Kiểm tra đa seed:** chạy 4 seed (`1, 7, 42, 99`), mỗi worker 20 bước; số gói gửi/nhận khớp nhau lần lượt `25/25`, `20/20`, `20/20`, `20/20`, không còn gói chờ (`pending=0`) và `lamport >= vector[pid]` đều đạt.

![Gửi chéo 3 chiều, kiểm tra ngoại lệ và đa seed](screenshots/06_multiseed_checks.png)

### Kết quả unittest

![Kết quả kiểm thử](screenshots/03_unit_tests.png)

## 11. Kiểm thử và xử lý ngoại lệ

Bộ [10 kiểm thử](test_lab03.py) xác minh đầy đủ các quy tắc tính đồng hồ và tính toàn vẹn hàng đợi đa luồng ([log kiểm thử](results/unit_tests.txt) · [Workflow CI](.github/workflows/macos.yml)):

| Mã | Nội dung kiểm thử | Mong đợi | Trạng thái |
|---|---|---|---|
| TC01 | Kiểm tra `is_less_or_equal` và `compare_vectors` (`EQUAL`, `BEFORE`, `AFTER`) | Phân biệt chính xác cả 3 quan hệ | Đạt |
| TC02 | Kiểm tra toán tử đồng thời `is_concurrent` (`\|\|`) | Đúng với `[0,0,1] \|\| [2,1,0]`, sai với cặp nhân quả/bằng nhau | Đạt |
| TC03 | Tăng đồng hồ khi gọi `local_event` và `send_event` | `Lamport` và thành phần `Vector[pid]` tăng 1, đẩy vào inbox đích | Đạt |
| TC04 | Gửi tin tới chính mình (`0 -> 0`) hoặc ID ngoài phạm vi (`3`) | Ném `ValueError` | Đạt |
| TC05 | Quy tắc `max()` của Lamport và gộp vector khi `L_local > L_msg` | `L = max(2, 1) + 1 = 3`, `V = [1, 3, 0]` và báo xung đột | Đạt |
| TC06 | Nhận thông điệp hoàn toàn nhân quả (`[0,0,0] <= [2,0,0]`) | Không báo xung đột, `V = [2, 1, 0]` | Đạt |
| TC07 | Đọc khi hàng đợi rỗng (quá thời gian chờ) | Trả `None`, không chặn vô hạn | Đạt |
| TC08 | Kịch bản chuẩn xác nhận log `CONFLICT DETECTED` | Đúng vector cuối `[3,2,3]`, `[2,2,0]`, `[2,2,3]` và 1 xung đột | Đạt |
| TC09 | Chạy tích hợp 3 luồng ngẫu nhiên (10 bước/luồng) | `total_sent == total_recv`, 3 inbox rỗng, `lamport >= vector[pid]` | Đạt |
| TC10 | Kết thúc mô phỏng với bốn seed, 20 bước mỗi worker | Tổng gửi bằng tổng nhận và cả ba inbox rỗng ở mỗi lần chạy | Đạt |

*Giới hạn mô phỏng:* Khoảng nghỉ giữa hai bước của một worker được tạo bằng `time.sleep` ngẫu nhiên trong khoảng nhỏ (`0.005–0.02s`) trên một tiến trình Python; luồng ghi log đọc tuần tự từ `output_queue` để các dòng in ra console không bị xen kẽ làm hỏng cấu trúc log.

## 12. Kết luận

Thí nghiệm cho thấy Lamport Clock đảm bảo được chiều nhân quả (`a -> b` thì `L(a) < L(b)`), nhưng một mình bộ đếm vô hướng không phân biệt được hai sự kiện nào xảy ra độc lập. Vector Clock kích thước 3 lưu được lịch sử của cả ba tiến trình, giúp `ProcessNode` phát hiện chính xác các cặp vector không so sánh được (`||`) ngay tại thời điểm nhận thông điệp, đồng thời kiến trúc hàng đợi `queue.Queue` bảo đảm đồng bộ sạch sẽ giữa các luồng mà không cần khóa toàn cục cho biến đồng hồ.
