"""Complementary diagnostic (outside experiments A/B): true dispersion at lambda = 10.

Motivation: in experiment A, the mean of the 10 replications of 10,000 s lies below the
theory and its 95% CI does not contain 177.78 ms. This script estimates the
between-replication dispersion over 100 additional seeds (6000 to 6099), to tell a
simulator bias from a sampling fluctuation. No replication of experiments A/B is
replaced or removed.

Usage: .\\.venv\\Scripts\\python.exe diagnose_dispersion.py   (~15 s)
"""

from pathlib import Path

from simulator.aggregation import write_csv
from simulator.fifo import simulate_replication
from simulator.parameters import Scenario, service_rate
from simulator.theory import mm1

SEEDS = range(6000, 6100)


def main():
    s = Scenario(arrival_rate_pps=10, horizon_s=10_000, warmup_s=500)
    rows = []
    for seed in SEEDS:
        m = simulate_replication(s, seed)
        rows.append({"seed": seed, "arrival_rate_pps": 10.0, "horizon_s": 10_000.0, "warmup_s": 500.0,
                     "mean_system_delay_W_ms": m["mean_system_delay_W_s"] * 1000})
    write_csv(Path(__file__).resolve().parent / "results_sprint1" / "dispersion_diagnostic_lambda10_100seeds.csv", rows)
    values = [row["mean_system_delay_W_ms"] for row in rows]
    n = len(values)
    mean = sum(values) / n
    std = (sum((v - mean) ** 2 for v in values) / (n - 1)) ** 0.5
    th = mm1(10, service_rate())["W_s"] * 1000
    print(f"{n} replications: mean system delay {mean:.2f} ms, std {std:.2f} ms, "
          f"95% CI ~ ± {1.984 * std / n ** 0.5:.2f} ms (t with 99 dof = 1.984); theory {th:.2f} ms")


if __name__ == "__main__":
    main()
