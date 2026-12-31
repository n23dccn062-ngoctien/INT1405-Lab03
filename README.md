# Lab 03 · Time & Synchronization — Logical Clock Simulator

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

**Lecture 03: Time & Synchronization** (slide 52–54, *Programming Lab — Logical Clock Simulator*). Xây dựng bộ mô phỏng đồng hồ logic với 3 tiến trình chạy song song (`P0`, `P1`, `P2`) giao tiếp thông qua hàng đợi an toàn luồng (thread-safe queues):

1. Mỗi tiến trình duy trì trạng thái đồng hồ cục bộ gồm:
   - **Lamport Clock**: biến đếm số nguyên vô hướng (`lamport`).
   - **Vector Clock**: mảng số nguyên kích thước 3 (`[v0, v1, v2]`).
2. Mỗi luồng thực hiện các sự kiện:
   - **Internal local compute event**: tăng đồng hồ cục bộ.
   - **Message send event**: tăng đồng hồ cục bộ, đính kèm (piggyback) timestamp vào thông điệp và đẩy vào hàng đợi đích.
   - **Message receive event**: lấy thông điệp từ hàng đợi, thực hiện hợp nhất `max()` cho Lamport và component-wise `max()` cho Vector clock.
3. **Concurrency Detection**: tự động phát hiện và ghi log khi vector nhận được xung đột đồng thời (`||`) với vector cục bộ.
4. Đồng bộ luồng phải sử dụng **message-passing queues** thay cho biến nhớ toàn cục dùng chung để phản ánh đúng ràng buộc của hệ thống phân tán.

## 2. Cài đặt và chạy chương trình

Cài [Python 3.10 trở lên](https://www.python.org/downloads/). Chương trình chỉ dùng thư viện chuẩn (`threading`, `queue`, `dataclasses`, `random`, `time`).

```sh
git clone https://github.com/n23dccn062-ngoctien/INT1405-Lab03.git
cd INT1405-Lab03
```

| Mục đích | Windows | macOS và Linux |
|---|---|---|
| Chạy toàn bộ mô phỏng | `py demo.py` | `python3 demo.py` |
| Chạy kiểm thử | `py -m unittest -v` | `python3 -m unittest -v` |

## 3. Kiến trúc luồng và hàng đợi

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
    OUT --> LOG["Logger Thread (Console / Trace)"]
```

Trong [simulator.py](simulator.py):
- Mỗi `ProcessNode` (`P0`, `P1`, `P2`) giữ thanh ghi `lamport` và `vector` riêng tư, không chia sẻ bộ nhớ trạng thái giữa các luồng.
- Truyền thông giữa các tiến trình đi qua `inboxes[pid]` (`queue.Queue`).
- Toàn bộ dòng log được đẩy qua `output_queue` tới một luồng ghi nhật ký riêng (`_drain_output_loop`) để đảm bảo thứ tự in log sạch sẽ, không bị chồng chéo giữa các luồng.

## 4. Cơ chế cập nhật đồng hồ và phát hiện xung đột

### Lamport Clock
- **Local / Send**: $L_i \leftarrow L_i + 1$
- **Receive** thông điệp mang $L_{\text{msg}}$: $L_i \leftarrow \max(L_i, L_{\text{msg}}) + 1$

### Vector Clock (mảng 3 phần tử)
- **Local / Send**: $V_i[i] \leftarrow V_i[i] + 1$
- **Receive** thông điệp mang $V_{\text{msg}}$:
  1. So sánh $V_i$ (trước khi gộp) với $V_{\text{msg}}$ để kiểm tra xung đột đồng thời.
  2. Hợp nhất từng phần tử: $V_i[k] \leftarrow \max(V_i[k], V_{\text{msg}}[k])$ với $k \in \{0, 1, 2\}$.
  3. Tăng thành phần của chính tiến trình nhận: $V_i[i] \leftarrow V_i[i] + 1$.

### Toán tử đồng thời (`||`)
Hai vector $A$ và $B$ được xem là đồng thời ($A \parallel B$) khi không có vector nào nhỏ hơn hoặc bằng vector còn lại theo từng thành phần (`not (A <= B) and not (B <= A)`), được cài đặt trong `is_concurrent(vec_a, vec_b)`. Khi xảy ra khi nhận thông điệp, hệ thống tự động ghi log theo định dạng:

```text
[P2] CONFLICT DETECTED with P1! Vector [0,0,1] || [2,2,0]
```

## 5. Kết quả thực nghiệm và ảnh chụp màn hình

[demo.py](demo.py) chạy 2 kịch bản liên tiếp (lưu đầy đủ tại [demo_trace.txt](results/demo_trace.txt)):

1. **Scenario 1 (Deterministic):** Minh họa chuỗi nhân quả `P0 -> P1 -> P2 -> P0` và tình huống `P2` có sự kiện cục bộ `[0, 0, 1]` xảy ra đồng thời với chuỗi sự kiện của `P1` (`[2, 2, 0]`), kích hoạt cảnh báo `CONFLICT DETECTED`.

![Kết quả kịch bản tuần tự và phát hiện xung đột](screenshots/01_deterministic_trace.png)

2. **Scenario 2 (Concurrent Multi-Threaded):** 3 luồng `P0`, `P1`, `P2` chạy song song đồng thời với `threading.Barrier`, thực hiện ngẫu nhiên các sự kiện `local`, `send`, `recv` qua `queue.Queue`. Tổng số thông điệp gửi bằng tổng số thông điệp nhận (`6/6`), không thất thoát gói tin và phát hiện 4 xung đột đồng thời.

![Kết quả mô phỏng đa luồng song song](screenshots/02_concurrent_simulation.png)

## 6. Kiểm thử

[9 unit tests](test_lab03.py) kiểm tra đầy đủ: toán tử so sánh vector (`EQUAL`, `BEFORE`, `AFTER`, `||`), quy tắc cộng và `max()` của Lamport, hợp nhất từng phần tử của Vector clock, xử lý nhận nhân quả không xung đột, và chạy tích hợp đa luồng đảm bảo toàn vẹn thông điệp. Tất cả đều PASS ([unit_tests.txt](results/unit_tests.txt) · [Workflow macOS](.github/workflows/macos.yml)).

![Kết quả unit tests](screenshots/03_unit_tests.png)

## 7. Đối chiếu Rubric chấm điểm

| Tiêu chí Rubric | Trọng số | Phần cài đặt tương ứng |
|---|---:|---|
| Lamport Clock Update Mechanics | 25% | `ProcessNode.local_event`, `send_event`, `process_message` trong [simulator.py](simulator.py) |
| Vector Clock Merge Logic | 35% | Hợp nhất `max()` từng thành phần mảng kích thước 3 trong `ProcessNode.process_message` |
| Concurrency Conflict Detection | 20% | `is_less_or_equal`, `is_concurrent`, `compare_vectors` và log `CONFLICT DETECTED` |
| Code Quality & Logging Transparency | 20% | Kiến trúc `threading` + `queue.Queue` không dùng shared state, [demo_trace.txt](results/demo_trace.txt), [test_lab03.py](test_lab03.py) |
