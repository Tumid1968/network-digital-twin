"""Checks the Sprint 1 deliverables already in results_sprint1/ (without re-running simulations).

Usage: .\\.venv\\Scripts\\python.exe verify_sprint1.py
"""

import hashlib
import math
import sys
import tempfile
from pathlib import Path

from simulator import experiments as ex
from simulator.aggregation import read_csv
from simulator.figures import figure_delay, figure_occupancy
from simulator.parameters import TP_QUEUE_LIMIT

FILES = ["experiment_A_raw.csv", "experiment_A_summary.csv", "experiment_B_raw.csv",
         "experiment_B_summary.csv", "threshold_400ms.csv", "fig_delay_vs_arrival_rate.png",
         "fig_occupancy_vs_arrival_rate.png", "run_info_sprint1.txt"]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _equal(a, b):
    """Compare a recomputed value with its CSV (text) version."""
    if a is None or a == "":
        return b == ""
    if isinstance(a, bool):
        return str(a) == b
    if isinstance(a, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-12)
    return str(a) == b


def verify(folder):
    folder = Path(folder)
    failures = []

    def check(condition, message):
        print(("  OK    " if condition else "  FAIL  ") + message)
        if not condition:
            failures.append(message)

    for name in FILES:
        check((folder / name).is_file(), f"file present: {name}")
    if failures:
        return False

    A = read_csv(folder / "experiment_A_raw.csv")
    B = read_csv(folder / "experiment_B_raw.csv")
    R = ex.N_REPLICATIONS
    check(len(A) == len(ex.A_DURATIONS_S) * R, f"A raw: {len(A)} rows = {len(ex.A_DURATIONS_S)} durations x {R} replications")
    n_B = (len(ex.B_ARRIVAL_RATES) + len(ex.C_ARRIVAL_RATES)) * R
    check(len(B) == n_B, f"B raw: {len(B)} rows = ({len(ex.B_ARRIVAL_RATES)} + {len(ex.C_ARRIVAL_RATES)} complementary) x {R}")
    for d in ex.A_DURATIONS_S:
        g = [row for row in A if float(row["horizon_s"]) == d]
        check(len({row["seed"] for row in g}) == R, f"A duration {d:g} s: {R} distinct seeds")
    for series, rates in [("main", ex.B_ARRIVAL_RATES), ("complementary", ex.C_ARRIVAL_RATES)]:
        for lam in rates:
            g = [row for row in B if row["series"] == series and float(row["arrival_rate_pps"]) == lam]
            check(len({row["seed"] for row in g}) == R and len(g) == R, f"B {series} lambda {lam:g}: {R} replications")
    seeds = [row["seed"] for row in A + B]
    check(len(seeds) == len(set(seeds)), "all seeds are distinct across configurations")

    check(all(float(row["max_abs_W_minus_Wq_plus_S_s"]) < 1e-9 for row in A + B),
          "W = Wq + S for every packet (difference < 1e-9 s)")
    check(all(0 <= float(row["utilization"]) <= 1 for row in A + B), "utilization in [0, 1]")
    check(all(float(row["min_system_delay_s"]) >= 0 and float(row["min_waiting_time_s"]) >= 0 for row in A + B),
          "delays and waiting times >= 0")
    occ = max(int(row["max_system_occupancy_incl_service"]) for row in A + B)
    check(occ < TP_QUEUE_LIMIT, f"max observed system occupancy {occ} packets < lab-sheet limit {TP_QUEUE_LIMIT}: limit has no effect")

    for name, recomputed in [("experiment_A_summary.csv", ex.summary_A(A)),
                             ("experiment_B_summary.csv", ex.summary_B(B))]:
        on_disk = read_csv(folder / name)
        identical = len(on_disk) == len(recomputed) and all(
            _equal(v, d[k]) for r, d in zip(recomputed, on_disk) for k, v in r.items())
        check(identical, f"{name} identical to the summary recomputed from the raw CSV")

    with tempfile.TemporaryDirectory() as tmp:
        figure_delay(folder / "experiment_B_summary.csv", folder / "experiment_B_raw.csv", Path(tmp) / "d.png")
        figure_occupancy(folder / "experiment_B_summary.csv", Path(tmp) / "p.png")
        check(_sha(Path(tmp) / "d.png") == _sha(folder / "fig_delay_vs_arrival_rate.png"),
              "delay figure identical (byte for byte) to a fresh plot from the CSV files")
        check(_sha(Path(tmp) / "p.png") == _sha(folder / "fig_occupancy_vs_arrival_rate.png"),
              "occupancy figure identical (byte for byte) to a fresh plot from the CSV files")

    print("All checks passed." if not failures else f"{len(failures)} check(s) failed.")
    return not failures


if __name__ == "__main__":
    sys.exit(0 if verify(Path(__file__).resolve().parent / "results_sprint1") else 1)
