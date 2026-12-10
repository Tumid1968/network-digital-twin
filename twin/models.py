"""Input features, references (naive, analytic) and learned models of the twin.

ALLOWED FEATURES: all come from the experiment SPECIFICATION, known before simulation
(no output measurement, no seed, no partition name):
    capacity_bps, mean_packet_size_bits, arrival_rate_pps (offered arrival rate), the
    traffic profile (packet-size distribution, arrival process) and quantities COMPUTED
    from them:
    mean_service_time_s = mean_packet_size_bits / capacity_bps
    rho                 = arrival_rate_pps * mean_service_time_s   (offered load)
    cs2                 = variance/mean^2 of the packet size, fixed by the chosen distribution
    burst_size          = 1 (Poisson) or 4 (bursty)

NORMALISED TARGET: y = W / E[S] (mean system delay in units of mean service time). For a
FIFO server, changing the capacity C only changes the time unit: with the same rho and
the same traffic shape, the whole trajectory is identical up to the scale factor
E[S] = size/C. W/E[S] therefore depends only on (rho, traffic shape), which makes an
unseen capacity (150 kbit/s) "already known" in normalised units.
"""

import json
import math

import numpy as np

from .profiles import burst_size, size_cs2

ALLOWED_FEATURES = {"capacity_bps", "mean_packet_size_bits", "arrival_rate_pps", "mean_service_time_s",
                    "rho", "cs2", "burst_size"}


def features(capacity_bps, arrival_rate_pps, packet_size_distribution, arrival_process, mean_packet_size_bits=6400.0):
    """Input features of a configuration, computed ONLY from its specification."""
    if not (capacity_bps > 0 and arrival_rate_pps > 0 and mean_packet_size_bits > 0):
        raise ValueError("capacity, arrival rate and mean packet size must be > 0")
    es = mean_packet_size_bits / capacity_bps
    return {"capacity_bps": float(capacity_bps), "mean_packet_size_bits": float(mean_packet_size_bits),
            "arrival_rate_pps": float(arrival_rate_pps), "mean_service_time_s": es, "rho": arrival_rate_pps * es,
            "cs2": size_cs2(packet_size_distribution), "burst_size": burst_size(arrival_process)}


# ---------------------------------------------------------------- analytic references
def mg1_W_s(v):
    """Pollaczek-Khinchine (M/G/1): W = E[S] + rho E[S] (1 + cs2) / (2 (1 - rho)).

    cs2 = 1 -> M/M/1 (W = 1/(mu - lambda)); cs2 = 0 -> M/D/1. Exact for Poisson arrivals.
    Applied to bursty arrivals it ignores the bursts: a mere APPROXIMATION.
    None if rho >= 1 (no steady state).
    """
    rho, es = v["rho"], v["mean_service_time_s"]
    if rho >= 1:
        return None
    return es + rho * es * (1 + v["cs2"]) / (2 * (1 - rho))


def mxg1_W_s(v):
    """M^X/G/1 with fixed burst size B (simulator check, not part of the comparison).

    Wq = rho E[S] (B + cs2) / (2 (1 - rho)) + E[S] (B - 1) / 2 ; W = Wq + E[S].
    The second term is the wait behind the packets of the packet's own burst. B = 1 gives P-K.
    """
    rho, es, B = v["rho"], v["mean_service_time_s"], v["burst_size"]
    if rho >= 1:
        return None
    return es + rho * es * (B + v["cs2"]) / (2 * (1 - rho)) + es * (B - 1) / 2


# ---------------------------------------------------------------- learned models
def _x(rho):
    return rho / (1 - rho)


LR_FEATURE_SETS = {
    # name: list of basis functions
    "LR1": ["1", "x"],
    "LR2": ["1", "x", "cs2*x"],
    "LR3": ["1", "x", "cs2*x", "x^2", "cs2*x^2"],
}


def _basis(name, v):
    x = _x(v["rho"])
    return {"1": 1.0, "x": x, "cs2*x": v["cs2"] * x, "x^2": x * x, "cs2*x^2": v["cs2"] * x * x}[name]


def fit_lr(rows, feature_set, target):
    """Least-squares linear regression (one row = one configuration, equal weight).

    target "normalized": y = W/E[S]; target "ms": y = W in ms (no normalisation).
    x = rho/(1 - rho) is the variable that diverges near saturation.
    """
    bases = LR_FEATURE_SETS[feature_set]
    X = np.array([[_basis(b, row["v"]) for b in bases] for row in rows])
    y = np.array([_target(row, target) for row in rows])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    return {"family": "linear_regression", "variant": f"{feature_set}-{target}", "target": target,
            "bases": bases, "coefficients": [float(c) for c in coef],
            "features_used": ["rho", "cs2"] + (["mean_service_time_s"] if target == "normalized" else [])}


