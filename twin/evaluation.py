"""Test predictions, metrics, paired Test B analysis and sensitivity analysis.

Sign convention: error = prediction - simulated mean.
    error > 0: the model OVERESTIMATES the delay (pessimistic);
    error < 0: it UNDERESTIMATES it (optimistic, potentially "falsely reassuring").
Every configuration has the same weight in every mean.
"""

import numpy as np

from .models import ANALYTIC_MODEL, features, mxg1_W_s, predict_ms

LOAD_BANDS = [("low (rho < 0.6)", 0.0, 0.6), ("intermediate (0.6 <= rho < 0.85)", 0.6, 0.85),
              ("high (rho >= 0.85)", 0.85, 1.0)]


def features_of(row):
    return features(float(row["capacity_bps"]), float(row["arrival_rate_pps"]), row["packet_size_distribution"],
                    row["arrival_process"])


def predictions(summary_rows, methods):
    """methods: list of (name, model). One row per configuration with every prediction."""
    rows = []
    for s in summary_rows:
        v = features_of(s)
        W, ci = float(s["sim_mean_delay_ms"]), float(s["sim_delay_ci95_ms"])
        row = {k: s[k] for k in ["config_id", "partition", "capacity_bps", "arrival_rate_pps", "rho",
                                 "packet_size_distribution", "cs2", "arrival_process", "burst_size",
                                 "n_replications"]}
        row.update({"sim_mean_delay_ms": W, "sim_delay_ci95_ms": ci, "sim_delay_std_ms": float(s["sim_delay_std_ms"]),
                    "ci95_position_vs_400ms": s["ci95_position_vs_400ms"]})
        for name, model in methods:
            p = predict_ms(model, v)
            row[f"pred_{name}_ms"] = p
            row[f"error_{name}_ms"] = p - W
            row[f"decision_{name}"] = "accept (<400)" if p < 400 else "reject (>=400)"
        rows.append(row)
    return rows


def _band(rho):
    for name, a, b in LOAD_BANDS:
        if a <= rho < b:
            return name
    raise ValueError(rho)


def metrics(prediction_rows, method_names):
    """MAE, bias, relative error, false reassurances and false alarms per partition and load band."""
    out = []
    partitions = sorted({row["partition"] for row in prediction_rows})
    for partition in partitions:
        for band in ["all"] + [b[0] for b in LOAD_BANDS]:
            g = [row for row in prediction_rows if row["partition"] == partition
                 and (band == "all" or _band(float(row["rho"])) == band)]
            if not g:
                continue
            for name in method_names:
                e = np.array([float(row[f"error_{name}_ms"]) for row in g])
                W = np.array([float(row["sim_mean_delay_ms"]) for row in g])
                p = np.array([float(row[f"pred_{name}_ms"]) for row in g])
                ci = np.array([float(row["sim_delay_ci95_ms"]) for row in g])
                false_reassurance = (p < 400) & (W > 400)
                clear_false_reassurance = false_reassurance & (W - ci > 400)
                false_alarm = (p >= 400) & (W < 400)
                clear_false_alarm = false_alarm & (W + ci < 400)
                out.append({
                    "partition": partition, "load_band": band, "method": name, "n_configurations": len(g),
                    "MAE_ms": float(np.mean(np.abs(e))), "mean_bias_ms": float(np.mean(e)),
                    "mean_abs_relative_error_pct": float(np.mean(np.abs(e) / W) * 100),
                    "max_abs_error_ms": float(np.max(np.abs(e))),
                    "false_reassurances": int(false_reassurance.sum()),
                    "of_which_ci95_entirely_above": int(clear_false_reassurance.sum()),
                    "false_alarms": int(false_alarm.sum()), "of_which_ci95_entirely_below": int(clear_false_alarm.sum()),
                    "configs_ci95_overlapping_400ms": int(((W - ci <= 400) & (W + ci >= 400)).sum()),
                })
    return out


