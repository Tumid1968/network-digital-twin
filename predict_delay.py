"""Predict the mean system delay (waiting time + service time) of a network configuration
WITHOUT re-running the simulator.

Examples (PowerShell, from the project folder):
    .\\.venv\\Scripts\\python.exe predict_delay.py --capacity-bps 150000 --arrival-rate 20 --packet-size-distribution exponential
    .\\.venv\\Scripts\\python.exe predict_delay.py --capacity-bps 150000 --offered-load 0.9 --packet-size-distribution constant
    .\\.venv\\Scripts\\python.exe predict_delay.py --capacity-bps 150000 --packet-size-distribution constant --find-limit

The model is read from results_sprint2/selected_model.json (written by run_sprint2.py);
another one can be given with --model.
"""

import argparse
import sys
from pathlib import Path

from twin import models
from twin.profiles import ARRIVAL_PROCESSES, SIZE_DISTRIBUTIONS

DEFAULT_MODEL = Path(__file__).resolve().parent / "results_sprint2" / "selected_model.json"


def warnings_for(model, v):
    domain = model.get("training_domain", {})
    w = []
    if domain and not (domain["rho_min"] <= v["rho"] <= domain["rho_max"]):
        w.append(f"offered load rho = {v['rho']:.3f} outside the training domain "
                 f"[{domain['rho_min']:.2f}, {domain['rho_max']:.2f}]: unverified extrapolation")
    if domain and v["burst_size"] not in domain.get("burst_size", [1]):
        w.append("bursty arrivals are absent from the training data: the model ignores bursts and predicts as for "
                 "Poisson arrivals (underestimation by a factor of about 2.5 to 3.7 measured in Test B)")
    if domain and v["mean_packet_size_bits"] not in domain.get("mean_packet_size_bits", [6400.0]):
        w.append("mean packet size different from 800 bytes: never tested")
    if domain and not (min(domain["capacities_bps"]) <= v["capacity_bps"] <= max(domain["capacities_bps"])):
        w.append("capacity outside the training range (64 to 300 kbit/s): untested extrapolation")
    return w


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Network digital twin: predicted mean system delay (waiting + service time), in milliseconds.")
    p.add_argument("--capacity-bps", type=float, required=True, help="link capacity C in bits/s (e.g. 150000)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--arrival-rate", type=float, help="mean arrival rate lambda in packets/s")
    g.add_argument("--offered-load", type=float,
                   help="offered load rho, dimensionless (lambda = rho x C / mean packet size in bits)")
    p.add_argument("--packet-size-distribution", choices=SIZE_DISTRIBUTIONS, default="exponential",
                   help="packet-size distribution (mean 800 bytes)")
    p.add_argument("--arrival-process", choices=ARRIVAL_PROCESSES, default="poisson",
                   help="arrival process (bursty = bursts of 4 packets)")
    p.add_argument("--mean-packet-size-bits", type=float, default=6400.0,
                   help="mean packet size in bits (default 6400 = 800 bytes)")
    p.add_argument("--find-limit", action="store_true",
                   help="find the largest arrival rate (packets/s) whose predicted mean system delay is < 400 ms")
    p.add_argument("--model", type=Path, default=DEFAULT_MODEL, help="model JSON file")
    a = p.parse_args(argv)

    if not a.model.is_file():
        print(f"Model not found: {a.model}. Run first: .\\.venv\\Scripts\\python.exe run_sprint2.py")
        return 2
    model = models.load(a.model)
    print(f"Model: {model['variant']} ({a.model.name})")

    if a.find_limit:
        if a.mean_packet_size_bits != 6400.0:
            print("--find-limit is defined for an 800-byte mean packet size.")
            return 2
        r = models.find_arrival_rate_limit(model, a.capacity_bps, a.packet_size_distribution, a.arrival_process)
        th = models.find_arrival_rate_limit(models.ANALYTIC_MODEL, a.capacity_bps, a.packet_size_distribution,
                                            a.arrival_process)
        print(f"Input: C = {a.capacity_bps:g} bits/s, {a.packet_size_distribution} packet sizes "
              f"(mean 800 bytes), {a.arrival_process} arrivals, constraint: mean system delay < 400 ms")
        if r["arrival_rate_limit_pps"] is None:
            print("No arrival rate gives a predicted mean system delay below 400 ms.")
        else:
            lim = r["arrival_rate_limit_pps"]
            print(f"PREDICTED arrival-rate limit: {lim:.3f} packets/s (offered load rho = {lim * 6400 / a.capacity_bps:.4f}), "
                  f"search step {r['step_pps']} packets/s")
            print(f"  threshold crossings: {r['crossings']}; predicted curve increasing: {r['predicted_curve_increasing']}")
            print(f"  for comparison, M/G/1 theory: {th['arrival_rate_limit_pps']:.3f} packets/s")
        v = models.features(a.capacity_bps, (r["arrival_rate_limit_pps"] or 1.0), a.packet_size_distribution,
                            a.arrival_process)
    else:
        if a.arrival_rate is None and a.offered_load is None:
            p.error("give --arrival-rate or --offered-load (or --find-limit)")
        lam = a.arrival_rate if a.arrival_rate is not None else a.offered_load * a.capacity_bps / a.mean_packet_size_bits
        v = models.features(a.capacity_bps, lam, a.packet_size_distribution, a.arrival_process, a.mean_packet_size_bits)
        w = models.predict_ms(model, v)
        print(f"Input: C = {a.capacity_bps:g} bits/s, arrival rate lambda = {lam:.4f} packets/s, "
              f"offered load rho = {v['rho']:.4f}, mean service time E[S] = {1000 * v['mean_service_time_s']:.3f} ms, "
              f"{a.packet_size_distribution} packet sizes (cs2 = {v['cs2']:.5f}), {a.arrival_process} arrivals")
        if w is None:
            print("rho >= 1: unstable queue, no steady-state mean delay (prediction refused).")
            return 1
        th = models.mg1_W_s(v) * 1000
        print(f"PREDICTED mean system delay (waiting + service): {w:.1f} ms -> "
              f"{'below' if w < 400 else 'not below'} 400 ms")
        print(f"  (M/G/1 theory ignoring bursts, for comparison: {th:.1f} ms)")
    for x in warnings_for(model, v):
        print("WARNING:", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
