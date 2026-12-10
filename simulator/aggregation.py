"""Aggregation of replications and CSV reading/writing (standard library only)."""

import csv
import math

# Student t quantiles at 97.5% (two-sided 95% confidence interval).
_T_975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
          8: 2.306, 9: 2.262, 10: 2.228, 14: 2.145, 19: 2.093, 29: 2.045}


def summarize(values):
    """Mean, between-replication standard deviation (ddof=1), 95% CI half-width, min, max.

    The 95% CI (Student) assumes independent and roughly Gaussian replication means:
    reasonable for long runs, more fragile for 10 s runs.
    """
    n = len(values)
    if n < 2:
        raise ValueError("at least two replications are needed for a dispersion")
    mean = sum(values) / n
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1))
    if (n - 1) not in _T_975:
        raise ValueError(f"t quantile not tabulated for {n - 1} degrees of freedom")
    ci_half_width = _T_975[n - 1] * std / math.sqrt(n)
    return {"mean": mean, "std": std, "ci95": ci_half_width,
            "min": min(values), "max": max(values), "n": n}


def write_csv(path, rows):
    """Write a list of dictionaries (same keys) as CSV: comma separator, decimal point."""
    if not rows:
        raise ValueError(f"no row to write to {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _format(v) for k, v in row.items()})


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _format(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return repr(v)          # full precision: exact read-back
    return v
