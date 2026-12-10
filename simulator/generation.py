"""Random generation: arrival instants (Poisson) and packet sizes (exponential).

Interpretation adopted for the M/M/1 reference:
- exponential interarrival times with mean 1/lambda (Poisson process);
- exponential (continuous) packet size with mean 6,400 bits, independent of arrivals;
  the service time is size / C, hence exponential with mean 1/mu.

Each replication receives an explicit integer seed. Two independent streams are
derived from that seed (numpy.random.SeedSequence.spawn): one for arrivals, one for
packet sizes. Same seed => same draws => same results.
"""

import numpy as np


def generators(seed):
    """Return (arrival generator, packet-size generator) derived from an integer seed."""
    if not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError(f"non-negative integer seed expected, got {seed!r}")
    arrival_stream, size_stream = np.random.SeedSequence(int(seed)).spawn(2)
    return np.random.default_rng(arrival_stream), np.random.default_rng(size_stream)


def arrival_times(rng, arrival_rate_pps, horizon_s):
    """Arrival instants of a Poisson process with rate lambda on [0, horizon].

    Interarrival times are drawn in blocks until the horizon is exceeded, then the
    arrivals <= horizon are kept. The first packet arrives after one full interarrival
    time (empty system at t = 0).
    """
    blocks = []
    t = 0.0
    block = int(arrival_rate_pps * horizon_s + 10 * np.sqrt(arrival_rate_pps * horizon_s) + 100)
    while t <= horizon_s:
        cumulative = t + np.cumsum(rng.exponential(1.0 / arrival_rate_pps, size=block))
        blocks.append(cumulative)
        t = cumulative[-1]
    arrivals = np.concatenate(blocks)
    return arrivals[arrivals <= horizon_s]


def packet_sizes_bits(rng, count, mean_size_bits):
    """Exponential packet sizes (bits, real values) with the given mean."""
    return rng.exponential(mean_size_bits, size=count)
