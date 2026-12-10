"""Sprint 2 figures, drawn ONLY from the CSV files delivered in results_sprint2/."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np                 # noqa: E402

from simulator.aggregation import read_csv  # noqa: E402

from .models import ANALYTIC_MODEL, features, load, predict_ms  # noqa: E402

METHODS = [("naive", "Naive reference (training mean)", "tab:gray", "x"),
           ("analytic", "Analytic reference M/G/1 (M/M/1, M/D/1)", "tab:green", "^"),
           ("model", "Selected learned model", "tab:blue", "o")]


def figure_predicted_vs_simulated(prediction_path, png_path):
    pred = read_csv(prediction_path)
    fig, axes = plt.subplots(1, 2, figsize=(13, 6))
    for ax, partition, title in [(axes[0], "test_A", "Test A: unseen capacity (150 kbit/s, Poisson arrivals)"),
                                 (axes[1], "test_B", "Test B: bursty arrivals (100 kbit/s, bursts of 4 packets)")]:
        g = [row for row in pred if row["partition"] == partition]
        W = np.array([float(row["sim_mean_delay_ms"]) for row in g])
        ci = np.array([float(row["sim_delay_ci95_ms"]) for row in g])
        for name, label, colour, marker in METHODS:
            p = np.array([float(row[f"pred_{name}_ms"]) for row in g])
            ax.errorbar(W, p, xerr=ci, fmt=marker, color=colour, ms=5, capsize=2, lw=0.8, alpha=0.85,
                        label=label)
        bounds = [30, 8000]
        ax.plot(bounds, bounds, color="black", lw=1, label="Perfect prediction (y = x)")
        ax.axhline(400, color="tab:red", ls="--", lw=1)
        ax.axvline(400, color="tab:red", ls="--", lw=1, label="400 ms threshold")
        ax.fill_between([400, bounds[1]], bounds[0], 400, color="tab:red", alpha=0.07,
                        label="Falsely reassuring region")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(*bounds)
        ax.set_ylim(*bounds)
        ax.set_xlabel("SIMULATED mean system delay (ms) ± 95% CI")
        ax.set_ylabel("PREDICTED mean system delay (ms)")
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.3, which="both")
        ax.legend(fontsize=7, loc="upper left")
    fig.text(0.01, 0.01, "Logarithmic scales. One point per configuration (10 replications). "
             "Source: results_sprint2/test_predictions.csv", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(png_path, dpi=150)
    plt.close(fig)


def figure_capacity_planning(sizing_path, verification_path, prediction_path, model_path, png_path):
    sizing = read_csv(sizing_path)
    verification = read_csv(verification_path)
    tests = [row for row in read_csv(prediction_path) if row["partition"] == "test_A"]
    model = load(model_path)
    fig, axes = plt.subplots(1, len(sizing), figsize=(5.2 * len(sizing), 5.2), squeeze=False)
    for ax, d in zip(axes[0], sizing):
        C, dist = float(d["capacity_bps"]), d["packet_size_distribution"]
        lam_lim = float(d["predicted_arrival_rate_limit_pps"])
        rates = np.linspace(lam_lim - 2.5, min(lam_lim + 2.0, C / 6400 * 0.99), 300)
        ax.plot(rates, [predict_ms(model, features(C, r, dist, "poisson")) for r in rates],
                color="tab:blue", lw=1.6, label="Learned model (prediction)")
        ax.plot(rates, [predict_ms(ANALYTIC_MODEL, features(C, r, dist, "poisson")) for r in rates],
                color="tab:green", lw=1, ls="-.", label="M/G/1 theory")
        g = [v for v in verification if v["packet_size_distribution"] == dist]
        ax.errorbar([float(v["arrival_rate_pps"]) for v in g], [float(v["sim_mean_delay_ms"]) for v in g],
                    yerr=[float(v["sim_delay_ci95_ms"]) for v in g], fmt="s", color="black", capsize=4, ms=5,
                    label="Verification simulations (new seeds) ± 95% CI")
        t = [row for row in tests if row["packet_size_distribution"] == dist]
        ax.errorbar([float(row["arrival_rate_pps"]) for row in t], [float(row["sim_mean_delay_ms"]) for row in t],
                    yerr=[float(row["sim_delay_ci95_ms"]) for row in t], fmt="o", color="tab:gray", alpha=0.5, ms=4,
                    capsize=2, label="Test A (same capacity)")
        ax.axhline(400, color="tab:red", ls="--", lw=1.2, label="400 ms constraint")
        ax.axvline(lam_lim, color="tab:blue", ls=":", lw=1.2,
                   label=f"Predicted arrival-rate limit {lam_lim:.3f} packets/s")
        ax.set_xlim(rates[0], rates[-1])
        ax.set_ylim(150, 1050)
        ax.set_xlabel("Arrival rate λ (packets/s)")
        ax.set_ylabel("Mean system delay W (ms)")
        ax.set_title(f"C = {C / 1000:g} kbit/s, {dist} packet sizes", fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6.5, loc="upper left")
    fig.text(0.01, 0.01, "Source: results_sprint2/sizing_prediction.csv, summary_sizing_verification.csv, "
             "test_predictions.csv, selected_model.json", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(png_path, dpi=150)
    plt.close(fig)


def figure_model_selection(selection_path, png_path):
    selection = read_csv(selection_path)
    fig, ax = plt.subplots(figsize=(11, 5))
    names = [s["variant"] for s in selection]
    mae = [float(s["validation_MAE_ms"]) for s in selection]
    colours = ["tab:blue" if s["selected"] == "True" else
               ("tab:gray" if s["family"] in ("naive", "analytic") else "tab:cyan") for s in selection]
    ax.barh(names, mae, color=colours)
    ax.set_xscale("log")
    ax.set_xlabel("Validation MAE of the mean system delay (ms, log scale)")
    ax.set_title("Model selection on the validation partition — dark blue: selected; grey: references",
                 fontsize=10)
    ax.invert_yaxis()
    ax.grid(alpha=0.3, axis="x", which="both")
    fig.tight_layout()
    fig.savefig(png_path, dpi=150)
    plt.close(fig)
