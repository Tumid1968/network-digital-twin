# Network Digital Twin for Delay Prediction

ESILV Network project (MESIIN475226), topic 18: *A Network Digital Twin for Performance Prediction*.

**Project question.** For a given link and traffic profile, what is the maximum arrival rate that
keeps the **mean system delay** of a packet below **400 ms**?

**Mean system delay** W is the time from a packet's arrival to the end of its transmission:
W = Wq + S, where Wq is the **waiting time** in the queue and S the **service time**
(transmission time = packet size / capacity). The project reports W in milliseconds (ms).

| Sprint | Content | Documentation |
|---|---|---|
| Sprint 1 | Reference FIFO simulator, comparison with M/M/1 queueing theory, lab-sheet experiments 1 and 2 | sections 1–11 below |
| Sprint 2 | First digital twin: a learned model predicting the mean system delay, tested on an unseen capacity and on bursty arrivals | [SPRINT2_REPORT.md](SPRINT2_REPORT.md) and section 12 |
| Final deliverables | Report (.docx, .pdf), slides (.pptx, .pdf) and speaker notes | [deliverables/README.md](deliverables/README.md) |

The group has four students. The guidelines allow two to three students per group; the
instructor's agreement for four **still has to be confirmed by the group**.

All project material is in English since 2026-12-10. The language migration and the original
records kept for provenance are described in [MIGRATION.md](MIGRATION.md) and
[provenance/README.md](provenance/README.md).

---

## 1. Reproduce (PowerShell, from the project folder)

```powershell
# 1) Local virtual environment (once). No change to the PowerShell execution policy is needed:
#    .\.venv\Scripts\python.exe is called directly.
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2) Sprint 1: experiments A and B + figures + deliverable checks
.\.venv\Scripts\python.exe run_sprint1.py

# 3) Sprint 2: simulations, model selection and freeze, tests, capacity planning, checks
.\.venv\Scripts\python.exe run_sprint2.py

# 4) All tests (Sprint 1 and Sprint 2)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 5) Re-check the deliverables without re-running any simulation
.\.venv\Scripts\python.exe verify_sprint1.py
.\.venv\Scripts\python.exe verify_sprint2.py

# 6) Predict a mean system delay, or an arrival-rate limit, without simulating
.\.venv\Scripts\python.exe predict_delay.py --capacity-bps 150000 --arrival-rate 20 --packet-size-distribution exponential
.\.venv\Scripts\python.exe predict_delay.py --capacity-bps 150000 --packet-size-distribution constant --find-limit

# 7) Optional: dispersion diagnostic at lambda = 10 (100 seeds, ~15 s)
.\.venv\Scripts\python.exe diagnose_dispersion.py

# 8) Optional: comparison with QSim (~1 min 20 s; default path C:\sim\Qsim.exe).
#    WARNING: overwrites results_sprint1\qsim\ with new, non-reproducible values.
.\.venv\Scripts\python.exe compare_qsim.py

# 9) Migration checks: before/after comparison with the original French-labelled records
.\.venv\Scripts\python.exe -m migration.compare_with_original
```

If `python` is not on the PATH, use `py -3.13 -m venv .venv` in step 1.

**Tested environment**: Windows 11 Pro (10.0.26300), Python 3.13.5, numpy 2.5.5, matplotlib
3.11.2 (exact versions of every dependency in `requirements.txt`), 12 logical CPU cores.

**Measured run times** (PowerShell `Measure-Command`, checks included):

| Command | Times measured |
|---|---|
| `run_sprint1.py` | 23.7 s and 14.2 s during Sprint 1; 13.7 s after the migration |
| `run_sprint2.py` | 62.6 s and 56.5 s during Sprint 2; 51.4 s after the migration |
| test suite | about 2 s |

Each run reproduces the same numerical outputs (fixed seeds). The only differences between two
runs are the timestamps, and the hashes in `results_sprint2/` that cover files containing them.

## 2. Repository layout