def paired_test_B(pred_B, poisson_summary, model):
    """Each bursty configuration against its Poisson twin (same C, packet-size distribution, rho)."""
    index = {(int(float(s["capacity_bps"])), s["packet_size_distribution"], round(float(s["rho"]), 6)): s
             for s in poisson_summary if s["arrival_process"] == "poisson"}
    rows = []
    for row in pred_B:
        key = (int(float(row["capacity_bps"])), row["packet_size_distribution"], round(float(row["rho"]), 6))
        twin_row = index[key]
        v_burst, v_poisson = features_of(row), features_of(twin_row)
        W_burst, W_poisson = float(row["sim_mean_delay_ms"]), float(twin_row["sim_mean_delay_ms"])
        exact = 1000 * mxg1_W_s(v_burst)
        rows.append({
            "bursty_config_id": row["config_id"], "poisson_twin_config_id": twin_row["config_id"],
            "twin_partition": twin_row["partition"], "packet_size_distribution": row["packet_size_distribution"],
            "rho": float(row["rho"]),
            "bursty_sim_delay_ms": W_burst, "bursty_ci95_ms": float(row["sim_delay_ci95_ms"]),
            "poisson_sim_delay_ms": W_poisson, "poisson_ci95_ms": float(twin_row["sim_delay_ci95_ms"]),
            "burst_effect_ms": W_burst - W_poisson, "bursty_to_poisson_ratio": W_burst / W_poisson,
            "model_pred_bursty_ms": predict_ms(model, v_burst), "model_pred_twin_ms": predict_ms(model, v_poisson),
            "prediction_identical_to_twin": predict_ms(model, v_burst) == predict_ms(model, v_poisson),
            "exact_MXG1_theory_ms": exact, "sim_vs_MXG1_pct": 100 * (W_burst / exact - 1),
            "MG1_theory_ignoring_bursts_ms": predict_ms(ANALYTIC_MODEL, v_burst),
        })
    return rows


def sensitivity(long_summary, reference_summary, references):
    """Compare each long scenario (x4) with the same configuration at standard duration.

    references: {config_id of the long scenario: partition of the standard configuration}.
    """
    rows = []
    for s in long_summary:
        ref = [r for r in reference_summary if r["partition"] == references[s["config_id"]]
               and int(float(r["capacity_bps"])) == int(float(s["capacity_bps"]))
               and r["packet_size_distribution"] == s["packet_size_distribution"]
               and r["arrival_process"] == s["arrival_process"] and abs(float(r["rho"]) - float(s["rho"])) < 1e-9]
        if len(ref) != 1:
            raise ValueError(f"reference not found for {s['config_id']}")
        r = ref[0]
        Wr, cir, Ws, cis = (float(r["sim_mean_delay_ms"]), float(r["sim_delay_ci95_ms"]),
                            float(s["sim_mean_delay_ms"]), float(s["sim_delay_ci95_ms"]))
        rows.append({
            "long_config_id": s["config_id"], "standard_config_id": r["config_id"],
            "capacity_bps": s["capacity_bps"], "packet_size_distribution": s["packet_size_distribution"],
            "arrival_process": s["arrival_process"],
            "rho": float(s["rho"]), "standard_delay_ms": Wr, "standard_ci95_ms": cir, "standard_n": r["n_replications"],
            "long_x4_delay_ms": Ws, "long_ci95_ms": cis, "long_n": s["n_replications"],
            "difference_ms": Ws - Wr, "relative_difference_pct": 100 * (Ws / Wr - 1),
            "ci95_overlap": (Wr - cir <= Ws + cis) and (Ws - cis <= Wr + cir),
            "standard_position_vs_400": r["ci95_position_vs_400ms"], "long_position_vs_400": s["ci95_position_vs_400ms"],
            "400ms_conclusion_changes": r["ci95_position_vs_400ms"] != s["ci95_position_vs_400ms"],
        })
    return rows
