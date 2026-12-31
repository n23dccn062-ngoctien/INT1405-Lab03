import queue

from simulator import (
    LogicalClockSimulator,
    ProcessNode,
    compare_vectors,
    format_vec,
    is_concurrent,
)


def make_nodes():
    inboxes = [queue.Queue() for _ in range(3)]
    out_q = queue.Queue()
    nodes = [ProcessNode(i, inboxes, out_q, 3) for i in range(3)]
    return nodes, out_q


def flush_out(out_q):
    while True:
        try:
            print(out_q.get_nowait())
        except queue.Empty:
            break


def print_summary(title, stats):
    print(f"\n--- {title} Summary ---")
    total_conflicts = 0
    for name, info in stats.items():
        total_conflicts += info["conflicts"]
        print(
            f"{name} | Final Lamport={info['lamport']:2} | Final Vector={info['vector']} "
            f"| local={info['local']} send={info['send']} recv={info['recv']} conflicts={info['conflicts']}"
        )
    print(f"Total concurrency conflicts detected: {total_conflicts}")


def demo():
    print("1. Deterministic Scenario (Causal Ordering & Concurrency Conflict)")
    sim_det = LogicalClockSimulator()
    det_stats = sim_det.run_deterministic_scenario()
    print_summary("Scenario 1", det_stats)

    print("\n2. Concurrent Multi-Threaded Simulation (P0, P1, P2 with Thread-Safe Queues)")
    sim_rand = LogicalClockSimulator(seed=42)
    rand_stats = sim_rand.run_random_simulation(steps_per_thread=7, delay_range=(0.005, 0.02))
    print_summary("Scenario 2", rand_stats)

    print("\n3. Delivery check after the final barrier")
    sent = sum(node["send"] for node in rand_stats.values())
    received = sum(node["recv"] for node in rand_stats.values())
    pending = [inbox.qsize() for inbox in sim_rand.inboxes]
    print(f"Messages sent={sent}, received={received}, pending per inbox={pending}")
    assert sent == received and not any(pending)

    print("\n4. Lamport Tie vs. Vector Concurrency (||)")
    nodes, out_q = make_nodes()
    p0, p1, _ = nodes
    p0.local_event("TASK_A")
    l0, v0 = p0.local_event("TASK_B")
    p1.local_event("JOB_X")
    l1, v1 = p1.local_event("JOB_Y")
    flush_out(out_q)
    print(
        f"P0(L={l0}, V={format_vec(v0)}) vs P1(L={l1}, V={format_vec(v1)}) "
        f"-> compare={compare_vectors(v0, v1)}, concurrent={is_concurrent(v0, v1)}"
    )

    print("\n5. Delayed Receive When L_local > L_msg (max() Rule)")
    nodes, out_q = make_nodes()
    p0, p1, _ = nodes
    for step in range(1, 6):
        p1.local_event(f"WORK_{step}")
    p0.local_event("INIT_0")
    p0.send_event(1, "OLD_MSG")
    res = p1.receive_event(timeout=0.05)
    flush_out(out_q)
    print(f"P1 before: L=5, V=[0, 5, 0] | msg: L=2, V=[2, 0, 0] | after: L={res['lamport']}, V={format_vec(res['vector'])}")

    print("\n6. Strict Causal Chain P0 -> P1 -> P2 -> P0 (Zero Conflicts)")
    nodes, out_q = make_nodes()
    p0, p1, p2 = nodes
    m1 = p0.send_event(1, "STEP1")
    r1 = p1.receive_event(timeout=0.05)
    m2 = p1.send_event(2, "STEP2")
    r2 = p2.receive_event(timeout=0.05)
    m3 = p2.send_event(0, "STEP3")
    r3 = p0.receive_event(timeout=0.05)
    flush_out(out_q)
    chain_conflicts = sum(n.stats["conflicts"] for n in nodes)
    print(
        f"Relations: {compare_vectors(m1.vector, r1['vector'])}, "
        f"{compare_vectors(m2.vector, r2['vector'])}, "
        f"{compare_vectors(m3.vector, r3['vector'])} | conflicts={chain_conflicts}"
    )

    print("\n7. Three-Way Simultaneous Cross-Send")
    nodes, out_q = make_nodes()
    p0, p1, p2 = nodes
    p0.local_event("EVT_P0")
    p1.local_event("EVT_P1")
    p2.local_event("EVT_P2")
    p0.send_event(1, "X01")
    p1.send_event(2, "X12")
    p2.send_event(0, "X20")
    p0.receive_event(timeout=0.05)
    p1.receive_event(timeout=0.05)
    p2.receive_event(timeout=0.05)
    flush_out(out_q)
    burst_conflicts = sum(n.stats["conflicts"] for n in nodes)
    print(f"Total conflicts: {burst_conflicts} | Final: " + ", ".join(f"{n.name}={format_vec(n.vector)}" for n in nodes))

    print("\n8. Invalid Target PIDs and Empty Inbox Timeout")
    nodes, out_q = make_nodes()
    p0, _, p2 = nodes
    for bad_pid in (0, 3):
        try:
            p0.send_event(bad_pid, "BAD")
        except ValueError as err:
            print(f"send_event({bad_pid}) -> ValueError: {err}")
    empty_res = p2.receive_event(timeout=0.01)
    flush_out(out_q)
    print(f"receive_event(timeout=0.01) on empty inbox -> {empty_res}")

    print("\n9. Multi-Seed Delivery Check (4 seeds x 20 steps/worker)")
    for seed in (1, 7, 42, 99):
        sim = LogicalClockSimulator(seed=seed, log=lambda _line: None)
        summary = sim.run_random_simulation(steps_per_thread=20, delay_range=(0.0, 0.002))
        s_cnt = sum(info["send"] for info in summary.values())
        r_cnt = sum(info["recv"] for info in summary.values())
        c_cnt = sum(info["conflicts"] for info in summary.values())
        pend = sum(q.qsize() for q in sim.inboxes)
        l_ok = all(info["lamport"] >= info["vector"][int(name[1:])] for name, info in summary.items())
        assert s_cnt == r_cnt and pend == 0 and l_ok
        print(f"seed={seed:<2} | sent={s_cnt:<2} recv={r_cnt:<2} conflicts={c_cnt:<2} pending={pend} lamport_ok={l_ok}")


if __name__ == "__main__":
    demo()