```
README.md                       this file
SPRINT2_REPORT.md               Sprint 2 report
MIGRATION.md                    French -> English migration record
PROMPT_CLAUDE_SPRINT_1.md       Sprint 1 brief (English translation)
requirements.txt                dependencies (versions actually used)
run_sprint1.py                  Sprint 1 entry point
verify_sprint1.py               Sprint 1 deliverable checks
diagnose_dispersion.py          complementary diagnostic (100 seeds at lambda = 10)
compare_qsim.py                 optional comparison with QSim (isolated copy)
run_sprint2.py                  Sprint 2 entry point
verify_sprint2.py               Sprint 2 deliverable and provenance checks
predict_delay.py                command-line prediction with the frozen model
simulator/                      Sprint 1 package
  parameters.py                 link constants, units, input validation
  generation.py                 random draws (Poisson arrivals, exponential packet sizes)
  fifo.py                       FIFO recursion + measurements over an observation window
  theory.py                     M/M/1 formulas (and M/D/1 for QSim "c"), 400 ms threshold
  aggregation.py                mean, standard deviation, 95% confidence interval, CSV I/O
  experiments.py                plans A and B, seeds, summary tables, threshold
  figures.py                    figures drawn only from the CSV files
twin/                           Sprint 2 package
  profiles.py                   packet-size distributions and arrival processes
  plan.py                       manifest, partitions, seeds, duration policy, overlap checks
  execution.py                  parallel replications and per-configuration summaries
  models.py                     allowed features, naive and M/G/1 references, regression, kNN, limit search
  evaluation.py                 predictions, metrics, paired Test B, sensitivity
  figures.py                    figures drawn only from the CSV files
tests/test_sprint1.py, tests/test_sprint2.py
migration/                      mapping and comparison tools of the language migration
results_sprint1/                Sprint 1 outputs (regenerated with English labels)
  experiment_A_raw.csv          one row per (duration, replication): 40 rows
  experiment_A_summary.csv      experiment A table
  experiment_B_raw.csv          one row per (series, arrival rate, replication): 130 rows
  experiment_B_summary.csv      experiment B table (main grid + complementary series)
  threshold_400ms.csv           the three results around 400 ms
  fig_delay_vs_arrival_rate.png mean system delay vs arrival rate (theory, simulation, 95% CI, 400 ms)
  fig_occupancy_vs_arrival_rate.png
  dispersion_diagnostic_lambda10_100seeds.csv
  run_info_sprint1.txt          versions and duration of the last run
  qsim/                         QSim results, SEPARATE from the Python results (English-header copies)
results_sprint2/                Sprint 2 outputs (see section 12)
provenance/                     original records kept byte for byte (see provenance/README.md)
references/                     course documents (PDF, local only: not in the repository, see section 13)
```

## 3. Course documents consulted

Page numbers are PDF page numbers (the lecture slides show a different printed number; for
example PDF page 29 shows "25").

| Document | Pages | Use |
|---|---|---|
| `Final_Project_Guidelines.pdf` | p. 1 | group size (2–3), deliverables, guidelines 1 to 8 (baseline, controlled experiments, replications/seeds, reproducible code) |
| | p. 2 | guideline 9 (limitations), report structure, required README |
| | p. 5 | topic 18 and "General Expectations" (criteria: problem formulation, method, analysis, reproducibility, conclusions) |
| `TP_2_Queueing.pdf` | p. 1 | QSim input and output parameters, queue types |
| | p. 2 | QSim command example, experiment 1 (100 kbit/s, 10 packets/s, 800 bytes, queue "106", durations 10 to 10,000 s), experiment 2 (lambda = 1, 4, 7, 10, 13, 15; 400 ms threshold) |
| `Lecture_2_Queueing.pdf` | p. 7 | A/S/c/B notation and Kendall A/S/c/N (N = c + B) |
| | pp. 8–10 | M/D arrivals, M/D service, S = L/R, rho = lambda/(c mu), stability rho < 1 |
| | pp. 14–22 | M/M/1 birth-death chain, P_n, L, Lq, W via Little's law |
| | p. 29 | M/M/1 formulas: W = 1/(mu − lambda), Wq = rho/(mu − lambda), L = rho/(1 − rho) |
| | p. 30 | M/D/1: Wq = rho / [2 mu (1 − rho)] |
| `TP_4_Routes.pdf` | pp. 1–2 | consulted only for the discrepancy reported below; no network measurement made |

