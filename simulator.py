"""Mô phỏng đồng hồ logic Lamport và Vector với 3 tiến trình luồng (P0, P1, P2) giao tiếp qua hàng đợi an toàn luồng."""
from dataclasses import dataclass
import queue
import random
import threading
import time

NUM_PROCESSES = 3


@dataclass(frozen=True)
class Message:
    sender: int
    receiver: int
    lamport: int
    vector: tuple[int, ...]
    payload: str = "MSG"


def is_less_or_equal(vec_a, vec_b):
    """Kiểm tra quan hệ vec_a <= vec_b theo từng thành phần."""
    return len(vec_a) == len(vec_b) and all(a <= b for a, b in zip(vec_a, vec_b))


def is_concurrent(vec_a, vec_b):
    """Toán tử đồng thời (||): đúng khi không có vector nào nhỏ hơn hoặc bằng vector kia."""
    return not is_less_or_equal(vec_a, vec_b) and not is_less_or_equal(vec_b, vec_a)


def compare_vectors(vec_a, vec_b):
    """So sánh hai vector clock: EQUAL, BEFORE (->), AFTER (<-) hoặc CONCURRENT (||)."""
    if tuple(vec_a) == tuple(vec_b):
        return "EQUAL"
    if is_less_or_equal(vec_a, vec_b):
        return "BEFORE"
    if is_less_or_equal(vec_b, vec_a):
        return "AFTER"
    return "CONCURRENT"


def format_vec(vec, compact=False):
    sep = "," if compact else ", "
    return "[" + sep.join(str(x) for x in vec) + "]"


class ProcessNode:
    """Một tiến trình logic chạy trên luồng riêng với thanh ghi đồng hồ cục bộ."""

    def __init__(self, pid, inboxes, output_queue, num_processes=NUM_PROCESSES):
        self.pid = pid
        self.name = f"P{pid}"
        self.inboxes = inboxes
        self.output_queue = output_queue
        self.num_processes = num_processes
        # Thanh ghi đồng hồ cục bộ (không dùng biến toàn cục dùng chung).
        self.lamport = 0
        self.vector = [0] * num_processes
        self.stats = {"local": 0, "send": 0, "recv": 0, "conflicts": 0}

    def _emit(self, line):
        self.output_queue.put(line)

    def local_event(self, label="LOCAL EVENT"):
        self.lamport += 1
        self.vector[self.pid] += 1
        self.stats["local"] += 1
        self._emit(
            f"[{self.name}] {label:<16} | Lamport: {self.lamport:<2} | Vector: {format_vec(self.vector)}"
        )
        return self.lamport, list(self.vector)

    def send_event(self, target_pid, payload="MSG"):
        if target_pid == self.pid or not 0 <= target_pid < self.num_processes:
            raise ValueError(f"Invalid target process: {target_pid}")
        self.lamport += 1
        self.vector[self.pid] += 1
        self.stats["send"] += 1
        msg = Message(
            sender=self.pid,
            receiver=target_pid,
            lamport=self.lamport,
            vector=tuple(self.vector),
            payload=payload,
        )
        self.inboxes[target_pid].put(msg)
        self._emit(
            f"[{self.name}] SEND MSG to P{target_pid}   | Lamport: {self.lamport:<2} | Vector: {format_vec(self.vector)}"
        )
        return msg

    def receive_event(self, timeout=0.05):
        try:
            msg = self.inboxes[self.pid].get(timeout=timeout)
        except queue.Empty:
            return None
        return self.process_message(msg)

    def process_message(self, msg):
        local_before = list(self.vector)
        conflict = is_concurrent(local_before, msg.vector)
        if conflict:
            self.stats["conflicts"] += 1
            self._emit(
                f"[{self.name}] CONFLICT DETECTED with P{msg.sender}! "
                f"Vector {format_vec(local_before, compact=True)} || {format_vec(msg.vector, compact=True)}"
            )

        self.lamport = max(self.lamport, msg.lamport) + 1
        for i in range(self.num_processes):
            self.vector[i] = max(self.vector[i], msg.vector[i])
        self.vector[self.pid] += 1
        self.stats["recv"] += 1

        self._emit(
            f"[{self.name}] RECV MSG fr P{msg.sender}   | Lamport: {self.lamport:<2} | Vector: {format_vec(self.vector)}"
        )
        return {
            "msg": msg,
            "local_before": local_before,
            "conflict": conflict,
            "lamport": self.lamport,
            "vector": list(self.vector),
        }

    def drain_inbox(self):
        processed = []
        while True:
            result = self.receive_event(timeout=0.0)
            if result is None:
                break
            processed.append(result)
        return processed


