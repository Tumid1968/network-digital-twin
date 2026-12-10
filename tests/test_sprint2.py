"""Sprint 2 checks: generators, extended simulator, models, partitions, capacity planning.

Usage: .\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""

import math
import unittest

import numpy as np

from simulator.aggregation import summarize
from simulator.fifo import simulate_replication
from simulator.generation import generators
from simulator.parameters import Scenario
from twin import models, plan
from twin.profiles import BURST_SIZE, P_SMALL, generate_arrivals, generate_sizes, simulate, size_cs2


def _cfg(C=100_000, rho=0.5, dist="exponential", process="poisson", horizon=None, warmup=None):
    es = 6400 / C
    return {"capacity_bps": C, "arrival_rate_pps": rho / es, "packet_size_distribution": dist,
            "arrival_process": process,
            "horizon_s": horizon if horizon is not None else plan.HORIZON_ES * es,
            "warmup_s": warmup if warmup is not None else plan.WARMUP_ES * es}


class Generators(unittest.TestCase):
    """Tolerances: 10^6 draws -> relative standard error of the mean <= 0.1%; 1% is accepted."""

    def test_mean_packet_size_and_cs2(self):
        _, rng = generators(11)
        for dist in ["exponential", "constant", "bimodal"]:
            t = generate_sizes(rng, 1_000_000, dist)
            with self.subTest(dist=dist):
                self.assertAlmostEqual(t.mean() / 6400, 1.0, delta=0.01)
                self.assertAlmostEqual(t.var() / t.mean() ** 2, size_cs2(dist), delta=0.02)

    def test_bimodal_exact(self):
        self.assertAlmostEqual(P_SMALL * 320 + (1 - P_SMALL) * 12000, 6400.0, places=9)
        self.assertAlmostEqual(size_cs2("bimodal"), 0.83125, places=12)

    def test_mean_service_time(self):
        for C in [64_000, 150_000, 300_000]:
            m = simulate(_cfg(C=C, rho=0.3), 5)
            with self.subTest(C=C):
                self.assertAlmostEqual(m["mean_service_time_S_s"] / (6400 / C), 1.0, delta=0.02)

    def test_offered_arrival_rate_poisson_and_bursty(self):
        """Observed arrival rate = number of arrivals / duration. Expected relative standard
        deviation: sqrt(B / (lambda T)); fewer than 4 standard deviations are required."""
        lam, T = 10.0, 20_000.0
        for process, B in [("poisson", 1), ("bursty", BURST_SIZE)]:
            rng, _ = generators(21)
            a = generate_arrivals(rng, lam, T, process)
            with self.subTest(process=process):
                self.assertLess(abs(len(a) / T / lam - 1), 4 * math.sqrt(B / (lam * T)))

    def test_bursty_arrivals_more_irregular(self):
        """Interarrival SCV: 1 (Poisson) vs 2B - 1 = 7 (bursts of 4);
        index of dispersion of counts over 10 s: ~1 vs ~B = 4."""
        lam, T = 10.0, 50_000.0
        res = {}
        for process in ["poisson", "bursty"]:
            rng, _ = generators(31)
            a = generate_arrivals(rng, lam, T, process)
            ia = np.diff(a)
            counts = np.histogram(a, bins=np.arange(0, T + 10, 10.0))[0]
            res[process] = (ia.var() / ia.mean() ** 2, counts.var() / counts.mean())
        self.assertAlmostEqual(res["poisson"][0], 1.0, delta=0.05)
        self.assertAlmostEqual(res["bursty"][0], 2 * BURST_SIZE - 1, delta=0.4)
        self.assertAlmostEqual(res["poisson"][1], 1.0, delta=0.1)
        self.assertAlmostEqual(res["bursty"][1], BURST_SIZE, delta=0.4)


class ExtendedSimulator(unittest.TestCase):
    def test_identical_to_sprint1_for_poisson_exponential(self):
        """The Sprint 2 Poisson + exponential path replays Sprint 1 exactly."""
        s1 = simulate_replication(Scenario(arrival_rate_pps=10, horizon_s=2000, warmup_s=100), 77)
        s2 = simulate(_cfg(rho=10 * 0.064, horizon=2000, warmup=100), 77)
        self.assertEqual(s1, s2)

    def test_reproducible(self):
        for dist, process in [("bimodal", "poisson"), ("constant", "bursty")]:
            c = _cfg(rho=0.6, dist=dist, process=process, horizon=3000, warmup=100)
            self.assertEqual(simulate(c, 3), simulate(c, 3))

    def test_against_theory(self):
        """M/D/1, bimodal M/G/1 and M^X/G/1 (bursts): theory within +-3 standard errors (5 seeds)."""
        cases = [("constant", "poisson", models.mg1_W_s), ("bimodal", "poisson", models.mg1_W_s),
                 ("exponential", "bursty", models.mxg1_W_s), ("constant", "bursty", models.mxg1_W_s)]
        for dist, process, formula in cases:
            c = _cfg(rho=0.7, dist=dist, process=process)
            runs = [simulate(c, 7000 + s) for s in range(5)]
            r = summarize([m["mean_system_delay_W_s"] for m in runs])
            th = formula(models.features(c["capacity_bps"], c["arrival_rate_pps"], dist, process))
            with self.subTest(dist=dist, process=process):
                self.assertLessEqual(abs(r["mean"] - th), 3 * r["std"] / math.sqrt(5))
                self.assertTrue(all(m["max_abs_W_minus_Wq_plus_S_s"] < 1e-9 for m in runs))   # W = Wq + S

    def test_scale_invariance(self):
        """Same rho, same seed, different capacities: identical W/E[S] (justifies the normalisation)."""
        a = simulate(_cfg(C=64_000, rho=0.8, horizon=10_000 * 0.1, warmup=0), 5)
        b = simulate(_cfg(C=200_000, rho=0.8, horizon=10_000 * 0.032, warmup=0), 5)
        self.assertAlmostEqual(a["mean_system_delay_W_s"] / 0.1, b["mean_system_delay_W_s"] / 0.032, places=9)


class Models(unittest.TestCase):
    def test_pk_reduces_to_mm1_md1(self):
        v = models.features(100_000, 10, "exponential", "poisson")
        self.assertAlmostEqual(models.mg1_W_s(v), 1 / (15.625 - 10))
        v = models.features(100_000, 10, "constant", "poisson")
        self.assertAlmostEqual(models.mg1_W_s(v) - 0.064, 0.64 / (2 * 15.625 * 0.36))
        self.assertIsNone(models.mg1_W_s(models.features(100_000, 15.625, "exponential", "poisson")))
        v = models.features(100_000, 10, "exponential", "bursty")
        self.assertGreater(models.mxg1_W_s(v), models.mg1_W_s(v))

    def test_regression_recovers_pk(self):
        """On exact P-K targets, normalised LR2 recovers 1; 0.5; 0.5."""
        rows = []
        for C in [64_000, 300_000]:
            for dist in ["exponential", "constant"]:
                for rho in [0.2, 0.5, 0.8, 0.9]:
                    v = models.features(C, rho * C / 6400, dist, "poisson")
                    rows.append({"v": v, "W_ms": 1000 * models.mg1_W_s(v)})
        m = models.fit_lr(rows, "LR2", "normalized")
        np.testing.assert_allclose(m["coefficients"], [1.0, 0.5, 0.5], atol=1e-9)
        v = models.features(150_000, 20, "bimodal", "poisson")
        self.assertAlmostEqual(models.predict_ms(m, v), 1000 * models.mg1_W_s(v), places=6)

    def test_knn_and_allowed_features(self):
        rows = [{"v": models.features(100_000, r * 15.625, "exponential", "poisson"), "W_ms": 100 * r}
                for r in [0.2, 0.5, 0.8]]
        m = models.fit_knn(rows, 1, "ms")
        self.assertAlmostEqual(models.predict_ms(m, rows[1]["v"]), 50.0)
        for c in models.candidates(rows * 2):
            self.assertTrue(set(c["features_used"]) <= models.ALLOWED_FEATURES)

    def test_same_input_same_prediction(self):
        """The model does not use burst_size: bursty and Poisson with the same (rho, cs2) -> same prediction."""
        rows = [{"v": models.features(100_000, r * 15.625, "exponential", "poisson"), "W_ms": 64 / (1 - r)}
                for r in [0.2, 0.5, 0.8]]
        m = models.fit_lr(rows, "LR2", "normalized")
        self.assertEqual(models.predict_ms(m, models.features(100_000, 9, "exponential", "bursty")),
                         models.predict_ms(m, models.features(100_000, 9, "exponential", "poisson")))

    def test_mm1_arrival_rate_limit(self):
        r = models.find_arrival_rate_limit(models.ANALYTIC_MODEL, 100_000, "exponential", "poisson")
        self.assertAlmostEqual(r["arrival_rate_limit_pps"], 13.124, places=9)   # 13.125 excluded (W = 400 ms exactly)
        self.assertEqual(r["crossings"], 1)
        self.assertTrue(r["predicted_curve_increasing"])


class Partitions(unittest.TestCase):
    def test_initial_manifest_without_overlap(self):
        m = plan.initial_manifest()
        self.assertEqual(plan.check_partitions(m), [])
        self.assertTrue(all(c["capacity_bps"] == 150_000 for c in m if c["partition"] == "test_A"))
        self.assertFalse(any(c["capacity_bps"] == 150_000 for c in m if c["partition"] in ("train", "validation")))
        self.assertTrue(all(c["arrival_process"] == "bursty" for c in m if c["partition"] == "test_B"))
        self.assertTrue(all(c["arrival_process"] == "poisson" for c in m if c["partition"] != "test_B"
                            and c["partition"] != "sensitivity"))

    def test_test_B_loads_already_studied(self):
        studied = set(plan.TRAIN_RHO) | set(plan.VALIDATION_RHO)
        self.assertTrue(set(plan.TEST_B_RHO) <= studied)

    def test_overlap_is_detected(self):
        m = plan.initial_manifest()
        intruder = dict(m[0], partition="test_A", config_id="intruder",
                        seeds=";".join(str(10**7 + i) for i in range(5)))
        self.assertTrue(any("same parameters" in p for p in plan.check_partitions(m + [intruder])))
        duplicate_seed = dict(m[1], config_id="other", arrival_rate_pps=123.0)
        self.assertTrue(any("seed" in p for p in plan.check_partitions(m + [duplicate_seed])))


if __name__ == "__main__":
    unittest.main()