## 4. Discrepancies between sources and assumptions adopted

1. **Queue length "106"** (TP 2 p. 2): the exponent was flattened by text extraction; the value is
   10^6 (it is also the 1000000 of the QSim command line). **Assumption:** unlimited queue for the
   M/M/1 reference. **Check:** the maximum observed system occupancy (packet in service included)
   is **236 packets** over all Sprint 1 Python simulations, so the 10^6 limit has no effect. QSim
   (run with 10^6) reports no loss.
2. **"packet size is Poisson distributed"** (TP 2 p. 2). Three distinct things:
   - *Wording of the sheet*: "Poisson" packet size with mean 800 bytes.
   - *Interpretation adopted for M/M/1*: **continuous exponential** packet size with mean 6,400
     bits, independent of arrivals, hence exponential service with mean 1/mu = 0.064 s. A strict
     Poisson distribution of the number of bits (mean 6,400, standard deviation 80) would give an
     almost constant service time, i.e. behaviour close to M/D/1 (W ≈ 120.9 ms at lambda = 10),
     not M/M/1.
   - *QSim behaviour*: its internal code is unknown. **Observation** from its output only: with
     option "p", the mean system delay at lambda = 10 over 10,000 s is 175.4 to 179.6 ms depending
     on the series (M/M/1: 177.8 ms); with option "c", 120.4 ms (M/D/1: 120.9 ms). These outputs are
     consistent with exponential service for "p" and inconsistent with a strict Poisson
     distribution of bits. This is not a proof about the implementation.
3. **Variance of the exponential distribution**: the lecture (Lecture 2 pp. 8 and 9) writes
   "variance = λ²". For exponential interarrival times with mean 1/λ, the variance is 1/λ² (and
   1/μ² for the service time). The simulator uses the standard exponential distribution.
4. **What the "queue length" counts**: the lecture distinguishes B (waiting places) and N = c + B
   (whole system) (Lecture 2 p. 7); the lab sheet does not say. No consequence here since the
   limit is never approached.
5. **Warm-up**: the lab sheet mentions no warm-up period. Sprint choice: no warm-up for
   experiment A (the effect of starting empty is part of the question), 500 s warm-up for
   experiment B. QSim offers no such option (section 8).
6. **Grid of experiment 2**: the sheet gives 1, 4, 7, 10, 13, 15; we add **14** to the main grid
   and a **complementary series** (12.5; 12.75; 13; 13.125; 13.25; 13.5).
7. **Group size**: 2–3 students (Guidelines p. 1) vs 4 in our group: to be confirmed with the
   instructor.
8. **TP 4**: the displayed page shows five servers, whereas the extractable text contains more in a
   visually white area; exercise 5 even mentions 14 servers. Treated as course data, out of scope
   for this project; no ping or tracert was run. No passage addressed to an assistant was found in
   the four PDFs consulted.

## 5. Simulated model and units

- Single output link, FIFO discipline, one server, unlimited queue, empty system at t = 0.
- C = 100,000 bits/s (decimal convention); mean packet size 800 bytes = 6,400 bits;
  **mean service time** E[S] = 6,400 / 100,000 = 0.064 s; **service rate** mu = 15.625 packets/s.
- Arrivals: Poisson process (exponential interarrival times with mean 1/lambda) on [0, horizon],
  where lambda is the **arrival rate** in packets/s and rho = lambda/mu the **offered load**.
- Packet sizes: continuous exponential with mean 6,400 bits; service time = packet size / C.
- Recursion for packet i:
  `start_i = max(arrival_i, end_{i-1})`, `end_i = start_i + service_i`.
