"""Physical link parameters (TP 2 baseline scenario) and input validation.

Unit conventions:
- time in seconds (s) in every computation; converted to ms only for display;
- capacity in bits/s, decimal convention of the lab sheet: 100 kbit/s = 100,000 bits/s;
- 1 byte = 8 bits.
"""

from dataclasses import dataclass

BITS_PER_BYTE = 8
CAPACITY_BPS = 100_000            # C = 100,000 bits/s
MEAN_PACKET_SIZE_BYTES = 800      # 800 bytes
MEAN_PACKET_SIZE_BITS = MEAN_PACKET_SIZE_BYTES * BITS_PER_BYTE   # 6,400 bits
TP_QUEUE_LIMIT = 10**6            # queue length of the lab sheet ("106" in the PDF text extraction)
MAX_DELAY_S = 0.400               # constraint of the project question: 400 ms


def mean_service_time(capacity_bps=CAPACITY_BPS, size_bits=MEAN_PACKET_SIZE_BITS):
    """E[S] = mean packet size / capacity, in seconds (6,400 / 100,000 = 0.064 s)."""
    _check_positive("capacity (bits/s)", capacity_bps)
    _check_positive("mean packet size (bits)", size_bits)
    return size_bits / capacity_bps


def service_rate(capacity_bps=CAPACITY_BPS, size_bits=MEAN_PACKET_SIZE_BITS):
    """mu = C / mean packet size, in packets/s (15.625 packets/s)."""
    return 1.0 / mean_service_time(capacity_bps, size_bits)


@dataclass(frozen=True)
class Scenario:
    """One simulated configuration: link + traffic + measurement window."""

    arrival_rate_pps: float                 # mean arrival rate lambda (packets/s)
    horizon_s: float                        # total simulated time (arrivals in [0, horizon])
    warmup_s: float = 0.0                   # start of the observation window
    capacity_bps: float = CAPACITY_BPS
    mean_packet_size_bits: float = MEAN_PACKET_SIZE_BITS

    def __post_init__(self):
        _check_positive("arrival rate lambda (packets/s)", self.arrival_rate_pps)
        _check_positive("horizon (s)", self.horizon_s)
        _check_positive("capacity (bits/s)", self.capacity_bps)
        _check_positive("mean packet size (bits)", self.mean_packet_size_bits)
        if self.warmup_s < 0:
            raise ValueError(f"negative warm-up: {self.warmup_s}")
        if self.horizon_s - self.warmup_s <= 0:
            raise ValueError(
                f"empty observation window: horizon {self.horizon_s} s <= warm-up {self.warmup_s} s")

    @property
    def service_rate_pps(self):
        return service_rate(self.capacity_bps, self.mean_packet_size_bits)

    @property
    def window(self):
        """Observation window [start, end] in seconds."""
        return (self.warmup_s, self.horizon_s)


def _check_positive(name, value):
    if not (value > 0):          # also rejects NaN
        raise ValueError(f"{name} must be strictly positive, got {value!r}")
