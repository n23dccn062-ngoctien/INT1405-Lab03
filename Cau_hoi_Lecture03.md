# LECTURE 03: Time, Physical Clocks, and Clock Synchronization — Assessment

- **Môn học:** INT1405 Hệ thống Phân tán
- **Giảng viên hướng dẫn:** Thầy Lê Hà Thanh
- **Họ tên:** Trần Ngọc Tiến
- **MSSV:** N23DCCN062
- **Lớp:** D23CQCNPM01-N

---

## Bài toán 1: Bài toán NTP (Tính toán độ trễ và độ lệch đồng hồ)

### Dữ liệu đề bài
- $T_0 = 1000\text{ ms}$: Thời điểm Client gửi yêu cầu đi (theo đồng hồ của Client).
- $T_1 = 1040\text{ ms}$: Thời điểm Server nhận được yêu cầu (theo đồng hồ của Server).
- $T_2 = 1080\text{ ms}$: Thời điểm Server gửi phản hồi đi (theo đồng hồ của Server).
- $T_3 = 1140\text{ ms}$: Thời điểm Client nhận được phản hồi (theo đồng hồ của Client).

### Task 1: Tính tổng độ trễ khứ hồi của mạng (Round-Trip Delay $\theta$)

**Ý tưởng:** Tổng thời gian từ lúc Client gửi đi đến lúc Client nhận được phản hồi $(T_3 - T_0)$ bao gồm 2 phần: thời gian đi trên mạng (cả 2 chiều) và thời gian Server xử lý nội bộ $(T_2 - T_1)$. Muốn tính độ trễ mạng, ta lấy tổng thời gian trừ đi thời gian Server xử lý.

**Công thức:**
$$\theta = (T_3 - T_0) - (T_2 - T_1)$$

**Thay số:**
- Tổng thời gian Client chờ: $T_3 - T_0 = 1140 - 1000 = 140\text{ ms}$
- Thời gian Server xử lý: $T_2 - T_1 = 1080 - 1040 = 40\text{ ms}$
- Độ trễ mạng: $\theta = 140 - 40 = 100\text{ ms}$

**Kết quả:** Tổng độ trễ khứ hồi của mạng là **100 ms**.

---

### Task 2: Tính độ lệch đồng hồ ước tính (Clock Offset $d$)

**Ý tưởng:** Giả sử độ trễ mạng ở chiều đi và chiều về là bằng nhau. Khi đó, độ lệch giữa đồng hồ Client và Server là trung bình cộng của chênh lệch thời gian chiều đi và chênh lệch thời gian chiều về.

**Công thức:**
$$d = \frac{(T_1 - T_0) + (T_2 - T_3)}{2}$$

**Thay số:**
- Chênh lệch chiều đi (Client gửi $\rightarrow$ Server nhận): $T_1 - T_0 = 1040 - 1000 = 40\text{ ms}$
- Chênh lệch chiều về (Server gửi $\rightarrow$ Client nhận): $T_2 - T_3 = 1080 - 1140 = -60\text{ ms}$
- Độ lệch:
$$d = \frac{40 + (-60)}{2} = \frac{-20}{2} = -10\text{ ms}$$

**Kết quả:** Độ lệch đồng hồ ước tính là **-10 ms**.  
*(Ý nghĩa: Đồng hồ của Client đang chạy nhanh hơn đồng hồ của Server 10 ms. Để đồng bộ, Client cần chỉnh chậm lại 10 ms.)*

---

## Bài toán 2: Vector Causality (Kiểm tra quan hệ nhân quả)

### Dữ liệu đề bài
Cho 3 sự kiện $a, b, c$ với Vector Timestamp:
- $VC(a) = [2, 1, 3]$
- $VC(b) = [3, 1, 4]$
- $VC(c) = [2, 2, 2]$

### Quy tắc so sánh Vector Timestamp
Giả sử so sánh 2 vector $V$ và $W$ (cùng có $n$ phần tử):
1. $V = W$ nếu tất cả các phần tử tương ứng bằng nhau.
2. $V < W$ ($V$ xảy ra trước $W$, ký hiệu $V \rightarrow W$) nếu mọi phần tử của $V$ đều nhỏ hơn hoặc bằng phần tử tương ứng của $W$, và có ít nhất một phần tử của $V$ nhỏ hơn thực sự phần tử tương ứng của $W$.
3. $V \parallel W$ ($V$ và $W$ xảy ra đồng thời, *concurrent*) nếu tồn tại một phần tử mà $V$ nhỏ hơn $W$ và tồn tại một phần tử khác mà $V$ lớn hơn $W$ (không vector nào nhỏ hơn hoàn toàn vector nào).

### Question 1: Sự kiện $a$ có xảy ra trước sự kiện $b$ không? ($a \rightarrow b$?)
So sánh $VC(a) = [2, 1, 3]$ và $VC(b) = [3, 1, 4]$:
- Phần tử thứ 1: $2 < 3$ (thỏa mãn $a \le b$)
- Phần tử thứ 2: $1 = 1$ (thỏa mãn $a \le b$)
- Phần tử thứ 3: $3 < 4$ (thỏa mãn $a \le b$)

**Kết luận:** Vì tất cả các phần tử của $VC(a)$ đều nhỏ hơn hoặc bằng $VC(b)$ và có 2 phần tử nhỏ hơn thực sự (phần tử 1 và 3), nên **CÓ**, sự kiện $a$ xảy ra trước sự kiện $b$ ($a \rightarrow b$).

### Question 2: Sự kiện $a$ và $c$ có xảy ra đồng thời không? ($a \parallel c$?)
So sánh $VC(a) = [2, 1, 3]$ và $VC(c) = [2, 2, 2]$:
- Phần tử thứ 1: $2 = 2$
- Phần tử thứ 2: $1 < 2$ ($a$ nhỏ hơn $c$)
- Phần tử thứ 3: $3 > 2$ ($a$ lớn hơn $c$)

**Kết luận:** Có một phần tử của $a$ nhỏ hơn $c$ (phần tử thứ 2) và một phần tử của $a$ lớn hơn $c$ (phần tử thứ 3), nên không thể khẳng định $a \rightarrow c$ cũng như $c \rightarrow a$. Vậy **CÓ**, sự kiện $a$ và $c$ xảy ra đồng thời ($a \parallel c$).

---

## Tổng kết đáp án
- **Bài 1 (NTP):** Độ trễ mạng $\theta = 100\text{ ms}$; Độ lệch đồng hồ $d = -10\text{ ms}$.
- **Bài 2 (Vector Causality):** Câu 1 ($a \rightarrow b$?): **Có (Yes)**; Câu 2 ($a \parallel c$?): **Có (Yes)**.