- Computations in seconds; tables and figures state milliseconds explicitly.
- Validated inputs: capacity, packet size, arrival rate, horizon > 0; warm-up ≥ 0; observation
  window of positive duration. For lambda ≥ mu the theory returns "unstable" (no finite
  steady-state value).

### Seeds (fixed in advance, no replication discarded)

Each integer seed feeds `numpy.random.SeedSequence`, from which two independent streams are
derived (arrivals, packet sizes). With r = 0 … 9:

| Experiment | Seed |
|---|---|
| A, duration index i (10, 100, 1,000, 10,000 s → i = 0…3) | 1000 + 100 i + r |
| B main grid, arrival-rate index i (1, 4, 7, 10, 13, 14, 15) | 2000 + 100 i + r |
| B complementary series, arrival-rate index i (12.5 … 13.5) | 3000 + 100 i + r |
| Statistical tests | 900 to 904 |
| Dispersion diagnostic | 6000 to 6099 |

## 6. Metric definitions and measurement windows

Observation window [a, b]: A → [0, duration]; B → [500 s, 10,000 s] (9,500 s observed).

- **Mean system delay** W = end of transmission − arrival; **waiting time** Wq = start of
  service − arrival; **service time** S = packet size / C. The check W = Wq + S is made packet by
  packet (maximum difference < 1e-9 s). Population measured: packets **arriving** in [a, b]; the
  full sojourn is counted even if the departure occurs after b (arrivals stop at b and the queue
  then empties).
- **Utilization**: time during which the server transmits, integrated over [a, b] only, divided
  by b − a.
- **Mean number in system L** (queue + service): time average ∫ N(t) dt / (b − a) over [a, b];
  packets present at a count for their part inside the window, sojourns beyond b are truncated.
  Lq likewise for the queue only.
- **Maximum system occupancy**: maximum of N(t) over [a, b], **packet in service included**.
- **Little's law (independent check)**: L (time average) compared with observed arrival rate × W
  (per-packet mean). Maximum difference per replication: 6.6% for the 10 s runs, 0.14% at 100 s,
  ≤ 0.06% for every simulation of 1,000 s or more. The difference comes from the edges: packets
  present at the start (in L, not in W) and packets arriving near the end of the window (full
  sojourn in W, truncated in L). It is of the order of (packets at the edges × sojourn) / duration,
  hence noticeable only for very short windows.
- **Dispersion**: standard deviation between replications (ddof = 1) and half-width of the
  Student 95% **confidence interval** (t with 9 dof = 2.262) on the replication means.
  Assumption: independent, roughly Gaussian means; reasonable at 10,000 s, fragile for 10 s runs.
- **Relative error** = (simulated − theoretical) / theoretical.

## 7. Results — Python simulation

### Experiment A: lambda = 10 packets/s, empty start, no warm-up, 10 replications

Source: `results_sprint1/experiment_A_summary.csv`.

| Row | Utilization (mean ± std) | Mean number in system L (mean ± std) | Mean system delay W in ms (mean ± std) | 95% CI of W (ms) | replication min–max (ms) | W error |
|---|---|---|---|---|---|---|
| M/M/1 theory | 0.640 | 1.778 | 177.8 | — | — | — |
| 10 s | 0.610 ± 0.108 | 1.51 ± 0.67 | 147.9 ± 49.5 | ± 35.4 | 95.8 – 248.8 | −16.8% |
| 100 s | 0.635 ± 0.027 | 1.73 ± 0.27 | 173.5 ± 24.3 | ± 17.4 | 147.8 – 219.1 | −2.4% |
| 1,000 s | 0.639 ± 0.010 | 1.77 ± 0.10 | 177.0 ± 9.8 | ± 7.0 | 167.1 – 197.0 | −0.5% |
| 10,000 s | 0.639 ± 0.002 | 1.76 ± 0.02 | 175.9 ± 1.6 | ± 1.2 | 174.2 – 178.4 | −1.0% |

**Interpretation.**
- **Short runs** (10 s, about 100 packets) depend heavily on the draw: from 96 to 249 ms
  depending on the seed. Starting empty also removes waiting time at the beginning, so the mean
  of the short replications is clearly below the theory.
