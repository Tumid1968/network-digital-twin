"""Report-sized figures, drawn ONLY from the verified CSV files of results_sprint1/ and results_sprint2/.

The figures in results_sprint*/ are wide (up to 15.6 in) and become unreadable when shrunk to a
page width. These versions use the same data at a printable size (6.5 in wide, 8-9 pt text).

Usage (from the project folder):
    .\\.venv\\Scripts\\python.exe deliverables\\build\\make_report_figures.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from simulator.aggregation import read_csv  # noqa: E402
from simulator.parameters import service_rate  # noqa: E402
from simulator.theory import mm1  # noqa: E402
from twin.models import ANALYTIC_MODEL, features, load, predict_ms  # noqa: E402

OUT = Path(__file__).resolve().parent / "figures"
S1, S2 = ROOT / "results_sprint1", ROOT / "results_sprint2"
plt.rcParams.update({"font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5, "legend.fontsize": 7.5,
                     "xtick.labelsize": 8, "ytick.labelsize": 8, "font.family": "DejaVu Sans"})
RED, BLUE, ORANGE, GREEN, GREY = "#C0392B", "#1F5F8B", "#E08E0B", "#2E8B57", "#7F7F7F"


def fig_validation():
    summary = read_csv(S1 / "experiment_B_summary.csv")
    mu = service_rate()
    lam = np.linspace(0.2, 15.3, 400)
    W = [mm1(l, mu)["W_s"] * 1000 for l in lam]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9), gridspec_kw={"width_ratios": [1.25, 1]})
    for ax, zoom in zip(axes, [False, True]):
        ax.plot(lam, W, color="black", lw=1.3, label="M/M/1 theory, W = 1/(μ − λ)")
        for series, colour, marker, label in [("main", BLUE, "o", "Simulation, main grid"),
                                              ("complementary", ORANGE, "s", "Simulation, extra points")]:
            s = [r for r in summary if r["series"] == series]
            shift = 0.03 if series == "complementary" else 0.0
            ax.errorbar([float(r["arrival_rate_pps"]) + shift for r in s], [float(r["simulated_mean_delay_ms"]) for r in s],
                        yerr=[float(r["delay_ci95_ms"]) for r in s], fmt=marker, ms=3.5, capsize=2.5, lw=1,
                        color=colour, label=label + " (mean ± 95% CI)")
        ax.axhline(400, color=RED, ls="--", lw=1, label="400 ms target")
        ax.set_xlabel("Arrival rate λ (packets/s)")
        ax.set_ylabel("Mean system delay W (ms)")
        ax.grid(alpha=0.3)
        if zoom:
            ax.set_xlim(12.3, 14.2)
            ax.set_ylim(280, 700)
            ax.axvline(13.125, color=RED, ls=":", lw=1)
            ax.set_title("(b) Zoom near 400 ms")
        else:
            ax.set_xlim(0, 15.5)
            ax.set_ylim(0, 2200)
            ax.set_title("(a) Load sweep, C = 100 kbit/s")
            ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_validation.png", dpi=220)
    plt.close(fig)


def fig_selection():
    sel = read_csv(S2 / "model_selection.csv")
    names = {"train_mean": "Naive: training mean", "LR1-normalized": "LR1, normalised (1, x)",
             "LR2-normalized": "LR2, normalised (+ cs²·x)", "LR3-normalized": "LR3, normalised (+ x² terms)",
             "LR2-ms": "LR2, raw ms target", "kNN1-normalized": "kNN k=1, normalised",
             "kNN3-normalized": "kNN k=3, normalised", "kNN5-normalized": "kNN k=5, normalised",
             "kNN1-ms": "kNN k=1, raw ms", "kNN3-ms": "kNN k=3, raw ms", "kNN5-ms": "kNN k=5, raw ms"}
    rows = [(names.get(s["variant"], "Analytic M/G/1 (reference)"), float(s["validation_MAE_ms"]),
             s["selected"] == "True", s["family"] in ("naive", "analytic")) for s in sel]
    fig, ax = plt.subplots(figsize=(6.5, 3.1))
    y = np.arange(len(rows))
    colours = [BLUE if sel_ else (GREY if ref else "#9DC3E6") for _, _, sel_, ref in rows]
    ax.barh(y, [r[1] for r in rows], color=colours)
    for i, (_, v, _, _) in enumerate(rows):
        ax.text(v * 1.08, i, f"{v:.1f}", va="center", fontsize=7.5)
    ax.set_yticks(y, [r[0] for r in rows])
    ax.set_xscale("log")
    ax.set_xlim(2, 600)
    ax.invert_yaxis()
    ax.set_xlabel("Validation MAE of the mean system delay (ms, log scale)")
    ax.grid(alpha=0.3, axis="x", which="both")
    fig.tight_layout()
    fig.savefig(OUT / "fig2_model_selection.png", dpi=220)
    plt.close(fig)


def fig_predicted_vs_simulated():
    pred = read_csv(S2 / "test_predictions.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.3))
    for ax, part, title in [(axes[0], "test_A", "(a) Test A: unseen 150 kbit/s link"),
                            (axes[1], "test_B", "(b) Test B: bursts of 4 packets")]:
        g = [r for r in pred if r["partition"] == part]
        W = np.array([float(r["sim_mean_delay_ms"]) for r in g])
        ax.fill_between([400, 3000], 30, 400, color=RED, alpha=0.08, label="Falsely reassuring region")
        ax.plot([30, 3000], [30, 3000], color="black", lw=0.9, label="Perfect prediction")
        ax.scatter(W, [float(r["pred_analytic_ms"]) for r in g], marker="^", s=16, color=GREEN,
                   label="Analytic M/G/1")
        ax.scatter(W, [float(r["pred_model_ms"]) for r in g], marker="o", s=11, color=BLUE,
                   label="Learned model (LR3)")
        ax.axhline(400, color=RED, ls="--", lw=0.9)
        ax.axvline(400, color=RED, ls="--", lw=0.9)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(30, 3000)
        ax.set_ylim(30, 3000)
        ax.set_xlabel("Simulated mean system delay (ms)")
        ax.set_ylabel("Predicted mean system delay (ms)")
        ax.set_title(title)
        ax.grid(alpha=0.3, which="both")
    axes[0].legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "fig3_predicted_vs_simulated.png", dpi=220)
    plt.close(fig)


def fig_capacity_planning():
    sizing = read_csv(S2 / "sizing_prediction.csv")
    ver = read_csv(S2 / "summary_sizing_verification.csv")
    model = load(S2 / "selected_model.json")
    fig, axes = plt.subplots(2, 2, figsize=(6.5, 5.0))
    panels = axes.flatten()
    for ax, d, letter in zip(panels, sizing, "abc"):
        C, dist = float(d["capacity_bps"]), d["packet_size_distribution"]
        lim = float(d["predicted_arrival_rate_limit_pps"])
        lam = np.linspace(lim - 1.2, lim + 1.0, 200)
        ax.plot(lam, [predict_ms(model, features(C, l, dist, "poisson")) for l in lam], color=BLUE, lw=1.4,
                label="Learned model (recorded before)")
        ax.plot(lam, [predict_ms(ANALYTIC_MODEL, features(C, l, dist, "poisson")) for l in lam], color=GREEN,
                lw=1, ls="-.", label="M/G/1 theory")
        g = [v for v in ver if v["packet_size_distribution"] == dist]
        ax.errorbar([float(v["arrival_rate_pps"]) for v in g], [float(v["sim_mean_delay_ms"]) for v in g],
                    yerr=[float(v["sim_delay_ci95_ms"]) for v in g], fmt="s", ms=3.5, color="black", capsize=2.5,
                    lw=1, label="Independent simulations (new seeds, ± 95% CI)")
        ax.axhline(400, color=RED, ls="--", lw=1, label="400 ms target")
        ax.axvline(lim, color=BLUE, ls=":", lw=1, label="Predicted limit")
        ax.set_ylim(200, 1000)
        ax.set_xlim(lam[0], lam[-1])
        ax.set_title(f"({letter}) {dist.capitalize()} sizes, limit {lim:.3f}", fontsize=8.5)
        ax.set_xlabel("Arrival rate λ (packets/s)")
        ax.set_ylabel("Mean system delay (ms)")
        ax.grid(alpha=0.3)
    handles, labels = panels[0].get_legend_handles_labels()
    panels[3].axis("off")
    panels[3].legend(handles, labels, loc="center", fontsize=8, frameon=False,
                     title="C = 150 kbit/s, Poisson arrivals", title_fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "fig4_capacity_planning.png", dpi=220)
    plt.close(fig)


def fig_burst_pair():
    pair = [r for r in read_csv(S2 / "test_B_paired.csv")
            if r["packet_size_distribution"] == "exponential" and abs(float(r["rho"]) - 0.70) < 1e-9][0]
    bars = [("Measured,\nPoisson arrivals", float(pair["poisson_sim_delay_ms"]), float(pair["poisson_ci95_ms"]), GREY),
            ("Measured,\nbursts of 4", float(pair["bursty_sim_delay_ms"]), float(pair["bursty_ci95_ms"]), RED),
            ("Learned model\n(both cases)", float(pair["model_pred_bursty_ms"]), 0, BLUE),
            ("Batch-arrival formula\n(after the fact)", float(pair["exact_MXG1_theory_ms"]), 0, "#BBBBBB")]
    fig, ax = plt.subplots(figsize=(6.5, 2.7))
    x = np.arange(len(bars))
    ax.bar(x, [b[1] for b in bars], yerr=[b[2] for b in bars], color=[b[3] for b in bars], capsize=4, width=0.6)
    for i, b in enumerate(bars):
        ax.text(i, b[1] + 18, f"{b[1]:.0f} ms", ha="center", fontsize=8.5, fontweight="bold")
    ax.axhline(400, color=RED, ls="--", lw=1)
    ax.text(3.45, 408, "400 ms target", color=RED, ha="right", fontsize=7.5)
    ax.set_xticks(x, [b[0] for b in bars])
    ax.set_ylabel("Mean system delay (ms)")
    ax.set_ylim(0, 640)
    ax.set_title("C = 100 kbit/s, ρ = 0.70 (λ = 10.94 packets/s), exponential packet sizes")
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(OUT / "fig5_burst_pair.png", dpi=220)
    plt.close(fig)


# ---------------------------------------------------------------- slide figures (large type)
def _slide_style():
    plt.rcParams.update({"font.size": 17, "axes.titlesize": 18, "axes.labelsize": 18, "legend.fontsize": 15,
                         "xtick.labelsize": 16, "ytick.labelsize": 16})


def slide_validation():
    summary = read_csv(S1 / "experiment_B_summary.csv")
    mu = service_rate()
    lam = np.linspace(0.2, 15.2, 300)
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    ax.plot(lam, [mm1(l, mu)["W_s"] * 1000 for l in lam], color="black", lw=2.5, label="M/M/1 theory")
    s = [r for r in summary if r["series"] == "main"]
    ax.errorbar([float(r["arrival_rate_pps"]) for r in s], [float(r["simulated_mean_delay_ms"]) for r in s],
                yerr=[float(r["delay_ci95_ms"]) for r in s], fmt="o", ms=10, capsize=5, lw=2, color=BLUE,
                label="Our simulator (10 runs each)")
    ax.axhline(400, color=RED, ls="--", lw=2.5, label="400 ms target")
    ax.set_xlim(0, 15.5)
    ax.set_ylim(0, 1000)
    ax.set_xlabel("Arrival rate λ (packets/s)")
    ax.set_ylabel("Mean delay (ms)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "slide_validation.png", dpi=200)
    plt.close(fig)


def slide_test_A():
    pred = [r for r in read_csv(S2 / "test_predictions.csv") if r["partition"] == "test_A"]
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    W = [float(r["sim_mean_delay_ms"]) for r in pred]
    ax.plot([0, 850], [0, 850], color="black", lw=1.8, label="Perfect prediction")
    ax.scatter(W, [float(r["pred_analytic_ms"]) for r in pred], marker="^", s=90, color=GREEN, label="Theory (M/G/1)")
    ax.scatter(W, [float(r["pred_model_ms"]) for r in pred], marker="o", s=60, color=BLUE, label="Learned model")
    ax.axhline(400, color=RED, ls="--", lw=2)
    ax.axvline(400, color=RED, ls="--", lw=2)
    ax.set_xlim(0, 850)
    ax.set_ylim(0, 850)
    ax.set_xlabel("Simulated mean delay (ms)")
    ax.set_ylabel("Predicted mean delay (ms)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "slide_test_A.png", dpi=200)
    plt.close(fig)


def slide_planning():
    d = [r for r in read_csv(S2 / "sizing_prediction.csv") if r["packet_size_distribution"] == "exponential"][0]
    ver = [v for v in read_csv(S2 / "summary_sizing_verification.csv") if v["packet_size_distribution"] == "exponential"]
    model = load(S2 / "selected_model.json")
    lim = float(d["predicted_arrival_rate_limit_pps"])
    lam = np.linspace(lim - 1.0, lim + 0.95, 200)
    fig, ax = plt.subplots(figsize=(7.0, 5.2))
    ax.plot(lam, [predict_ms(model, features(150000, l, "exponential", "poisson")) for l in lam], color=BLUE, lw=3,
            label="Prediction (recorded first)")
    ax.errorbar([float(v["arrival_rate_pps"]) for v in ver], [float(v["sim_mean_delay_ms"]) for v in ver],
                yerr=[float(v["sim_delay_ci95_ms"]) for v in ver], fmt="s", ms=10, capsize=6, lw=2, color="black",
                label="New simulations ± 95% CI")
    ax.axhline(400, color=RED, ls="--", lw=2.5, label="400 ms target")
    ax.axvline(lim, color=BLUE, ls=":", lw=2.5)
    ax.set_xlim(lam[0], lam[-1])
    ax.set_ylim(250, 650)
    ax.set_xlabel("Arrival rate λ (packets/s)")
    ax.set_ylabel("Mean delay (ms)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left", fontsize=14)
    fig.tight_layout()
    fig.savefig(OUT / "slide_planning.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig_validation()
    fig_selection()
    fig_predicted_vs_simulated()
    fig_capacity_planning()
    fig_burst_pair()
    _slide_style()
    slide_validation()
    slide_test_A()
    slide_planning()
    print("figures written to", OUT)
