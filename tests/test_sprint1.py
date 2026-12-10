"""Targeted checks of the Sprint 1 simulator (standard-library unittest).

Usage: .\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""

import math
import unittest

import numpy as np

from simulator.aggregation import summarize
from simulator.fifo import max_system_occupancy, measure, simulate_fifo, simulate_replication
from simulator.generation import generators, packet_sizes_bits
from simulator.parameters import (CAPACITY_BPS, MEAN_PACKET_SIZE_BITS, MEAN_PACKET_SIZE_BYTES, Scenario,
                                  mean_service_time, service_rate)
from simulator.theory import md1, mm1, mm1_threshold_arrival_rate

MU = service_rate()


class HandWorkedExample(unittest.TestCase):
    """4 packets computed by hand; packets 2 and 3 wait.

    arrivals : 0    1    1.5  5
    services : 2    1    0.5  1
    starts   : 0    2    3    5      (max(arrival, previous end))
    ends     : 2    3    3.5  6
    W        : 2    2    2    1     Wq : 0  1  1.5  0
    """

    arr = np.array([0.0, 1.0, 1.5, 5.0])
    svc = np.array([2.0, 1.0, 0.5, 1.0])

    def test_fifo_recursion(self):
        starts, ends = simulate_fifo(self.arr, self.svc)
        np.testing.assert_allclose(starts, [0, 2, 3, 5])
        np.testing.assert_allclose(ends, [2, 3, 3.5, 6])

    def test_measurements_full_window(self):
        starts, ends = simulate_fifo(self.arr, self.svc)
        m = measure(self.arr, starts, ends, self.svc, (0.0, 6.0))
        self.assertEqual(m["packets_in_window"], 4)
        self.assertAlmostEqual(m["mean_system_delay_W_s"], 7 / 4)
        self.assertAlmostEqual(m["mean_waiting_time_Wq_s"], 2.5 / 4)
        self.assertAlmostEqual(m["mean_service_time_S_s"], 4.5 / 4)
        self.assertAlmostEqual(m["utilization"], 4.5 / 6)
        self.assertAlmostEqual(m["mean_number_in_system_L"], 7 / 6)
        self.assertAlmostEqual(m["mean_number_in_queue_Lq"], 2.5 / 6)
        self.assertEqual(m["max_system_occupancy_incl_service"], 3)   # at t = 1.5: packets 1, 2, 3
        self.assertEqual(m["max_abs_W_minus_Wq_plus_S_s"], 0.0)

    def test_truncated_window(self):
        """Window [1, 4]: packet 1 already present counts partly, intervals truncated at 4."""
        starts, ends = simulate_fifo(self.arr, self.svc)
        m = measure(self.arr, starts, ends, self.svc, (1.0, 4.0))
        self.assertEqual(m["packets_in_window"], 2)                  # arrivals 1 and 1.5
        self.assertAlmostEqual(m["mean_system_delay_W_s"], 2.0)      # full sojourns
        self.assertAlmostEqual(m["utilization"], (1 + 1 + 0.5) / 3)
        self.assertAlmostEqual(m["mean_number_in_system_L"], (1 + 2 + 2) / 3)
        self.assertEqual(max_system_occupancy(self.arr, ends, 1.0, 4.0), 3)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            simulate_fifo([1.0, 0.5], [1.0, 1.0])                    # unsorted arrivals
        with self.assertRaises(ValueError):
            simulate_fifo([0.0, 1.0], [1.0, -1.0])                   # negative service time


class UnitsAndValidation(unittest.TestCase):
    def test_bits_and_bytes(self):
        self.assertEqual(MEAN_PACKET_SIZE_BITS, 6400)
        self.assertEqual(MEAN_PACKET_SIZE_BYTES * 8, MEAN_PACKET_SIZE_BITS)
        self.assertEqual(CAPACITY_BPS, 100_000)
        self.assertAlmostEqual(mean_service_time(), 0.064)
        self.assertAlmostEqual(MU, 15.625)

    def test_invalid_scenarios(self):
        for kwargs in [dict(arrival_rate_pps=0, horizon_s=10), dict(arrival_rate_pps=-1, horizon_s=10),
                       dict(arrival_rate_pps=1, horizon_s=0), dict(arrival_rate_pps=1, horizon_s=10, warmup_s=10),
                       dict(arrival_rate_pps=1, horizon_s=10, warmup_s=-1),
                       dict(arrival_rate_pps=1, horizon_s=10, capacity_bps=0),
                       dict(arrival_rate_pps=1, horizon_s=10, mean_packet_size_bits=-5),
                       dict(arrival_rate_pps=float("nan"), horizon_s=10)]:
            with self.subTest(**kwargs), self.assertRaises(ValueError):
                Scenario(**kwargs)

    def test_exponential_packet_size(self):
        """Mean 6,400 bits and coefficient of variation ~ 1 (exponential distribution).

        A Poisson distribution on a number of bits would have CV ~ 1/80: the test tells the
        two readings of "Poisson distributed" apart. Tolerance 2% for 10^6 draws (relative
        standard error ~ 0.1%).
        """
        _, rng = generators(12345)
        t = packet_sizes_bits(rng, 1_000_000, MEAN_PACKET_SIZE_BITS)
        self.assertAlmostEqual(t.mean() / MEAN_PACKET_SIZE_BITS, 1.0, delta=0.02)
        self.assertAlmostEqual(t.std() / t.mean(), 1.0, delta=0.02)


class Theory(unittest.TestCase):
    def test_reference_values_lambda_10(self):
        th = mm1(10, MU)
        self.assertAlmostEqual(th["rho"], 0.64)
        self.assertAlmostEqual(th["L"], 1.77778, places=5)
        self.assertAlmostEqual(th["W_s"] * 1000, 177.778, places=3)
        self.assertAlmostEqual(th["Wq_s"] * 1000, 113.778, places=3)

    def test_other_reference_values(self):
        self.assertAlmostEqual(mm1(13, MU)["W_s"] * 1000, 380.952, places=3)
        self.assertAlmostEqual(mm1(14, MU)["W_s"] * 1000, 615.385, places=3)
        self.assertAlmostEqual(mm1_threshold_arrival_rate(MU, 0.400), 13.125)
        self.assertAlmostEqual(mm1(13.125, MU)["W_s"], 0.400)
        self.assertLess(mm1(13.124, MU)["W_s"], 0.400)

    def test_overload_has_no_steady_state_value(self):
        for lam in [MU, 16.0, 20.0]:
            self.assertIsNone(mm1(lam, MU))
            self.assertIsNone(md1(lam, MU))
        self.assertIsNone(mm1_threshold_arrival_rate(MU, 0.05))       # 50 ms < 64 ms mean service time

    def test_md1(self):
        th = md1(10, MU)
        self.assertAlmostEqual(th["Wq_s"], mm1(10, MU)["Wq_s"] / 2)   # M/D/1 = half the M/M/1 waiting time


class Reproducibility(unittest.TestCase):
    def test_same_seed_same_results(self):
        s = Scenario(arrival_rate_pps=10, horizon_s=500, warmup_s=50)
        self.assertEqual(simulate_replication(s, 7), simulate_replication(s, 7))

    def test_different_seed(self):
        s = Scenario(arrival_rate_pps=10, horizon_s=500, warmup_s=50)
        self.assertNotEqual(simulate_replication(s, 7)["mean_system_delay_W_s"],
                            simulate_replication(s, 8)["mean_system_delay_W_s"])


class StatisticalConsistency(unittest.TestCase):
    """Long runs (lambda = 10, 10,000 s, 500 s warm-up), 5 seeds reserved for the tests (900-904)."""

    @classmethod
    def setUpClass(cls):
        s = Scenario(arrival_rate_pps=10, horizon_s=10_000, warmup_s=500)
        cls.runs = [simulate_replication(s, seed) for seed in range(900, 905)]

    def test_bounds(self):
        for m in self.runs:
            self.assertTrue(0 <= m["utilization"] <= 1)
            self.assertGreaterEqual(m["min_system_delay_s"], 0)
            self.assertGreaterEqual(m["min_waiting_time_s"], 0)
            self.assertGreaterEqual(m["mean_number_in_system_L"], 0)
            self.assertGreaterEqual(m["max_system_occupancy_incl_service"], 1)
            self.assertLess(m["max_abs_W_minus_Wq_plus_S_s"], 1e-9)    # W = Wq + S (float rounding)

    def test_littles_law(self):
        """L (time average) ~ observed arrival rate x W (per-packet mean).

        On a sample path, Little's law is exact up to edge effects: packets present at the
        start of the window (counted in L, not in W) and packets arriving near its end
        (full sojourn in W, truncated in L). Order of magnitude: a few packets x ~0.2 s /
        9,500 s, i.e. < 0.1%; tolerance used: 1%.
        """
        for m in self.runs:
            self.assertAlmostEqual(m["little_observed_rate_times_W"] / m["mean_number_in_system_L"], 1.0, delta=0.01)

    def test_means_vs_theory(self):
        """The theory must fall within ~3 standard errors of the replication mean.

        With 5 independent replications, |mean - theory| > 3 s/sqrt(5) is rare for a correct
        simulator; fixed seeds => deterministic test.
        """
        th = mm1(10, MU)
        for key, ref in [("mean_system_delay_W_s", th["W_s"]), ("mean_number_in_system_L", th["L"]),
                         ("utilization", th["rho"]), ("mean_waiting_time_Wq_s", th["Wq_s"])]:
            r = summarize([m[key] for m in self.runs])
            with self.subTest(key=key):
                self.assertLessEqual(abs(r["mean"] - ref), 3 * r["std"] / math.sqrt(r["n"]))


if __name__ == "__main__":
    unittest.main()
