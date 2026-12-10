"""Sprint 1 experiment plans A and B, documented seeds and summary tables.

Seed rule (all distinct, fixed before any run, none excluded):
    experiment A             : seed = 1000 + 100 * duration_index    + r
    experiment B main series : seed = 2000 + 100 * arrival_rate_index + r
    B complementary series   : seed = 3000 + 100 * arrival_rate_index + r
with r = 0 .. N_REPLICATIONS-1 and indices taken from the lists below.
"""

from .aggregation import summarize
from .fifo import simulate_replication
from .parameters import MAX_DELAY_S, TP_QUEUE_LIMIT, Scenario, service_rate
from .theory import mm1, mm1_threshold_arrival_rate

N_REPLICATIONS = 10

# Experiment A: lab-sheet experiment 1 (start from an empty system, no warm-up).
A_ARRIVAL_RATE = 10.0
A_DURATIONS_S = [10.0, 100.0, 1000.0, 10000.0]

# Experiment B: load sweep (lab-sheet points + 14 packets/s).
B_ARRIVAL_RATES = [1.0, 4.0, 7.0, 10.0, 13.0, 14.0, 15.0]
B_HORIZON_S = 10000.0
B_WARMUP_S = 500.0
# Complementary series, added to bracket the threshold (labelled as such).
C_ARRIVAL_RATES = [12.5, 12.75, 13.0, 13.125, 13.25, 13.5]

MU = service_rate()


def _seeds(base, index):
    return [base + 100 * index + r for r in range(N_REPLICATIONS)]


def _raw_row(experiment, series, scenario, seed, r, result):
    row = {"experiment": experiment, "series": series,
           "arrival_rate_pps": scenario.arrival_rate_pps, "horizon_s": scenario.horizon_s,
           "warmup_s": scenario.warmup_s, "replication": r, "seed": seed}
    row.update(result)
    row["mean_system_delay_W_ms"] = result["mean_system_delay_W_s"] * 1000
    return row


def run_A():
    rows = []
    for i, duration in enumerate(A_DURATIONS_S):
        scenario = Scenario(arrival_rate_pps=A_ARRIVAL_RATE, horizon_s=duration, warmup_s=0.0)
        for r, seed in enumerate(_seeds(1000, i)):
            rows.append(_raw_row("A", "main", scenario, seed, r, simulate_replication(scenario, seed)))
    return rows


def run_B():
    rows = []
    for base, series, rates in [(2000, "main", B_ARRIVAL_RATES),
                                (3000, "complementary", C_ARRIVAL_RATES)]:
        for i, lam in enumerate(rates):
            scenario = Scenario(arrival_rate_pps=lam, horizon_s=B_HORIZON_S, warmup_s=B_WARMUP_S)
            for r, seed in enumerate(_seeds(base, i)):
                rows.append(_raw_row("B", series, scenario, seed, r, simulate_replication(scenario, seed)))
    return rows


def _values(rows, key):
    return [float(row[key]) for row in rows]


def summary_A(raw):
    """One theory row, then one row per duration (mean, std, 95% CI over replications)."""
    th = mm1(A_ARRIVAL_RATE, MU)
    table = [{"row": "M/M/1 steady-state theory", "duration_s": "", "n_replications": "",
              "utilization_mean": th["rho"], "utilization_std": "",
              "mean_number_in_system_mean": th["L"], "mean_number_in_system_std": "",
              "mean_system_delay_ms": th["W_s"] * 1000, "mean_system_delay_std_ms": "",
              "mean_system_delay_ci95_ms": "", "delay_min_replication_ms": "", "delay_max_replication_ms": "",
              "relative_delay_error_pct": "", "max_system_occupancy_incl_service": ""}]
    for duration in A_DURATIONS_S:
        group = [row for row in raw if float(row["horizon_s"]) == duration]
        u = summarize(_values(group, "utilization"))
        L = summarize(_values(group, "mean_number_in_system_L"))
        W = summarize(_values(group, "mean_system_delay_W_ms"))
        table.append({
            "row": f"Simulation {duration:g} s", "duration_s": duration, "n_replications": W["n"],
            "utilization_mean": u["mean"], "utilization_std": u["std"],
            "mean_number_in_system_mean": L["mean"], "mean_number_in_system_std": L["std"],
            "mean_system_delay_ms": W["mean"], "mean_system_delay_std_ms": W["std"],
            "mean_system_delay_ci95_ms": W["ci95"], "delay_min_replication_ms": W["min"],
            "delay_max_replication_ms": W["max"],
            "relative_delay_error_pct": 100 * (W["mean"] / (th["W_s"] * 1000) - 1),
            "max_system_occupancy_incl_service": max(int(row["max_system_occupancy_incl_service"]) for row in group),
        })
    return table


