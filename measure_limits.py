"""Run the same traffic through the three limiters and write results.json.

Every scenario uses the same limit: 10 requests per second.
"""

import json

from ratelimitlab import FixedWindow, SlidingLog, TokenBucket, worst_window


def steady(rate, seconds, start=0.0):
    step = 1.0 / rate
    return [start + i * step for i in range(int(round(rate * seconds)))]


def boundary(rounds=30, limit=10):
    """Full window at the end of one second, full window at the start of the next."""
    stamps = []
    for i in range(rounds):
        base = float(i)
        stamps += [base + 0.9 + j * 0.001 for j in range(limit)]
        stamps += [base + 1.0 + j * 0.001 for j in range(limit)]
    return stamps


def one_burst(then_rate=1.0, seconds=60, burst=100):
    stamps = [0.0] * burst
    stamps += [1.0 + i / then_rate for i in range(int(then_rate * seconds))]
    return stamps


def busy(rate=20.0, seconds=30):
    return steady(rate, seconds)


SCENARIOS = {
    "steady_12_per_s_60s": steady(12, 60),
    "boundary_30_rounds": boundary(),
    "burst_100_then_1_per_s_60s": one_burst(),
    "busy_20_per_s_30s": busy(),
}

FACTORIES = {
    "fixed_window": lambda: FixedWindow(limit=10),
    "sliding_log": lambda: SlidingLog(limit=10),
    "token_bucket": lambda: TokenBucket(rate=10, capacity=10),
}


def measure(factory, stamps):
    lim = factory()
    allowed = []
    peak_memory = 0
    for ts in stamps:
        if lim.allow(ts):
            allowed.append(ts)
        peak_memory = max(peak_memory, lim.memory())
    return {
        "requests": len(stamps),
        "allowed": len(allowed),
        "rejected": len(stamps) - len(allowed),
        "worst_second": worst_window(allowed),
        "peak_memory": peak_memory,
    }


def main():
    out = {"limit_per_second": 10, "scenarios": {}}
    for name, stamps in SCENARIOS.items():
        out["scenarios"][name] = {
            "requests": len(stamps),
            "limiters": {key: measure(factory, stamps) for key, factory in FACTORIES.items()},
        }
    with open("results.json", "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    for name, block in out["scenarios"].items():
        print(f"\n{name}: {block['requests']} requests, limit 10/s")
        print(f"  {'limiter':14} {'allowed':>8} {'rejected':>9} {'worst 1s':>9} {'memory':>7}")
        for key, row in block["limiters"].items():
            print(f"  {key:14} {row['allowed']:>8} {row['rejected']:>9} {row['worst_second']:>9} {row['peak_memory']:>7}")


if __name__ == "__main__":
    main()
