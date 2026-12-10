"""Single-server FIFO simulation and measurements over an observation window.

Recursion (system initially empty) for packet i:
    service_start_i = max(arrival_i, service_end_{i-1})
    service_end_i   = service_start_i + service_time_i
Unlimited queue (approximation of the 10^6-packet queue of the lab sheet; the maximum
observed system occupancy is recorded to check that this limit is never approached).
"""

import numpy as np

from .generation import arrival_times, generators, packet_sizes_bits


def simulate_fifo(arrivals_s, service_times_s):
    """Return (service_starts_s, service_ends_s) for sorted arrivals."""
    arrivals = np.asarray(arrivals_s, dtype=float)
    services = np.asarray(service_times_s, dtype=float)
    if arrivals.shape != services.shape:
        raise ValueError("one service time per arrival is required")
    if np.any(np.diff(arrivals) < 0):
        raise ValueError("arrivals must be sorted (FIFO order)")
    if np.any(services < 0):
        raise ValueError("negative service time")

    starts, ends = [], []
    previous_end = 0.0                         # empty system at the start
    # Deliberately explicit loop; Python lists are faster here than element-wise
    # access to a numpy array.
    for arrival, service in zip(arrivals.tolist(), services.tolist()):
        start = max(arrival, previous_end)
        previous_end = start + service
        starts.append(start)
        ends.append(previous_end)
    return np.array(starts), np.array(ends)


def _overlap(start, end, a, b):
    """Length of [start, end] ∩ [a, b], element-wise (0 if disjoint)."""
    return np.clip(np.minimum(end, b) - np.maximum(start, a), 0.0, None)


def max_system_occupancy(arrivals, ends, a, b):
    """Maximum number of packets in the system (packet in service INCLUDED) over [a, b].

    Event sweep (+1 arrival, -1 departure). At equal times, the departure is processed
    before the arrival (a zero-probability case with continuous distributions).
    """
    present_at_a = int(np.sum((arrivals <= a) & (ends > a)))
    times = np.concatenate([arrivals, ends])
    steps = np.concatenate([np.ones(len(arrivals)), -np.ones(len(ends))])
    in_window = (times > a) & (times <= b)
    times, steps = times[in_window], steps[in_window]
    order = np.lexsort((steps, times))           # sort by time, then -1 before +1
    path = present_at_a + np.cumsum(steps[order])
    return int(max(present_at_a, path.max() if len(path) else 0))


def measure(arrivals, starts, ends, services, window):
    """Indicators over the window [a, b].

    - Delays (W, Wq, S): packets whose ARRIVAL lies in [a, b]; the full sojourn is counted
      even if the departure occurs after b.
    - Utilization, L, Lq: time averages integrated over [a, b] only; packets already
      present at a count for their part inside the window, intervals beyond b are truncated.
    """
    a, b = window
    duration = b - a
    selected = (arrivals >= a) & (arrivals <= b)
    W = ends[selected] - arrivals[selected]
    Wq = starts[selected] - arrivals[selected]
    S = services[selected]
    n = int(selected.sum())
    if n == 0:
        raise ValueError("no arrival in the observation window")

    observed_rate = n / duration
    W_mean = float(W.mean())
    L = float(_overlap(arrivals, ends, a, b).sum() / duration)
    return {
        "packets_in_window": n,
        "observed_arrival_rate_pps": observed_rate,
        "utilization": float(_overlap(starts, ends, a, b).sum() / duration),
        "mean_number_in_system_L": L,
        "mean_number_in_queue_Lq": float(_overlap(arrivals, starts, a, b).sum() / duration),
        "mean_system_delay_W_s": W_mean,
        "mean_waiting_time_Wq_s": float(Wq.mean()),
        "mean_service_time_S_s": float(S.mean()),
        "max_abs_W_minus_Wq_plus_S_s": float(np.max(np.abs(W - (Wq + S)))),
        "fraction_W_above_400ms": float(np.mean(W > 0.400)),
        "little_observed_rate_times_W": observed_rate * W_mean,
        "max_system_occupancy_incl_service": max_system_occupancy(arrivals, ends, a, b),
        "min_system_delay_s": float(W.min()),
        "min_waiting_time_s": float(Wq.min()),
    }


def simulate_replication(scenario, seed):
    """One complete replication: generation -> simulation -> measurements."""
    arrival_rng, size_rng = generators(seed)
    arrivals = arrival_times(arrival_rng, scenario.arrival_rate_pps, scenario.horizon_s)
    sizes = packet_sizes_bits(size_rng, len(arrivals), scenario.mean_packet_size_bits)
    services = sizes / scenario.capacity_bps          # bits / (bits/s) = s
    starts, ends = simulate_fifo(arrivals, services)
    result = measure(arrivals, starts, ends, services, scenario.window)
    result["packets_total"] = len(arrivals)
    result["mean_packet_size_bits"] = float(sizes.mean())
    return result
