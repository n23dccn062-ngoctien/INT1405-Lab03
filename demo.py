from simulator import LogicalClockSimulator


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


if __name__ == "__main__":
    demo()