def summary_B(raw):
    table = []
    for series, rates in [("main", B_ARRIVAL_RATES), ("complementary", C_ARRIVAL_RATES)]:
        for lam in rates:
            group = [row for row in raw if row["series"] == series and float(row["arrival_rate_pps"]) == lam]
            th = mm1(lam, MU)
            W = summarize(_values(group, "mean_system_delay_W_ms"))
            L = summarize(_values(group, "mean_number_in_system_L"))
            u = summarize(_values(group, "utilization"))
            W_th_ms = th["W_s"] * 1000 if th else None
            low, high = W["mean"] - W["ci95"], W["mean"] + W["ci95"]
            if high < MAX_DELAY_S * 1000:
                ci_position = "below 400 ms (entire 95% CI)"
            elif low > MAX_DELAY_S * 1000:
                ci_position = "above 400 ms (entire 95% CI)"
            else:
                ci_position = "undetermined (95% CI contains 400 ms)"
            occupancy = max(int(row["max_system_occupancy_incl_service"]) for row in group)
            table.append({
                "series": series, "arrival_rate_pps": lam, "offered_load_rho": lam / MU,
                "n_replications": W["n"],
                "theoretical_delay_ms": W_th_ms if th else "unstable",
                "simulated_mean_delay_ms": W["mean"], "delay_std_ms": W["std"],
                "delay_ci95_ms": W["ci95"], "delay_min_replication_ms": W["min"], "delay_max_replication_ms": W["max"],
                "relative_error_pct": 100 * (W["mean"] / W_th_ms - 1) if th else "",
                "theory_vs_400ms": ("below" if W_th_ms < 400 else "above") if th else "unstable",
                "simulated_mean_vs_400ms": "below" if W["mean"] < 400 else "above",
                "simulated_ci95_vs_400ms": ci_position,
                "theoretical_mean_number_in_system": th["L"] if th else "unstable",
                "simulated_mean_number_in_system": L["mean"], "mean_number_in_system_std": L["std"],
                "simulated_utilization_mean": u["mean"],
                "max_system_occupancy_incl_service": occupancy,
                "tp_queue_limit_reached": occupancy >= TP_QUEUE_LIMIT,
            })
    return table


def threshold_400ms(summary_b):
    """The three distinct results requested around 400 ms."""
    lam_th = mm1_threshold_arrival_rate(MU, MAX_DELAY_S)
    main = [row for row in summary_b if row["series"] == "main"]
    below = [row["arrival_rate_pps"] for row in main if row["simulated_mean_delay_ms"] < 400]
    above = [row["arrival_rate_pps"] for row in main if row["simulated_mean_delay_ms"] >= 400]
    every = sorted(summary_b, key=lambda row: row["arrival_rate_pps"])
    below_ci = [row["arrival_rate_pps"] for row in every if row["simulated_ci95_vs_400ms"].startswith("below")]
    above_ci = [row["arrival_rate_pps"] for row in every if row["simulated_ci95_vs_400ms"].startswith("above")]
    undetermined = sorted({row["arrival_rate_pps"] for row in every
                           if row["simulated_ci95_vs_400ms"].startswith("undetermined")})
    return [
        {"result": "1. Theoretical M/M/1 threshold (W = 400 ms)", "source": "theory",
         "value": lam_th, "comment": "lambda* = mu - 1/0.4 ; W < 400 ms iff lambda < lambda*"},
        {"result": "2. Largest main-grid lambda with simulated mean delay < 400 ms",
         "source": "Python simulation", "value": max(below) if below else "",
         "comment": f"first grid lambda above: {min(above) if above else 'none'}"},
        {"result": "3a. Largest lambda (all series) whose 95% CI lies entirely below 400 ms",
         "source": "Python simulation", "value": max(below_ci) if below_ci else "",
         "comment": "Student 95% CI on replication means"},
        {"result": "3b. Smallest lambda (all series) whose 95% CI lies entirely above 400 ms",
         "source": "Python simulation", "value": min(above_ci) if above_ci else "",
         "comment": "Student 95% CI on replication means"},
        {"result": "3c. Lambdas whose 95% CI contains 400 ms (uncertainty zone)",
         "source": "Python simulation", "value": " ; ".join(f"{x:g}" for x in undetermined),
         "comment": "the experimental threshold cannot be separated from these points"},
    ]
