"""Sprint 2 traffic profiles and simulation of one configuration.

The FIFO logic and the measurements are those of Sprint 1 (simulator.fifo.simulate_fifo
and simulator.fifo.measure), reused without modification.

Packet-size distributions (mean always 800 bytes = 6,400 bits):
- "exponential": continuous exponential size, cs2 = 1 (the M/M/1 case of Sprint 1);
- "constant"   : 6,400 bits for every packet, cs2 = 0 (the M/D/1 case);
- "bimodal"    : 40 bytes (acknowledgements) with probability p = 35/73, otherwise
                 1,500 bytes (Ethernet MTU); p gives an exact mean of 800 bytes;
                 cs2 = 0.83125 (exact computation below).
cs2 = variance / mean^2 of the packet size (hence of the service time): it is a
SPECIFIED property of the distribution, known before simulation.

Arrival processes:
- "poisson": exponential interarrival times with mean 1/lambda (Sprint 1);
- "bursty" : bursts of B = 4 packets arriving at the same instant; burst instants form
             a Poisson process with rate lambda / B. The offered mean arrival rate is
             therefore exactly B x lambda/B = lambda packets/s in expectation.
             Expected irregularity: interarrival SCV = 2B - 1 = 7 (vs 1 for Poisson);
             index of dispersion of counts ~ B = 4 (vs 1).
"""

import numpy as np

from simulator.fifo import measure, simulate_fifo
from simulator.generation import arrival_times, generators, packet_sizes_bits

MEAN_PACKET_SIZE_BITS = 6400
BURST_SIZE = 4

# Bimodal distribution: 40 and 1,500 bytes, mean 800 bytes.
SMALL_BITS, LARGE_BITS = 40 * 8, 1500 * 8
P_SMALL = (1500 - 800) / (1500 - 40)          # = 700/1460 = 35/73


def size_cs2(distribution):
    """Squared coefficient of variation of the packet size, exact value of the specification."""
    if distribution == "exponential":
        return 1.0
    if distribution == "constant":
        return 0.0
    if distribution == "bimodal":
        m2 = P_SMALL * SMALL_BITS**2 + (1 - P_SMALL) * LARGE_BITS**2
        return m2 / MEAN_PACKET_SIZE_BITS**2 - 1.0          # = 1,172,000 / 640,000 - 1 = 0.83125
    raise ValueError(f"unknown packet-size distribution: {distribution!r}")


def burst_size(arrival_process):
    if arrival_process == "poisson":
        return 1
    if arrival_process == "bursty":
        return BURST_SIZE
    raise ValueError(f"unknown arrival process: {arrival_process!r}")


SIZE_DISTRIBUTIONS = ("exponential", "constant", "bimodal")
ARRIVAL_PROCESSES = ("poisson", "bursty")


def generate_sizes(rng, n, distribution, mean_bits=MEAN_PACKET_SIZE_BITS):
    if distribution == "exponential":
        return packet_sizes_bits(rng, n, mean_bits)               # Sprint 1 function
    if distribution == "constant":
        return np.full(n, float(mean_bits))
    if distribution == "bimodal":
        if mean_bits != MEAN_PACKET_SIZE_BITS:
            raise ValueError("the bimodal distribution is defined for an 800-byte mean")
        return np.where(rng.random(n) < P_SMALL, float(SMALL_BITS), float(LARGE_BITS))
    raise ValueError(f"unknown packet-size distribution: {distribution!r}")


def generate_arrivals(rng, arrival_rate_pps, horizon_s, arrival_process):
    if arrival_process == "poisson":
        return arrival_times(rng, arrival_rate_pps, horizon_s)       # Sprint 1 function
    if arrival_process == "bursty":
        burst_instants = arrival_times(rng, arrival_rate_pps / BURST_SIZE, horizon_s)
        return np.repeat(burst_instants, BURST_SIZE)                  # B packets per burst
    raise ValueError(f"unknown arrival process: {arrival_process!r}")


def simulate(config, seed):
    """One replication of a configuration (manifest dictionary) -> measurements.

    Keys used: capacity_bps, arrival_rate_pps, packet_size_distribution, arrival_process,
    horizon_s, warmup_s.
    """
    C = float(config["capacity_bps"])
    lam = float(config["arrival_rate_pps"])
    horizon, warmup = float(config["horizon_s"]), float(config["warmup_s"])
    if not (C > 0 and lam > 0 and horizon > warmup >= 0):
        raise ValueError(f"invalid configuration: {config}")
    arrival_rng, size_rng = generators(int(seed))
    arrivals = generate_arrivals(arrival_rng, lam, horizon, config["arrival_process"])
    sizes = generate_sizes(size_rng, len(arrivals), config["packet_size_distribution"])
    services = sizes / C                                          # bits / (bits/s) = s
    starts, ends = simulate_fifo(arrivals, services)
    m = measure(arrivals, starts, ends, services, (warmup, horizon))
    m["packets_total"] = len(arrivals)
    m["mean_packet_size_bits"] = float(sizes.mean())
    return m
