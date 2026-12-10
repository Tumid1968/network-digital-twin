"""Sprint 1 entry point: reproduces experiments A and B, writes the CSV files and figures.

Usage (PowerShell, from the project folder):
    .\\.venv\\Scripts\\python.exe run_sprint1.py
"""

import platform
import sys
import time
from pathlib import Path

import matplotlib
import numpy as np

from simulator import experiments as ex
from simulator.aggregation import read_csv, write_csv
from simulator.figures import figure_delay, figure_occupancy
from verify_sprint1 import verify

RESULTS = Path(__file__).resolve().parent / "results_sprint1"


def main():
    t0 = time.perf_counter()
    RESULTS.mkdir(exist_ok=True)

    print("Experiment A (lambda = 10, durations 10 to 10,000 s, no warm-up)...")
    write_csv(RESULTS / "experiment_A_raw.csv", ex.run_A())
    # Summaries are recomputed from the CSV read back from disk: same data as on disk.
    write_csv(RESULTS / "experiment_A_summary.csv", ex.summary_A(read_csv(RESULTS / "experiment_A_raw.csv")))

    print("Experiment B (arrival-rate sweep, 10,000 s, 500 s warm-up) + complementary series...")
    write_csv(RESULTS / "experiment_B_raw.csv", ex.run_B())
    summary_b = ex.summary_B(read_csv(RESULTS / "experiment_B_raw.csv"))
    write_csv(RESULTS / "experiment_B_summary.csv", summary_b)
    write_csv(RESULTS / "threshold_400ms.csv", ex.threshold_400ms(summary_b))

    print("Figures...")
    figure_delay(RESULTS / "experiment_B_summary.csv", RESULTS / "experiment_B_raw.csv",
                 RESULTS / "fig_delay_vs_arrival_rate.png")
    figure_occupancy(RESULTS / "experiment_B_summary.csv", RESULTS / "fig_occupancy_vs_arrival_rate.png")

    duration = time.perf_counter() - t0
    (RESULTS / "run_info_sprint1.txt").write_text(
        f"python={platform.python_version()} ({sys.executable})\n"
        f"numpy={np.__version__}\nmatplotlib={matplotlib.__version__}\n"
        f"platform={platform.platform()}\n"
        f"simulation_and_figures_duration_s={duration:.1f}\n", encoding="utf-8")
    print(f"Done in {duration:.1f} s. Deliverable checks:")
    return verify(RESULTS)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