- **Finite-duration means** are noisy estimates biased by the empty start. The steady-state value
  is a long-run limit, and the dispersion between replications shrinks roughly as 1/√duration.
- **The error does not necessarily decrease at every row**: −0.5% at 1,000 s but −1.0% at
  10,000 s.
- **At 10,000 s**, the 95% CI of these 10 replications ([174.7; 177.1] ms) does not contain
  177.8 ms. A separate diagnostic on 100 other seeds (`diagnose_dispersion.py`, seeds 6000–6099,
  500 s warm-up) gives **178.13 ms, std 2.28 ms, 95% CI ± 0.45 ms**, consistent with the theory.
  The std estimated from the 10 replications of A (1.6 ms) therefore underestimates the true
  dispersion (≈ 2.3 ms). The −1.9 ms difference is then about 2.6 standard errors: an unlikely
  but possible sampling fluctuation, with no bias detected. The results of A are kept as they are.

### Experiment B: load sweep, 10,000 s horizon, 500 s warm-up, 10 replications

Source: `results_sprint1/experiment_B_summary.csv`. Delays in ms.

| Series | λ (packets/s) | ρ = λ/μ | Rep. | Theoretical W | Simulated mean W | std | 95% CI | min–max | Relative error | Theory vs 400 ms | Simulated 95% CI vs 400 ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 1 | 0.064 | 10 | 68.4 | 68.3 | 0.8 | ± 0.6 | 66.6–69.4 | −0.05% | below | below |
| main | 4 | 0.256 | 10 | 86.0 | 86.1 | 0.5 | ± 0.4 | 85.4–87.1 | +0.05% | below | below |
| main | 7 | 0.448 | 10 | 115.9 | 115.8 | 0.9 | ± 0.6 | 114.6–117.2 | −0.15% | below | below |
| main | 10 | 0.640 | 10 | 177.8 | 178.4 | 1.2 | ± 0.9 | 176.3–180.3 | +0.35% | below | below |
| main | 13 | 0.832 | 10 | 381.0 | 379.2 | 17.3 | ± 12.4 | 346.4–405.7 | −0.46% | below | below |
| main | 14 | 0.896 | 10 | 615.4 | 618.4 | 28.3 | ± 20.2 | 579.4–673.6 | +0.48% | above | above |
| main | 15 | 0.960 | 10 | 1,600.0 | 1,638.9 | 242.1 | ± 173.2 | 1,276–2,056 | +2.4% | above | above |
| complementary | 12.5 | 0.800 | 10 | 320.0 | 317.1 | 6.9 | ± 4.9 | 308.8–326.3 | −0.90% | below | below |
| complementary | 12.75 | 0.816 | 10 | 347.8 | 352.3 | 5.9 | ± 4.2 | 342.0–360.2 | +1.3% | below | below |
| complementary | 13 | 0.832 | 10 | 381.0 | 381.3 | 15.6 | ± 11.2 | 363.1–409.4 | +0.09% | below | below |
| complementary | 13.125 | 0.840 | 10 | 400.0 | 393.1 | 12.3 | ± 8.8 | 376.6–416.3 | −1.7% | = 400 (limit) | undetermined |
| complementary | 13.25 | 0.848 | 10 | 421.1 | 418.6 | 10.2 | ± 7.3 | 403.0–435.3 | −0.58% | above | above |
| complementary | 13.5 | 0.864 | 10 | 470.6 | 472.4 | 13.9 | ± 9.9 | 450.4–489.3 | +0.38% | above | above |

**Mean number in system and utilization** (same file, figure `fig_occupancy_vs_arrival_rate.png`):
- At λ = 13, the simulated L is 4.93 vs 4.95 in theory; at λ = 15, 24.6 vs 24.0.
- The relative dispersion grows strongly with the load: the std is 0.7% of the mean at λ = 10,
  4.6% at 13 and 15% at 15. Queue excursions become longer and more correlated as ρ → 1.

![Mean system delay vs arrival rate](results_sprint1/fig_delay_vs_arrival_rate.png)

