"""Sprint 1 figures, drawn ONLY from the CSV files written to disk (same data as the tables)."""

import matplotlib

matplotlib.use("Agg")                     # no window: works without a display
import matplotlib.pyplot as plt           # noqa: E402
import numpy as np                         # noqa: E402

from .aggregation import read_csv          # noqa: E402
from .parameters import MAX_DELAY_S, service_rate  # noqa: E402
from .theory import mm1, mm1_threshold_arrival_rate  # noqa: E402

MU = service_rate()


def _theory_curve(lmax):
    rates = np.linspace(0.2, lmax, 400)
    return rates, np.array([mm1(l, MU)["W_s"] * 1000 for l in rates]), \
        np.array([mm1(l, MU)["L"] for l in rates])


def figure_delay(summary_path, raw_path, png_path):
    summary = read_csv(summary_path)
    raw = read_csv(raw_path)
    lam_th, W_th, _ = _theory_curve(15.3)
    threshold = mm1_threshold_arrival_rate(MU, MAX_DELAY_S)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
    for ax, zoom in zip(axes, [False, True]):
        ax.plot(lam_th, W_th, color="black", lw=1.6, label="M/M/1 theory: W = 1/(μ − λ)")
        for series, colour, marker, name in [("main", "tab:blue", "o", "Python simulation, main grid"),
                                             ("complementary", "tab:orange", "s",
                                              "Python simulation, complementary series")]:
            s = [row for row in summary if row["series"] == series]
            r = [row for row in raw if row["series"] == series]
            x = np.array([float(row["arrival_rate_pps"]) for row in s])
            y = np.array([float(row["simulated_mean_delay_ms"]) for row in s])
            e = np.array([float(row["delay_ci95_ms"]) for row in s])
            shift = 0.03 if series == "complementary" else 0.0
            ax.scatter([float(row["arrival_rate_pps"]) + shift for row in r],
                       [float(row["mean_system_delay_W_ms"]) for row in r],
                       s=9, color=colour, alpha=0.35, linewidths=0,
                       label=f"  individual replications ({name.split(', ')[1]})")
            ax.errorbar(x + shift, y, yerr=e, fmt=marker, color=colour, ms=5, capsize=4, lw=1.2,
                        label=f"{name}: mean ± 95% CI")
        ax.axhline(MAX_DELAY_S * 1000, color="tab:red", ls="--", lw=1.2, label="400 ms constraint")
        ax.axvline(threshold, color="tab:red", ls=":", lw=1, label=f"Theoretical threshold λ* = {threshold:.3f} packets/s")
        ax.set_xlabel("Arrival rate λ (packets/s)")
        ax.set_ylabel("Mean system delay W (ms)")
        ax.grid(alpha=0.3)
        if zoom:
            ax.set_xlim(12.3, 14.2)
            ax.set_ylim(250, 750)
            ax.set_title("Zoom around the 400 ms threshold")
        else:
            ax.set_xlim(0, 15.5)
            ax.set_ylim(0, None)
            ax.set_title("Mean system delay vs arrival rate (C = 100 kbit/s, mean packet size 800 bytes)",
                         fontsize=10)
            ax.legend(fontsize=7.5, loc="upper left")
    fig.text(0.01, 0.01, "Simulation: 10,000 s horizon, 500 s warm-up, 10 replications per point; "
             "Student 95% CI on replication means. Complementary series shifted by "
             "+0.03 packets/s for readability. Source: results_sprint1/experiment_B_*.csv.", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(png_path, dpi=150)
    plt.close(fig)


def figure_occupancy(summary_path, png_path):
    summary = read_csv(summary_path)
    lam_th, _, L_th = _theory_curve(15.3)
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.plot(lam_th, L_th, color="black", lw=1.6, label="M/M/1 theory: L = ρ/(1 − ρ)")
    s = [row for row in summary if row["series"] == "main"]
    ax.errorbar([float(row["arrival_rate_pps"]) for row in s],
                [float(row["simulated_mean_number_in_system"]) for row in s],
                yerr=[float(row["mean_number_in_system_std"]) for row in s], fmt="o", color="tab:blue",
                capsize=4, label="Python simulation: mean ± std between replications")
    ax.set_xlabel("Arrival rate λ (packets/s)")
    ax.set_ylabel("Mean number of packets in system L (queue + service)")
    ax.set_title("Mean system occupancy vs arrival rate (10,000 s, 500 s warm-up)", fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(png_path, dpi=150)
    plt.close(fig)
