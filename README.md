# Lab 03 · Đồng hồ logic Lamport và Vector

| Thông tin | Nội dung |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Học phần | INT1405 Hệ thống Phân tán |
| Nhóm học phần | Nhóm 2 |
| Sinh viên | Trần Ngọc Tiến |
| MSSV | N23DCCN062 |
| Lớp | D23CQCNPM01-N |
| Email | n23dccn062@student.ptithcm.edu.vn |
| Giảng viên | Lê Hà Thanh |

**[Bài làm Assessment cuối Lecture 03 (PDF)](Cau_hoi_lecture03.pdf)**

## 1. Đề bài chương 3

Lecture 03, slide 52–54 (*Logical Clock Simulator*). Xây dựng chương trình mô phỏng 3 tiến trình chạy song song (`P0`, `P1`, `P2`) trao đổi thông điệp qua hàng đợi an toàn luồng, duy trì cả đồng hồ Lamport và đồng hồ Vector:

1. Mỗi luồng tự quản lý biến đếm Lamport và mảng Vector kích thước 3 riêng biệt, không dùng biến toàn cục dùng chung để giữ trạng thái đồng hồ.
2. Thực hiện ngẫu nhiên ba loại sự kiện: sự kiện cục bộ, gửi thông điệp (kèm timestamp) và nhận thông điệp (lấy `max` và cập nhật lại đồng hồ).
3. Phát hiện và ghi nhật ký khi có hai sự kiện xảy ra đồng thời (`||`) dựa trên so sánh Vector Clock.

## 2. Cài đặt và chạy thử

Cài [Python 3.10 trở lên](https://www.python.org/downloads/). Chương trình chỉ dùng thư viện chuẩn (`threading`, `queue`, `dataclasses`, `random`, `time`).

```sh
git clone https://github.com/n23dccn062-ngoctien/INT1405-Lab03.git
cd INT1405-Lab03
```

| Mục đích | Windows | macOS và Linux |
|---|---|---|
| Chạy mô phỏng | `py demo.py` | `python3 demo.py` |
| Chạy kiểm thử | `py -m unittest -v` | `python3 -m unittest -v` |

## 3. Cách em tổ chức luồng và hàng đợi

```mermaid
flowchart TD
    Q0["Hàng đợi P0"] --> P0["Luồng P0<br/>Lamport, Vector[3]"]
    Q1["Hàng đợi P1"] --> P1["Luồng P1<br/>Lamport, Vector[3]"]
    Q2["Hàng đợi P2"] --> P2["Luồng P2<br/>Lamport, Vector[3]"]
    P0 -->|send_event| Q1
    P0 -->|send_event| Q2
    P1 -->|send_event| Q0
    P1 -->|send_event| Q2
    P2 -->|send_event| Q0
    P2 -->|send_event| Q1
    P0 --> OUT["Hàng đợi log"]
    P1 --> OUT
    P2 --> OUT
    OUT --> LOG["Luồng in ra màn hình"]
```

Trong [simulator.py](simulator.py), em tạo lớp `ProcessNode` đại diện cho từng tiến trình `P0`, `P1`, `P2`. Mỗi node chỉ giữ `lamport` và `vector` nội bộ, muốn gửi tin cho node khác phải đẩy đối tượng `Message` vào hàng đợi `inboxes[target_pid]` (`queue.Queue`). Toàn bộ dòng log cũng được đẩy qua `output_queue` để một luồng riêng lần lượt in ra console, tránh tình trạng các luồng in đè lên nhau.

## 4. Quy tắc cập nhật đồng hồ và phát hiện đồng thời

- **Đồng hồ Lamport:** Khi có sự kiện cục bộ hoặc gửi tin, tiến trình tăng `lamport += 1`. Khi nhận tin mang `msg.lamport`, tiến trình tính `lamport = max(lamport, msg.lamport) + 1`.
- **Đồng hồ Vector (mảng 3 phần tử):** Khi xử lý nội bộ hoặc gửi tin, tiến trình tự tăng `vector[pid] += 1`. Khi nhận tin mang `msg.vector`, trước hết em kiểm tra quan hệ giữa `vector` hiện tại (trước lúc gộp) với `msg.vector`; nếu không có vector nào nhỏ hơn hoặc bằng vector kia theo từng vị trí (`is_concurrent`), tiến trình ghi nhận xung đột đồng thời (`||`). Sau đó mới gộp `vector[k] = max(vector[k], msg.vector[k])` cho cả 3 vị trí rồi tăng `vector[pid] += 1`.

## 5. Kết quả chạy thử

Trong [demo.py](demo.py), em cho chạy hai phần liên tiếp (bản ghi đầy đủ ở [demo_trace.txt](results/demo_trace.txt)):

1. **Kịch bản tuần tự:** `P0` chạy sự kiện cục bộ rồi gửi cho `P1`, trong lúc `P2` tự tăng cục bộ lên `[0, 0, 1]`. Khi `P1` gửi tiếp cho `P2` với vector `[2, 2, 0]`, `P2` nhận thấy `[0,0,1] || [2,2,0]` nên báo xung đột trước khi gộp thành `[2, 2, 2]`.

![Kịch bản tuần tự và phát hiện xung đột](screenshots/01_deterministic_trace.png)

2. **Chạy 3 luồng song song:** Dùng `threading.Barrier` để 3 luồng xuất phát cùng lúc với `seed=42`, thực hiện 7 bước ngẫu nhiên mỗi luồng qua `queue.Queue`. Tổng cộng gửi 6 gói tin và nhận đủ cả 6 gói (`P0` nhận 1, `P1` nhận 2, `P2` nhận 3), phát hiện 4 xung đột đồng thời.

![Mô phỏng 3 luồng chạy song song](screenshots/02_concurrent_simulation.png)

## 6. Kiểm thử và giới hạn mô phỏng

Em viết [9 kiểm thử](test_lab03.py) để kiểm tra phép so sánh vector (`EQUAL`, `BEFORE`, `AFTER`, `||`), quy tắc cộng và `max()` của Lamport, gộp từng phần tử Vector, nhận nhân quả không báo xung đột và kiểm tra không sót tin nhắn khi chạy đa luồng. Tất cả đều đạt khi chạy trên Windows ([unit_tests.txt](results/unit_tests.txt) · [Workflow macOS](.github/workflows/macos.yml)).

![Kết quả kiểm thử](screenshots/03_unit_tests.png)

Chương trình chạy mô phỏng trên 3 luồng trong bộ nhớ của một tiến trình Python nên độ trễ truyền tin được giả lập bằng `time.sleep` ngắn; phần chạy ngẫu nhiên cố định `seed=42` trong `demo.py` để dễ đối chiếu lại kết quả ở các lần chạy sau.