def fit_knn(rows, k, target):
    """k nearest neighbours (plain mean of the k targets), standardised features.

    target "normalized": neighbours in (rho, cs2), y = W/E[S];
    target "ms"        : neighbours in (capacity, arrival rate, cs2), y = W in ms.
    """
    names = ["rho", "cs2"] if target == "normalized" else ["capacity_bps", "arrival_rate_pps", "cs2"]
    X = np.array([[row["v"][n] for n in names] for row in rows])
    mean, std = X.mean(axis=0), X.std(axis=0)
    std[std == 0] = 1.0
    return {"family": "knn", "variant": f"kNN{k}-{target}", "target": target, "k": k, "names": names,
            "means": mean.tolist(), "stds": std.tolist(), "X": X.tolist(),
            "y": [float(_target(row, target)) for row in rows],
            "features_used": names + (["mean_service_time_s"] if target == "normalized" else [])}


def _target(row, target):
    w_ms = row["W_ms"]
    return w_ms / (1000 * row["v"]["mean_service_time_s"]) if target == "normalized" else w_ms


def predict_ms(model, v):
    """Predicted mean system delay (ms), or None if rho >= 1 (no steady-state prediction)."""
    if v["rho"] >= 1:
        return None
    family = model["family"]
    if family == "naive":
        return model["value_ms"]
    if family == "analytic":
        w = mg1_W_s(v)
        return None if w is None else 1000 * w
    if family == "linear_regression":
        y = sum(c * _basis(b, v) for c, b in zip(model["coefficients"], model["bases"]))
    elif family == "knn":
        X = np.array(model["X"])
        q = np.array([v[n] for n in model["names"]])
        d = np.sqrt((((X - q) / np.array(model["stds"])) ** 2).sum(axis=1))
        order = np.lexsort((np.arange(len(d)), d))[: model["k"]]     # ties: stable order
        y = float(np.mean(np.array(model["y"])[order]))
    else:
        raise ValueError(f"unknown model family: {family}")
    return y * 1000 * v["mean_service_time_s"] if model["target"] == "normalized" else y


def naive_model(rows):
    return {"family": "naive", "variant": "train_mean", "target": "ms",
            "value_ms": float(np.mean([row["W_ms"] for row in rows])), "features_used": []}


ANALYTIC_MODEL = {"family": "analytic", "variant": "M/G/1 Pollaczek-Khinchine (M/M/1 if cs2=1, M/D/1 if cs2=0)",
                  "target": "ms", "features_used": ["rho", "cs2", "mean_service_time_s"]}


def candidates(train_rows):
    """At most two learned families: linear regression and k nearest neighbours."""
    c = [fit_lr(train_rows, s, "normalized") for s in LR_FEATURE_SETS]
    c.append(fit_lr(train_rows, "LR2", "ms"))
    for k in (1, 3, 5):
        c.append(fit_knn(train_rows, k, "normalized"))
        c.append(fit_knn(train_rows, k, "ms"))
    return c


def mae(model, rows):
    errors = [abs(predict_ms(model, row["v"]) - row["W_ms"]) for row in rows]
    return float(np.mean(errors))


def save(model, path):
    assert set(model["features_used"]) <= ALLOWED_FEATURES, "forbidden feature"
    path.write_text(json.dumps(model, indent=1, ensure_ascii=False), encoding="utf-8")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def find_arrival_rate_limit(model, capacity_bps, packet_size_distribution, arrival_process,
                            max_delay_ms=400.0, step_pps=0.001):
    """Largest lambda on a grid of step `step_pps` whose PREDICTED mean system delay is < max_delay.

    Sweep from step_pps up to saturation (rho < 1). Also returns the number of threshold
    crossings and whether the predicted curve is monotonic on the grid.
    """
    mu = capacity_bps / 6400.0
    n = int(math.floor((mu - 1e-9) / step_pps))
    rates = [round(step_pps * i, 9) for i in range(1, n + 1)]
    preds = [predict_ms(model, features(capacity_bps, r, packet_size_distribution, arrival_process)) for r in rates]
    # "strictly below": a value equal to 400 ms up to floating-point rounding (1e-9 ms) is rejected
    below = [p is not None and p < max_delay_ms - 1e-9 for p in preds]
    crossings = sum(1 for a, b in zip(below, below[1:]) if a != b)
    increasing = all(b >= a for a, b in zip(preds, preds[1:]) if a is not None and b is not None)
    limit = max((r for r, s in zip(rates, below) if s), default=None)
    return {"arrival_rate_limit_pps": limit, "crossings": crossings,
            "predicted_curve_increasing": increasing, "step_pps": step_pps,
            "crosses_before_saturation": any(not s for s in below)}