The figure is drawn only from `experiment_B_summary.csv` and `experiment_B_raw.csv`.
`verify_sprint1.py` re-plots it from these CSV files and checks that it is byte-identical.

### 400 ms threshold (`results_sprint1/threshold_400ms.csv`)

1. **Theoretical threshold (M/M/1 theory)**: W = 1/(μ − λ) = 0.4 s ⇔
   **λ\* = μ − 1/0.4 = 15.625 − 2.5 = 13.125 packets/s**. The mean system delay stays strictly
   below 400 ms if and only if λ < 13.125.
2. **Main grid (Python simulation)**: the largest arrival rate whose simulated mean delay is below
   400 ms is **13 packets/s** (379.2 ms); the next point, 14 packets/s, gives 618.4 ms. The grid
   brackets the crossing between 13 and 14 packets/s without locating it more precisely.
3. **Experimental uncertainty (Python simulation, all series)**:
   - The 95% CI lies entirely below 400 ms up to λ = 13, and entirely above from λ = 13.25.
   - At λ = 13.125, the CI [384.3; 401.9] ms contains 400 ms.
   - The experimental crossing therefore lies between 13 and 13.25 packets/s. This resolution
     (about 0.25 packets/s) is set by the grid and the 10 replications; a threshold to the
     thousandth should not be inferred.
   - Even below the threshold, an individual replication can exceed 400 ms: at λ = 13, 1
     replication in 10 in each series (405.7 and 409.4 ms).

## 8. Results — QSim run (optional, separate)

`C:\sim\Qsim.exe` started normally on 2026-12-10 during Sprint 1. The DLL relocation error
reported in an earlier session did not recur.

**Isolation of the run.**
- The executable was **copied** into a working folder and run from there. The copy was deleted
  at the end of the script; the `tracefile` written by QSim stayed there.
- `C:\sim` was not modified: same SHA-256 of `Qsim.exe` before and after, and an unchanged file
  list with the same dates.
- Parameter line for λ = 10: `10 p 100000 6400 p 1000000 10000`, as in the lab sheet.

**Where the records are.**
- `results_sprint1/qsim/qsim_raw.csv` and `qsim_summary.csv` are English-header copies of the
  original records. QSim takes no seed and cannot be re-run identically.
- The original CSV files, the raw QSim console output (`qsim_sorties_brutes.txt`, "raw outputs"),
  the run status (`statut_qsim.txt`) and the `tracefile` are kept byte for byte in
  `provenance/original_outputs/resultats/qsim/`.

**Observed properties** (without knowledge of the code):
- **No seed.** QSim accepts no seed. Two launches within the same second gave identical output;
  launches in different seconds gave different output. The script therefore spaces launches by
  at least 1.1 s and detects duplicates (0 out of 60).
- **Not reproducible.** QSim results cannot be reproduced exactly: re-running `compare_qsim.py`
  gives other values. The figures below come from the run of 2026-12-10 at 15:51.
- **No warm-up.** Each run covers the whole duration. There are 5 runs per configuration.

Mean system delays in ms (`results_sprint1/qsim/qsim_summary.csv`):

| Configuration | Theory | QSim mean | std | Relative error |
|---|---|---|---|---|
| A, λ = 10, 10 s | 177.8 | 139.1 | 24.1 | −21.8% |
| A, λ = 10, 100 s | 177.8 | 178.7 | 35.9 | +0.5% |
| A, λ = 10, 1,000 s | 177.8 | 172.3 | 7.5 | −3.1% |
| A, λ = 10, 10,000 s | 177.8 | 175.4 | 3.6 | −1.3% |
| B, λ = 1 | 68.4 | 68.3 | 0.8 | −0.2% |
| B, λ = 4 | 86.0 | 85.9 | 0.5 | −0.1% |
| B, λ = 7 | 115.9 | 116.4 | 1.5 | +0.4% |
| B, λ = 10 | 177.8 | 179.6 | 1.8 | +1.0% |
| B, λ = 13 | 381.0 | 377.4 | 6.9 | −0.9% |
| B, λ = 14 | 615.4 | 604.1 | 27.7 | −1.8% |
| B, λ = 15 | 1,600.0 | 1,695.3 | 545.8 | +6.0% |
| constant size "c", λ = 10 (M/D/1 reference) | 120.9 | 120.4 | 0.4 | −0.4% |

