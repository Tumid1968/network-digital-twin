"""Sprint 2 entry point: network digital twin predicting the mean system delay.

Usage (PowerShell, from the project folder):
    .\\.venv\\Scripts\\python.exe run_sprint2.py

Enforced order (each step only uses what precedes it):
  1. frozen manifest (train, validation, tests A and B, sensitivity) + partition check
  2. simulation of train + validation
  3. fit of the candidates on train, selection on validation, model FREEZE
     (SHA-256 recorded; no test measurement exists at that moment)
  4. simulation of tests A, B and of the sensitivity scenarios
  5. predictions and metrics
  6. capacity planning: PREDICTED arrival-rate limit recorded, then verification
     simulations with new seeds
  7. figures (from the CSV files) and deliverable checks
Sprint 1 results (results_sprint1/) and the provenance records (provenance/) are not touched.
"""

import hashlib
import os
import platform
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import matplotlib
import numpy as np

from simulator.aggregation import read_csv, write_csv
from twin import evaluation as ev
from twin import execution, models, plan
from twin.figures import figure_capacity_planning, figure_model_selection, figure_predicted_vs_simulated

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results_sprint2"
PLANNING_CAPACITY = 150_000
VERIFICATION_OFFSETS_PPS = [-0.8, -0.4, -0.2, 0.0, 0.2, 0.4, 0.8]
METHODS = ["naive", "analytic", "model"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def learning_rows(summary_rows):
    return [{"v": ev.features_of(s), "W_ms": float(s["sim_mean_delay_ms"]), "config_id": s["config_id"]}
            for s in summary_rows]


def simulate_and_summarize(configs, raw_name, summary_name):
    write_csv(OUTPUT / raw_name, execution.run(configs))
    summary = execution.summary(configs, read_csv(OUTPUT / raw_name))   # summary from the CSV read back
    write_csv(OUTPUT / summary_name, summary)
    return read_csv(OUTPUT / summary_name)


def main():
    t0 = time.perf_counter()
    durations = {}
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)          # the whole Sprint 2 folder is regenerated (no pre-existing test measurement)
    OUTPUT.mkdir()
    log = []

    def note(text):
        line = f"[{datetime.now().isoformat(timespec='seconds')}] {text}"
        log.append(line)
        print(line)

    # 1. Frozen manifest -----------------------------------------------------------
    write_csv(OUTPUT / "configuration_manifest.csv", plan.initial_manifest())
    manifest = read_csv(OUTPUT / "configuration_manifest.csv")
    problems = plan.check_partitions(manifest)
    if problems:
        raise SystemExit("Inconsistent partitions:\n" + "\n".join(problems))
    note(f"Manifest frozen: {len(manifest)} configurations, sha256 {sha256(OUTPUT / 'configuration_manifest.csv')}")

    by_partition = {p: [c for c in manifest if c["partition"] == p] for p in plan.SEED_BASES}

    # 2. Train + validation -----------------------------------------------------------
    t = time.perf_counter()
    summary_tv = simulate_and_summarize(by_partition["train"] + by_partition["validation"],
                                        "raw_train_validation.csv", "summary_train_validation.csv")
    durations["train+validation simulation"] = time.perf_counter() - t
    train = learning_rows([s for s in summary_tv if s["partition"] == "train"])
    valid = learning_rows([s for s in summary_tv if s["partition"] == "validation"])

    # 3. Selection and freeze ---------------------------------------------------------
    naive = models.naive_model(train)
    selection = []
    candidates = models.candidates(train)
    for m in [naive, models.ANALYTIC_MODEL] + candidates:
        selection.append({"family": m["family"], "variant": m["variant"], "target": m["target"],
                          "train_MAE_ms": models.mae(m, train), "validation_MAE_ms": models.mae(m, valid),
                          "selected": False})
    learned = [s for s in selection if s["family"] in ("linear_regression", "knn")]
    best = min(learned, key=lambda s: s["validation_MAE_ms"])      # first one in case of a tie (simplest)
    best["selected"] = True
    write_csv(OUTPUT / "model_selection.csv", selection)
    model = next(m for m in candidates if m["variant"] == best["variant"])
    model["trained_on"] = "train partition only (configuration means, equal weight)"
    model["selected_on"] = f"validation MAE = {best['validation_MAE_ms']:.3f} ms"
    model["training_domain"] = {"rho_min": min(r["v"]["rho"] for r in train), "rho_max": max(r["v"]["rho"] for r in train),
                                "capacities_bps": sorted({r["v"]["capacity_bps"] for r in train}),
                                "cs2": sorted({r["v"]["cs2"] for r in train}), "burst_size": [1],
                                "mean_packet_size_bits": [6400.0]}
    models.save(model, OUTPUT / "selected_model.json")
    models.save(naive, OUTPUT / "naive_model.json")
    existing_test_files = [p.name for p in OUTPUT.glob("*test*")] + [p.name for p in OUTPUT.glob("*verification*")]
    note(f"Model FROZEN: {model['variant']} ; sha256 selected_model.json = {sha256(OUTPUT / 'selected_model.json')} ; "
         f"test files present at freeze time: {existing_test_files or 'none'}")

    # 4. Tests A, B and sensitivity ---------------------------------------------------
    t = time.perf_counter()
    summary_tests = simulate_and_summarize(by_partition["test_A"] + by_partition["test_B"] + by_partition["sensitivity"],
                                           "raw_tests.csv", "summary_tests.csv")
    durations["tests A, B, sensitivity simulation"] = time.perf_counter() - t

    # 5. Predictions and metrics ------------------------------------------------------
    model = models.load(OUTPUT / "selected_model.json")       # the frozen file is what gets evaluated
    methods = [("naive", naive), ("analytic", models.ANALYTIC_MODEL), ("model", model)]
    pred_tests = ev.predictions([s for s in summary_tests if s["partition"] in ("test_A", "test_B")], methods)
    write_csv(OUTPUT / "test_predictions.csv", pred_tests)
    pred_valid = ev.predictions([s for s in summary_tv if s["partition"] == "validation"], methods)
    write_csv(OUTPUT / "validation_predictions.csv", pred_valid)
    write_csv(OUTPUT / "metrics.csv", ev.metrics(read_csv(OUTPUT / "validation_predictions.csv")
                                                 + read_csv(OUTPUT / "test_predictions.csv"), METHODS))
    write_csv(OUTPUT / "test_B_paired.csv",
              ev.paired_test_B([r for r in read_csv(OUTPUT / "test_predictions.csv") if r["partition"] == "test_B"],
                               summary_tv, model))
    references = {c["config_id"]: c["reference_partition"] for c in by_partition["sensitivity"]}
    write_csv(OUTPUT / "sensitivity.csv",
              ev.sensitivity([s for s in summary_tests if s["partition"] == "sensitivity"], summary_tv + summary_tests,
                             references))

    # 6. Capacity planning: prediction recorded BEFORE the verification simulations
    sizing = []
    for dist in plan.DISTRIBUTIONS:
        r = models.find_arrival_rate_limit(model, PLANNING_CAPACITY, dist, "poisson")
        th = models.find_arrival_rate_limit(models.ANALYTIC_MODEL, PLANNING_CAPACITY, dist, "poisson")
        sizing.append({"capacity_bps": PLANNING_CAPACITY, "packet_size_distribution": dist, "arrival_process": "poisson",
                       "predicted_arrival_rate_limit_pps": r["arrival_rate_limit_pps"],
                       "predicted_rho_limit": r["arrival_rate_limit_pps"] * 6400 / PLANNING_CAPACITY,
                       "search_step_pps": r["step_pps"], "threshold_crossings": r["crossings"],
                       "predicted_curve_increasing": r["predicted_curve_increasing"],
                       "crosses_before_saturation": r["crosses_before_saturation"],
                       "theoretical_arrival_rate_limit_pps": th["arrival_rate_limit_pps"],
                       "model_sha256": sha256(OUTPUT / "selected_model.json"),
                       "timestamp": datetime.now().isoformat(timespec="seconds")})
    write_csv(OUTPUT / "sizing_prediction.csv", sizing)
    note("Predicted arrival-rate limits recorded: "
         + ", ".join(f"{d['packet_size_distribution']} {d['predicted_arrival_rate_limit_pps']:.3f} packets/s" for d in sizing))

    verification = []
    for d in sizing:
        rates = [d["predicted_arrival_rate_limit_pps"] + x for x in VERIFICATION_OFFSETS_PPS]
        verification += plan.verification_configs(len(verification), PLANNING_CAPACITY,
                                                  d["packet_size_distribution"], rates)
    write_csv(OUTPUT / "sizing_verification_manifest.csv", verification)
    verification = read_csv(OUTPUT / "sizing_verification_manifest.csv")
    problems = plan.check_partitions(manifest + verification)
    if problems:
        raise SystemExit("Inconsistent partitions after adding the verification:\n" + "\n".join(problems))
    t = time.perf_counter()
    summary_ver = simulate_and_summarize(verification, "raw_sizing_verification.csv", "summary_sizing_verification.csv")
    durations["sizing verification simulation"] = time.perf_counter() - t
    result = []
    for d in read_csv(OUTPUT / "sizing_prediction.csv"):
        g = sorted([s for s in summary_ver if s["packet_size_distribution"] == d["packet_size_distribution"]],
                   key=lambda s: float(s["arrival_rate_pps"]))
        lam = float(d["predicted_arrival_rate_limit_pps"])
        below = [float(s["arrival_rate_pps"]) for s in g if s["ci95_position_vs_400ms"] == "below 400 ms"]
        above = [float(s["arrival_rate_pps"]) for s in g if s["ci95_position_vs_400ms"] == "above 400 ms"]
        undetermined = [float(s["arrival_rate_pps"]) for s in g if s["ci95_position_vs_400ms"].startswith("undetermined")]
        means = [float(s["sim_mean_delay_ms"]) for s in g]
        consistent = all(x < lam for x in below) and all(x > lam for x in above) if (below or above) else False
        result.append({
            "packet_size_distribution": d["packet_size_distribution"], "predicted_arrival_rate_limit_pps": lam,
            "theoretical_arrival_rate_limit_pps": float(d["theoretical_arrival_rate_limit_pps"]),
            "verification_step_pps": 0.2,
            "largest_rate_ci95_below_400": max(below) if below else "",
            "smallest_rate_ci95_above_400": min(above) if above else "",
            "undetermined_rates": " ; ".join(f"{x:.3f}" for x in undetermined),
            "measured_crossing_interval_pps": (f"]{max(below):.3f} ; {min(above):.3f}["
                                               if below and above else "not bracketed"),
            "prediction_inside_measured_interval": bool(below and above and max(below) < lam < min(above)),
            "classification_consistent_with_prediction": consistent,
            "simulated_means_increasing": all(b > a for a, b in zip(means, means[1:])),
        })
    write_csv(OUTPUT / "sizing_result.csv", result)

    # 7. Figures from the CSV files -----------------------------------------------------
    figure_predicted_vs_simulated(OUTPUT / "test_predictions.csv", OUTPUT / "fig_predicted_vs_simulated.png")
    figure_capacity_planning(OUTPUT / "sizing_prediction.csv", OUTPUT / "summary_sizing_verification.csv",
                             OUTPUT / "test_predictions.csv", OUTPUT / "selected_model.json",
                             OUTPUT / "fig_capacity_planning_150k.png")
    figure_model_selection(OUTPUT / "model_selection.csv", OUTPUT / "fig_model_selection.png")

    total = time.perf_counter() - t0
    packets = sum(int(row["packets_total"]) for name in ["raw_train_validation.csv", "raw_tests.csv",
                                                         "raw_sizing_verification.csv"]
                  for row in read_csv(OUTPUT / name))
    (OUTPUT / "freeze_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    (OUTPUT / "run_info_sprint2.txt").write_text(
        f"python={platform.python_version()}\nnumpy={np.__version__}\nmatplotlib={matplotlib.__version__}\n"
        f"platform={platform.platform()}\nprocesses={os.cpu_count()}\n"
        + "".join(f"duration_{k.replace(' ', '_')}_s={v:.1f}\n" for k, v in durations.items())
        + f"simulated_packets={packets}\ntotal_internal_duration_s={total:.1f}\n", encoding="utf-8")
    print(f"Sprint 2 finished in {total:.1f} s ({packets / 1e6:.0f} M packets simulated). Checks:")
    from verify_sprint2 import verify
    return verify(OUTPUT)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
