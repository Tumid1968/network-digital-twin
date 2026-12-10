"""Steady-state formulas (Lecture 2, PDF pp. 29-30), in seconds and packets.

Stable M/M/1 (lambda < mu):
    rho = lambda/mu ; W = 1/(mu - lambda) ; Wq = W - 1/mu ; L = lambda*W ; Lq = lambda*Wq.
If lambda >= mu, no steady-state value exists: None is returned (never a finite or
negative number).
"""


def mm1(arrival_rate_pps, service_rate_pps):
    """Steady-state M/M/1/inf indicators, or None if the system is unstable."""
    if arrival_rate_pps <= 0 or service_rate_pps <= 0:
        raise ValueError("lambda and mu must be strictly positive")
    if arrival_rate_pps >= service_rate_pps:
        return None
    W = 1.0 / (service_rate_pps - arrival_rate_pps)
    Wq = W - 1.0 / service_rate_pps
    return {
        "rho": arrival_rate_pps / service_rate_pps,
        "W_s": W,
        "Wq_s": Wq,
        "L": arrival_rate_pps * W,
        "Lq": arrival_rate_pps * Wq,
    }


def md1(arrival_rate_pps, service_rate_pps):
    """M/D/1 (constant service): Wq = rho / (2 mu (1 - rho)), W = Wq + 1/mu. None if unstable.

    Used only to interpret the "c" option of QSim.
    """
    if arrival_rate_pps <= 0 or service_rate_pps <= 0:
        raise ValueError("lambda and mu must be strictly positive")
    if arrival_rate_pps >= service_rate_pps:
        return None
    rho = arrival_rate_pps / service_rate_pps
    Wq = rho / (2.0 * service_rate_pps * (1.0 - rho))
    W = Wq + 1.0 / service_rate_pps
    return {"rho": rho, "W_s": W, "Wq_s": Wq, "L": arrival_rate_pps * W, "Lq": arrival_rate_pps * Wq}


def mm1_threshold_arrival_rate(service_rate_pps, max_delay_s):
    """Arrival rate at which W = max_delay for M/M/1: lambda* = mu - 1/max_delay.

    For lambda < lambda*, W < max_delay. If max_delay <= 1/mu, even infinitesimal traffic
    violates the constraint: None is returned.
    """
    if max_delay_s <= 1.0 / service_rate_pps:
        return None
    return service_rate_pps - 1.0 / max_delay_s