QSim and the Python simulator give the same picture: agreement with M/M/1 within a few percent,
crossing of 400 ms between 13 and 14 packets/s, and large dispersion at λ = 15.

## 9. Targeted checks (`tests/test_sprint1.py`)

- **Hand-worked FIFO example** (4 packets, 2 of which wait): starts, ends, W, Wq, S, utilization,
  L, Lq and maximum system occupancy, on a full window and on a truncated window.
- **Units**: 800 bytes = 6,400 bits, E[S] = 0.064 s, μ = 15.625 packets/s.
- **Input validation**: zero, negative and NaN values, empty window, unsorted arrivals are rejected.
- **Exponential packet size**: mean and coefficient of variation ≈ 1 (2% tolerance on 10^6 draws).
- **Theoretical reference values**:
  - λ = 10 → ρ = 0.64, L = 1.77778, W = 177.778 ms, Wq = 113.778 ms;
  - W(13) = 380.952 ms; W(14) = 615.385 ms;
  - threshold 13.125 packets/s;
  - no steady-state value for λ ≥ μ.
- **Reproducibility**: same seed → identical results; different seed → different results.
- **Long runs** (λ = 10, 10,000 s, 5 seeds):
  - bounds: utilization in [0, 1], delays ≥ 0;
  - W = Wq + S;
  - Little's law within 1% (expected edge effects < 0.1%);
  - theory within ± 3 standard errors of the replication mean for W, Wq, L and utilization. The
    tolerance is statistical and does not require exact equality; with 5 replications, a
    deviation beyond 3 standard errors would be rare for a correct simulator.

`verify_sprint1.py` (also called at the end of `run_sprint1.py`) checks:
- the presence of the files and the counts (40 and 130 rows, 10 distinct seeds per configuration);
- W = Wq + S and the bounds;
- the maximum occupancy against 10^6;
- equality of the summaries with a recomputation from the raw CSV files;
- byte-for-byte identity of the re-plotted figures.

## 10. Limitations

- **Idealised M/M/1 model**: continuous exponential packet sizes, no headers, no propagation, no
  processing, a single link. Real packets have a bounded and often bimodal size distribution.
- **Scope of the delay**: the mean system delay is the time spent in the node (waiting +
  transmission), not an end-to-end delay.
- **Few replications**: 10 replications give a fragile estimate of the dispersion itself (see
  section 7, A at 10,000 s). Near the threshold and at high load, more replications or longer
  runs would be needed.
- **Warm-up**: 500 s is a reasonable choice for ρ ≤ 0.96 (relaxation time of a few seconds to a
  few tens of seconds), but it was not formally optimised.
- **Queue model**: the queue is assumed unlimited; the M/M/1/K variant (losses) is not simulated.
- **QSim**: unknown code, no seed, results not exactly reproducible, no warm-up.

## 11. Sprint 2 proposal (written at the end of Sprint 1)

**Training data.** Build a base of simulated experiments (inputs → mean system delay, possibly
P(W > 400 ms)), varying a small number of factors at a time:
- arrival rate λ;
- capacity C (e.g. 64 k to 1 Mbit/s);
- mean packet size (200 to 1,500 bytes);
- packet-size distribution (exponential, constant, bimodal);
- arrival process (Poisson, deterministic, bursty);
- queue size K (losses).

**Held-out tests.** Keep whole **configurations** never seen in training for the test, for
example an intermediate capacity not used in training (C = 150 kbit/s) and a bimodal size
distribution, over the whole range of ρ. This avoids testing on a mere neighbour of a training
point.

## 12. Sprint 2 — digital twin for delay prediction

Detailed report: [SPRINT2_REPORT.md](SPRINT2_REPORT.md).

