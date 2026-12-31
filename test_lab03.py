import queue
import unittest

from simulator import (
    LogicalClockSimulator,
    Message,
    ProcessNode,
    compare_vectors,
    is_concurrent,
    is_less_or_equal,
)


class VectorComparisonTest(unittest.TestCase):
    def test_less_or_equal_and_equal(self):
        self.assertTrue(is_less_or_equal([1, 0, 0], [2, 1, 0]))
        self.assertTrue(is_less_or_equal([2, 1, 0], [2, 1, 0]))
        self.assertFalse(is_less_or_equal([0, 0, 1], [2, 1, 0]))
        self.assertEqual(compare_vectors([2, 1, 0], [2, 1, 0]), "EQUAL")
        self.assertEqual(compare_vectors([1, 0, 0], [2, 1, 0]), "BEFORE")
        self.assertEqual(compare_vectors([2, 1, 0], [1, 0, 0]), "AFTER")

    def test_concurrency_operator(self):
        self.assertTrue(is_concurrent([0, 0, 1], [2, 1, 0]))
        self.assertTrue(is_concurrent([1, 5, 0], [1, 3, 2]))
        self.assertFalse(is_concurrent([1, 0, 0], [2, 1, 0]))
        self.assertFalse(is_concurrent([0, 0, 0], [0, 0, 0]))
        self.assertEqual(compare_vectors([0, 0, 1], [2, 1, 0]), "CONCURRENT")


class LogicalClockMechanicsTest(unittest.TestCase):
    def setUp(self):
        self.inboxes = [queue.Queue() for _ in range(3)]
        self.output = queue.Queue()
        self.nodes = [ProcessNode(i, self.inboxes, self.output) for i in range(3)]

    def test_local_and_send_increment(self):
        p0 = self.nodes[0]
        lamport, vec = p0.local_event()
        self.assertEqual((lamport, vec), (1, [1, 0, 0]))
        msg = p0.send_event(1)
        self.assertEqual(msg.lamport, 2)
        self.assertEqual(msg.vector, (2, 0, 0))
        self.assertEqual(self.inboxes[1].qsize(), 1)

    def test_invalid_send_target(self):
        with self.assertRaises(ValueError):
            self.nodes[0].send_event(0)
        with self.assertRaises(ValueError):
            self.nodes[0].send_event(3)

    def test_lamport_max_and_vector_merge(self):
        p0, p1, _ = self.nodes
        p1.local_event()
        p1.local_event()  # P1: L=2, V=[0,2,0]
        p0.send_event(1)  # P0: L=1, V=[1,0,0]
        res = p1.receive_event(timeout=0.1)
        # P1 had L=2 > msg.L=1 -> max(2, 1) + 1 = 3; V = max([0,2,0], [1,0,0]) + [0,1,0] = [1,3,0]
        self.assertEqual(res["lamport"], 3)
        self.assertEqual(res["vector"], [1, 3, 0])
        self.assertTrue(res["conflict"])  # [0,2,0] || [1,0,0]

    def test_causal_receive_no_conflict(self):
        p0, p1, _ = self.nodes
        p0.local_event()
        p0.send_event(1)  # L=2, V=[2,0,0]
        res = p1.receive_event(timeout=0.1)
        # [0,0,0] <= [2,0,0] -> strictly causal, no conflict
        self.assertFalse(res["conflict"])
        self.assertEqual(res["lamport"], 3)
        self.assertEqual(res["vector"], [2, 1, 0])

    def test_empty_inbox_returns_none(self):
        self.assertIsNone(self.nodes[0].receive_event(timeout=0.01))


class SimulatorIntegrationTest(unittest.TestCase):
    def test_deterministic_scenario_and_log_format(self):
        logs = []
        sim = LogicalClockSimulator(log=logs.append)
        stats = sim.run_deterministic_scenario()
        self.assertEqual(stats["P0"]["lamport"], 7)
        self.assertEqual(stats["P0"]["vector"], [3, 2, 3])
        self.assertEqual(stats["P1"]["vector"], [2, 2, 0])
        self.assertEqual(stats["P2"]["vector"], [2, 2, 3])
        self.assertEqual(stats["P2"]["conflicts"], 1)
        self.assertTrue(any("CONFLICT DETECTED with P1! Vector [0,0,1] || [2,2,0]" in line for line in logs))

    def test_concurrent_random_simulation_delivers_all_messages(self):
        logs = []
        sim = LogicalClockSimulator(seed=42, log=logs.append)
        stats = sim.run_random_simulation(steps_per_thread=10, delay_range=(0.001, 0.005))
        total_sent = sum(s["send"] for s in stats.values())
        total_recv = sum(s["recv"] for s in stats.values())
        self.assertGreater(total_sent, 0)
        self.assertEqual(total_sent, total_recv)
        for q in sim.inboxes:
            self.assertTrue(q.empty())
        for pid, node in enumerate(sim.nodes):
            self.assertGreaterEqual(node.lamport, node.vector[pid])
            self.assertGreater(sum(node.vector), 0)
        # Lịch chạy ngẫu nhiên có thể không tạo xung đột.
        self.assertEqual(len([line for line in logs if "CONFLICT DETECTED" in line]),
                         sum(node["conflicts"] for node in stats.values()))

    def test_delivery_after_last_sender_finishes(self):
        for seed in (1, 11, 21, 31):
            with self.subTest(seed=seed):
                sim = LogicalClockSimulator(seed=seed, log=lambda _: None)
                stats = sim.run_random_simulation(20, (0, 0.002))
                self.assertEqual(sum(s["send"] for s in stats.values()),
                                 sum(s["recv"] for s in stats.values()))
                self.assertTrue(all(q.empty() for q in sim.inboxes))