class LogicalClockSimulator:
    """Điều phối 3 luồng P0, P1, P2 và luồng ghi nhật ký qua Output Queue Pipe."""

    def __init__(self, num_processes=NUM_PROCESSES, seed=None, log=print):
        self.num_processes = num_processes
        self.seed = seed
        self.log = log
        self.inboxes = [queue.Queue() for _ in range(num_processes)]
        self.output_queue = queue.Queue()
        self.nodes = [
            ProcessNode(pid, self.inboxes, self.output_queue, num_processes)
            for pid in range(num_processes)
        ]

    def _drain_output_loop(self, stop_event):
        while not stop_event.is_set() or not self.output_queue.empty():
            try:
                line = self.output_queue.get(timeout=0.02)
            except queue.Empty:
                continue
            self.log(line)
            self.output_queue.task_done()

    def run_random_simulation(self, steps_per_thread=8, delay_range=(0.01, 0.04)):
        """Chạy 3 luồng song song thực hiện ngẫu nhiên: local, send, receive."""
        stop_event = threading.Event()
        logger = threading.Thread(target=self._drain_output_loop, args=(stop_event,))
        logger.start()

        barrier = threading.Barrier(self.num_processes)

        def worker(pid):
            rng = random.Random(None if self.seed is None else self.seed + pid * 101)
            node = self.nodes[pid]
            peers = [p for p in range(self.num_processes) if p != pid]
            barrier.wait()

            for _ in range(steps_per_thread):
                # Ưu tiên xử lý thông điệp nếu hàng đợi có dữ liệu, hoặc chọn ngẫu nhiên 3 loại sự kiện.
                if not self.inboxes[pid].empty() and rng.random() < 0.6:
                    node.receive_event(timeout=0.02)
                else:
                    choice = rng.choices(["local", "send", "recv"], weights=[0.35, 0.40, 0.25])[0]
                    if choice == "local":
                        node.local_event()
                    elif choice == "send":
                        node.send_event(rng.choice(peers))
                    else:
                        if node.receive_event(timeout=0.02) is None:
                            node.local_event()
                time.sleep(rng.uniform(*delay_range))

            # Đồng bộ ngắn để nhận nốt các thông điệp đang trên đường truyền.
            time.sleep(0.06)
            node.drain_inbox()

        threads = [
            threading.Thread(target=worker, args=(pid,), name=f"Worker-P{pid}")
            for pid in range(self.num_processes)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        stop_event.set()
        logger.join()
        return self.summary()

    def run_deterministic_scenario(self):
        """Kịch bản chuẩn minh họa tuần tự nhân quả và xung đột đồng thời [0,0,1] || [2,1,0]."""
        stop_event = threading.Event()
        logger = threading.Thread(target=self._drain_output_loop, args=(stop_event,))
        logger.start()

        p0, p1, p2 = self.nodes
        p0.local_event()         # P0: Lamport=1, Vector=[1, 0, 0]
        p0.send_event(1)         # P0 -> P1: Lamport=2, Vector=[2, 0, 0]
        p1.receive_event(0.1)    # P1: Lamport=3, Vector=[2, 1, 0]
        p2.local_event()         # P2: Lamport=1, Vector=[0, 0, 1]
        p1.send_event(2)         # P1 -> P2: Lamport=4, Vector=[2, 2, 0]
        p2.receive_event(0.1)    # P2: CONFLICT [0,0,1] || [2,2,0], sau merge -> [2, 2, 2]
        p2.send_event(0)         # P2 -> P0: Lamport=6, Vector=[2, 2, 3]
        p0.receive_event(0.1)    # P0: Lamport=7, Vector=[3, 2, 3]

        stop_event.set()
        logger.join()
        return self.summary()

    def summary(self):
        return {
            f"P{node.pid}": {
                "lamport": node.lamport,
                "vector": list(node.vector),
                **node.stats,
            }
            for node in self.nodes
        }
