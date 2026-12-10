"""Running the replications (in parallel) and summarising each configuration.

Replications are independent (one seed each): they are spread over the CPU cores.
Results are returned in manifest order, so the CSV files depend neither on the number
of cores nor on the order in which computations finish.
"""

import os
from concurrent.futures import ProcessPoolExecutor

from simulator.aggregation import summarize

from .profiles import simulate

CONFIG_FIELDS = ["config_id", "partition", "capacity_bps", "arrival_rate_pps", "rho", "packet_size_distribution",
                 "cs2", "arrival_process", "burst_size", "horizon_s", "warmup_s"]


def _task(args):
    config, r, seed = args
    m = simulate(config, seed)
    row = {k: config[k] for k in CONFIG_FIELDS}
    row.update({"replication": r, "seed": seed})
    row.update(m)
    row["mean_system_delay_W_ms"] = m["mean_system_delay_W_s"] * 1000
    return row


def run(configs, processes=None):
    tasks = [(c, r, int(s)) for c in configs for r, s in enumerate(str(c["seeds"]).split(";"))]
    if not tasks:
        return []
    with ProcessPoolExecutor(max_workers=processes or os.cpu_count()) as pool:
        return list(pool.map(_task, tasks, chunksize=4))


def summary(configs, raw):
    """One row per configuration: mean, std and Student 95% CI of the mean system delay."""
    rows = []
    for c in configs:
        g = [row for row in raw if row["config_id"] == c["config_id"]]
        if len(g) != int(c["n_replications"]):
            raise ValueError(f"{c['config_id']}: {len(g)} replications instead of {c['n_replications']}")
        W = summarize([float(row["mean_system_delay_W_ms"]) for row in g])
        rate = summarize([float(row["observed_arrival_rate_pps"]) for row in g])
        low, high = W["mean"] - W["ci95"], W["mean"] + W["ci95"]
        position = ("below 400 ms" if high < 400 else "above 400 ms" if low > 400
                    else "undetermined (95% CI contains 400 ms)")
        out = {k: c[k] for k in CONFIG_FIELDS}
        out.update({
            "n_replications": W["n"], "sim_mean_delay_ms": W["mean"], "sim_delay_std_ms": W["std"],
            "sim_delay_ci95_ms": W["ci95"], "sim_delay_min_ms": W["min"], "sim_delay_max_ms": W["max"],
            "ci95_position_vs_400ms": position,
            "observed_arrival_rate_mean_pps": rate["mean"],
            "arrival_rate_relative_error_pct": 100 * (rate["mean"] / float(c["arrival_rate_pps"]) - 1),
            "mean_number_in_system": sum(float(row["mean_number_in_system_L"]) for row in g) / len(g),
            "utilization_mean": sum(float(row["utilization"]) for row in g) / len(g),
            "measured_mean_packet_size_bits": sum(float(row["mean_packet_size_bits"]) for row in g) / len(g),
            "measured_mean_service_time_ms": 1000 * sum(float(row["mean_service_time_S_s"]) for row in g) / len(g),
            "fraction_packets_W_above_400ms": sum(float(row["fraction_W_above_400ms"]) for row in g) / len(g),
            "max_system_occupancy": max(int(row["max_system_occupancy_incl_service"]) for row in g),
            "max_abs_W_minus_Wq_plus_S_s": max(float(row["max_abs_W_minus_Wq_plus_S_s"]) for row in g),
        })
        rows.append(out)
    return rows
