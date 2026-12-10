"""Configuration manifest: parameters, partition and seeds, frozen BEFORE model fitting.

Duration policy (in units of the mean service time E[S] = 6,400 bits / C):
    horizon = 156,250 E[S] ; warm-up = 7,812.5 E[S] (5% of the horizon)
i.e. exactly 10,000 s and 500 s at 100 kbit/s, as in Sprint 1. Every configuration with
the same offered load rho sees the same mean number of packets (rho x 156,250), whatever C.

Seeds: seed = base(partition) + 100 x configuration_index + r, r = 0..n-1.

Configuration identifiers (config_id) are FROZEN keys from the original Sprint 2 manifest
(provenance/original_outputs/resultats_sprint2/manifeste_configurations.csv). Their tokens
are the original French abbreviations, kept unchanged so that every record can still be
joined with the hashed provenance files:
    entrainement = train, sensibilite = sensitivity,
    verification_dimensionnement = sizing verification,
    exp/cst/bim = exponential/constant/bimodal packet sizes,
    poi/raf = Poisson/bursty ("rafales") arrivals.
"""

from .profiles import MEAN_PACKET_SIZE_BITS, burst_size, size_cs2

HORIZON_ES = 156_250.0
WARMUP_ES = 7_812.5

TRAIN_CAPACITIES = [64_000, 100_000, 200_000, 300_000]
TEST_A_CAPACITY = 150_000
TEST_B_CAPACITY = 100_000
DISTRIBUTIONS = ["exponential", "constant", "bimodal"]

TRAIN_RHO = [0.10, 0.35, 0.60, 0.75, 0.83, 0.88, 0.92, 0.95]
VALIDATION_RHO = [0.25, 0.50, 0.70, 0.79, 0.855, 0.90, 0.935]
TEST_A_RHO = [0.15, 0.45, 0.68, 0.80, 0.86, 0.89, 0.91, 0.93, 0.945]
# Test B: only offered loads already studied with Poisson arrivals at 100 kbit/s (train or validation).
TEST_B_RHO = [0.10, 0.35, 0.50, 0.60, 0.70, 0.75, 0.79, 0.83, 0.88]
TEST_B_DISTRIBUTIONS = ["exponential", "constant"]

SEED_BASES = {"train": 100_000, "validation": 200_000, "test_A": 300_000,
              "test_B": 400_000, "sensitivity": 500_000, "sizing_verification": 600_000}
REPLICATIONS = {"train": 5, "validation": 5, "test_A": 10, "test_B": 10,
                "sensitivity": 10, "sizing_verification": 10}

# Sensitivity: configurations repeated with horizon x4 and warm-up x4 (new seeds).
SENSITIVITY = [  # (reference partition, capacity, distribution, arrival process, rho)
    ("test_B", 100_000, "exponential", "bursty", 0.70),
    ("test_B", 100_000, "exponential", "bursty", 0.88),
    ("test_A", 150_000, "exponential", "poisson", 0.89),
    ("train", 300_000, "exponential", "poisson", 0.95),
]
SENSITIVITY_FACTOR = 4.0

# Frozen identifier tokens (see module docstring).
_ID_PARTITION = {"train": "entrainement", "validation": "validation", "test_A": "test_A", "test_B": "test_B",
                 "sensitivity": "sensibilite", "sizing_verification": "verification_dimensionnement"}
_ID_DISTRIBUTION = {"exponential": "exp", "constant": "cst", "bimodal": "bim"}
_ID_ARRIVAL = {"poisson": "poi", "bursty": "raf"}


def config(partition, index, capacity, distribution, arrival_process, rho=None, arrival_rate_pps=None,
           duration_factor=1.0, reference=""):
    es = MEAN_PACKET_SIZE_BITS / capacity
    if arrival_rate_pps is None:
        arrival_rate_pps = rho * capacity / MEAN_PACKET_SIZE_BITS
    rho_calc = arrival_rate_pps * es
    n = REPLICATIONS[partition]
    first = SEED_BASES[partition] + 100 * index
    ident = (f"{_ID_PARTITION[partition]}-{capacity // 1000:03d}k-{_ID_DISTRIBUTION[distribution]}-"
             f"{_ID_ARRIVAL[arrival_process]}-rho{rho_calc:.4f}"
             + (f"-x{duration_factor:g}" if duration_factor != 1 else ""))
    return {"config_id": ident, "partition": partition, "capacity_bps": capacity,
            "mean_packet_size_bits": MEAN_PACKET_SIZE_BITS, "arrival_rate_pps": arrival_rate_pps, "rho": rho_calc,
            "packet_size_distribution": distribution, "cs2": size_cs2(distribution),
            "arrival_process": arrival_process, "burst_size": burst_size(arrival_process),
            "horizon_s": HORIZON_ES * es * duration_factor, "warmup_s": WARMUP_ES * es * duration_factor,
            "n_replications": n, "seeds": ";".join(str(first + r) for r in range(n)),
            "reference_partition": reference}


def initial_manifest():
    """Train, validation, tests A and B, sensitivity (the sizing verification is added AFTER
    the model freeze, because its arrival rates depend on the prediction)."""
    rows = []

    def add(partition, *args, **kw):
        index = sum(1 for row in rows if row["partition"] == partition)
        rows.append(config(partition, index, *args, **kw))

    for partition, rhos in [("train", TRAIN_RHO), ("validation", VALIDATION_RHO)]:
        for C in TRAIN_CAPACITIES:
            for dist in DISTRIBUTIONS:
                for rho in rhos:
                    add(partition, C, dist, "poisson", rho=rho)
    for dist in DISTRIBUTIONS:
        for rho in TEST_A_RHO:
            add("test_A", TEST_A_CAPACITY, dist, "poisson", rho=rho)
    for dist in TEST_B_DISTRIBUTIONS:
        for rho in TEST_B_RHO:
            add("test_B", TEST_B_CAPACITY, dist, "bursty", rho=rho)
    for ref, C, dist, process, rho in SENSITIVITY:
        add("sensitivity", C, dist, process, rho=rho, duration_factor=SENSITIVITY_FACTOR, reference=ref)
    return rows


def verification_configs(first_index, capacity, distribution, rates):
    return [config("sizing_verification", first_index + i, capacity, distribution, "poisson", arrival_rate_pps=r)
            for i, r in enumerate(rates)]


def parameter_key(c):
    """Parameters that define a configuration (without partition or seeds)."""
    return (int(c["capacity_bps"]), round(float(c["arrival_rate_pps"]), 9), c["packet_size_distribution"],
            c["arrival_process"], round(float(c["horizon_s"]), 6), round(float(c["warmup_s"]), 6))


def check_partitions(manifest):
    """List of problems (empty if all is well): disjoint identifiers, parameters and seeds."""
    problems = []
    seen_id, seen_param, seen_seeds = {}, {}, {}
    for c in manifest:
        p = c["partition"]
        if c["config_id"] in seen_id:
            problems.append(f"duplicate identifier: {c['config_id']}")
        seen_id[c["config_id"]] = p
        k = parameter_key(c)
        if k in seen_param and seen_param[k] != p:
            problems.append(f"same parameters in {seen_param[k]} and {p}: {k}")
        seen_param.setdefault(k, p)
        for s in str(c["seeds"]).split(";"):
            if s in seen_seeds:
                problems.append(f"seed {s} shared by {seen_seeds[s]} and {c['config_id']}")
            seen_seeds[s] = c["config_id"]
    return problems