```powershell
.\.venv\Scripts\python.exe run_sprint2.py          # simulations, selection, freeze, tests, capacity planning (~1 min)
.\.venv\Scripts\python.exe verify_sprint2.py       # re-check without re-simulating (includes provenance checks)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe predict_delay.py --capacity-bps 150000 --arrival-rate 20 --packet-size-distribution exponential
.\.venv\Scripts\python.exe predict_delay.py --capacity-bps 150000 --packet-size-distribution constant --find-limit
.\.venv\Scripts\python.exe predict_delay.py --help
```

`predict_delay.py` options:

| Option | Unit / values |
|---|---|
| `--capacity-bps` | link capacity in bits/s (required) |
| `--arrival-rate` | packets/s |
| `--offered-load` | rho, dimensionless (alternative to `--arrival-rate`) |
| `--packet-size-distribution` | `exponential`, `constant` or `bimodal` (mean 800 bytes) |
| `--arrival-process` | `poisson` or `bursty` (bursts of 4 packets) |
| `--mean-packet-size-bits` | bits (default 6400) |
| `--find-limit` | search for the arrival-rate limit at 400 ms |
| `--model` | path to a model JSON file |

The command prints the predicted mean system delay in milliseconds, or the arrival-rate limit in
packets/s.

```
results_sprint2/
  configuration_manifest.csv, sizing_verification_manifest.csv
  raw_*.csv (one row per seed), summary_*.csv (one row per configuration)
  model_selection.csv, selected_model.json (frozen model), naive_model.json, freeze_log.txt
  test_predictions.csv, validation_predictions.csv, metrics.csv, test_B_paired.csv, sensitivity.csv
  sizing_prediction.csv (written before the verification simulations), sizing_result.csv
  fig_predicted_vs_simulated.png, fig_capacity_planning_150k.png, fig_model_selection.png
  run_info_sprint2.txt
```

The model is reloaded from `results_sprint2/selected_model.json` (`twin.models.load` then
`predict_ms`). Re-running `run_sprint2.py` rebuilds it identically, since the seeds are fixed.

`run_sprint2.py` regenerates `results_sprint2/` with a new freeze log, new timestamps and new file
hashes. The **historical** Sprint 2 freeze evidence (French labels) is the set of original files
in `provenance/original_outputs/resultats_sprint2/`; `verify_sprint2.py` checks its hash chain and
that the regenerated manifest, model coefficients and arrival-rate limits are identical to it.

## 13. Repository contents and external dependencies

The repository (`network-digital-twin`) contains:
- the source code, tests and requirements;
- the documentation and the final deliverables;
- every result file and provenance record that the verification commands of section 1 read.

`.gitattributes` stores result, provenance and deliverable files byte for byte, because their SHA-256
hashes and byte-for-byte figure comparisons are checked by `verify_sprint1.py`, `verify_sprint2.py` and
`migration/compare_with_original.py`.

**Required** to run the experiments, the tests and the verification commands:
- Python 3.13 with the packages in `requirements.txt` (section 1);
- Windows PowerShell is the tested shell. The Python code itself is portable.

**Not included in the repository, and optional:**

| Item | Needed only for | Notes |
|---|---|---|
| Course PDFs (`references/`) | reading the sources cited in sections 3–4 | instructor's documents, not redistributed; no script reads them. The 10 `references/*.pdf` lines of `provenance/SHA256SUMS_computed_during_migration.txt` can be checked only with the course's own copies |
| QSim (`Qsim.exe`) | `compare_qsim.py` | distributed with the course lab; the script copies it from `C:\sim\Qsim.exe` or from a path given as argument. The recorded QSim results are in `results_sprint1/qsim/` and `provenance/` |
| Node.js with npm packages `docx` and `pptxgenjs` | rebuilding the report and slides (`deliverables/build/`) | see `deliverables/README.md` |
| Microsoft Word and PowerPoint (Windows) | exporting the deliverables to PDF (`deliverables/build/export_pdfs.ps1`) | uses Office through COM |

