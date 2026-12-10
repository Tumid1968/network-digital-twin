# Sprint 2 — First digital twin for mean system delay prediction

Topic 18: *A Network Digital Twin for Performance Prediction*. All values below come from the
files in `results_sprint2/` produced by `run_sprint2.py`. The Sprint 1 results were not modified
by Sprint 2: `verify_sprint1.py` and its 16 tests still pass.

**Mean system delay** W = waiting time Wq + service time S, in milliseconds (ms).

**Provenance of the numbers.**
- **Theory**: M/G/1 formulas (Pollaczek-Khinchine, which includes M/M/1 and M/D/1) and M^X/G/1.
- **Python simulation**: the Sprint 1 FIFO simulator, reused unchanged and extended with new
  traffic generators.
- **Prediction**: naive, analytic or learned model.
- **QSim**: not used in this sprint; the Sprint 1 comparison remains valid.

The Sprint 2 run that established the prediction-before-verification sequence was made with
French labels on 2026-12-10. Its frozen records are preserved byte for byte in
`provenance/original_outputs/resultats_sprint2/`. The English files in `results_sprint2/` were
regenerated from the same seeds and are numerically identical (see [MIGRATION.md](MIGRATION.md)).

## 1. Reproduce

```powershell
.\.venv\Scripts\python.exe run_sprint2.py                   # all of Sprint 2 (about 50-60 s measured, 12 cores)
.\.venv\Scripts\python.exe verify_sprint2.py                # re-check without re-simulating
.\.venv\Scripts\python.exe -m unittest discover -s tests -v # 33 tests (Sprint 1 + Sprint 2)
.\.venv\Scripts\python.exe predict_delay.py --capacity-bps 150000 --arrival-rate 20 --packet-size-distribution exponential
.\.venv\Scripts\python.exe predict_delay.py --capacity-bps 150000 --packet-size-distribution constant --find-limit
```

Two successive runs produced CSV files, a model and figures that are byte-identical. Only the
timestamped files differ: `freeze_log.txt`, `run_info_sprint2.txt` and the `timestamp` column of
`sizing_prediction.csv`.

## 2. Experiment

**Invariants**:
- a FIFO server, an unlimited queue, a mean packet size of 800 bytes;
- one primary metric: the **mean system delay** in ms;
- the Sprint 1 measurement convention (delay of the packets arriving in the observation window,
  full sojourn counted).

**Factors**:
- **Capacity C**: 64, 100, 200 and 300 kbit/s for learning; 150 kbit/s is reserved for Test A.
- **Offered load ρ**, from 0.10 to 0.95. The arrival rate follows: λ = ρ·C / 6,400 bits.
- **Packet-size distribution**, described by cs² = variance / mean²:
  - exponential: cs² = 1;
  - constant: cs² = 0;
  - bimodal: 40 bytes (acknowledgements) or 1,500 bytes (MTU). A probability of 35/73 for the
    small packet gives exactly 800 bytes on average, and cs² = 0.83125.
- **Arrival process**, for Test B only:
  - Poisson;
  - **bursty**: B = 4 packets arrive at the same instant (**burst size** 4), and burst instants
    form a Poisson process with rate λ/4. The mean arrival rate is exactly λ in expectation.

**Check of the bursty arrival rate**:
- By construction, the mean arrival rate is 4 × λ/4 = λ. It is also measured in every replication
  (number of arrivals / window duration).
- Largest deviation observed on a configuration mean: 0.46% for bursty arrivals, 0.70% for
  Poisson, consistent with counting noise.
- A test also checks that bursty arrivals are more irregular: the interarrival SCV is 7 (vs 1 for
  Poisson), and the index of dispersion of counts over 10 s is 4 (vs 1).

**Durations**: the horizon is 156,250·E[S] and the warm-up 7,812.5·E[S], i.e. 10,000 s and 500 s
at 100 kbit/s as in Sprint 1. Every capacity therefore sees the same mean number of packets at
equal load.

**Plan size**:
- A pilot batch (24 heavy replications, 3.6 M packets in 1.5 s on 12 processes) projected at most
  70 s for the initial manifest.
- The plan was therefore kept: a full product C × distribution × ρ, but with only 8 offered loads
  in training and 7 in validation.

## 3. Partitions (frozen before any fitting)

| Partition | Content | Configurations | Replications per configuration | Total |
|---|---|---|---|---|
| train | C ∈ {64, 100, 200, 300} kbit/s × 3 distributions × ρ ∈ {0.10; 0.35; 0.60; 0.75; 0.83; 0.88; 0.92; 0.95}, Poisson | 96 | 5 | 480 |
| validation | same C and distributions, ρ ∈ {0.25; 0.50; 0.70; 0.79; 0.855; 0.90; 0.935}, Poisson | 84 | 5 | 420 |
| test_A | C = **150 kbit/s** × 3 distributions × 9 loads from 0.15 to 0.945, Poisson | 27 | 10 | 270 |
| test_B | C = 100 kbit/s, exponential and constant sizes, **bursty** arrivals, 9 loads already studied with Poisson arrivals | 18 | 10 | 180 |
| sensitivity | 4 difficult scenarios, horizon and warm-up × 4 | 4 | 10 | 40 |
| sizing_verification | 150 kbit/s, 7 arrival rates around each predicted limit, added **after** the freeze | 21 | 10 | 210 |

In total: 250 configurations, 1,600 replications and 196 million simulated packets.

**Manifests**: `configuration_manifest.csv` and `sizing_verification_manifest.csv`.

**Configuration identifiers** (`config_id`) are frozen keys copied from the original manifest.
Their tokens are French abbreviations kept for traceability, for example:
- `entrainement` = train;
- `raf` = bursty ("rafales");
- `cst` / `bim` = constant / bimodal.

The full glossary is in `twin/plan.py` and [MIGRATION.md](MIGRATION.md).

**Seeds**: seed = partition base + 100 × configuration index + r. The bases are 100,000 (train),
200,000 (validation), 300,000 (test_A), 400,000 (test_B), 500,000 (sensitivity) and 600,000
(sizing_verification).

**Programmatic checks** (`twin.plan.check_partitions`, `verify_sprint2.py`):
- identifiers, parameters and seeds are disjoint across partitions;
- every replication of a configuration belongs to a single partition;
- the evaluated model is the frozen model (SHA-256);
- no test file existed when the model was frozen.

## 4. Features, references and learned model

**Input features**: only the experiment specification.
- Given: C, mean packet size, λ, packet-size distribution, arrival process.
- Computed from them: E[S] = size / C, ρ = λ·E[S], cs² of the distribution, burst size.
- Excluded: no output measurement, no seed, no partition name. The list of features used is
  written in `selected_model.json` and checked by program.

**Normalised target**: y = W / E[S]. Changing C only changes the time unit of the queue: at the
same ρ and traffic shape, the whole trajectory is the same, stretched by E[S]. The test
`test_scale_invariance` checks this to 10⁻⁹ with the same seed. An unseen capacity such as
150 kbit/s therefore falls on points already known in normalised units.

**Methods compared**:
- **Naive**: the mean of the training delays, i.e. 319.6 ms.
- **Analytic**: M/G/1, i.e. W = E[S] + ρ·E[S]·(1 + cs²) / (2(1 − ρ)). It reduces to M/M/1 for
  cs² = 1 and to M/D/1 for cs² = 0, and it is exact with Poisson arrivals.
- **Learned models**, two families, fitted on the train partition (one row per configuration,
  equal weight):
  - linear regression on functions of x = ρ/(1 − ρ);
  - k nearest neighbours.

**Selection on validation** (MAE in ms, `model_selection.csv`):

| Candidate | Validation MAE (ms) |
|---|---|
| LR1 normalised: 1, x | 56.8 |
| LR2 normalised: 1, x, cs²·x | 7.1 |
| **LR3 normalised: 1, x, cs²·x, x², cs²·x² (selected)** | **5.6** |
| LR2 without normalisation (ms) | 144.7 |
| kNN k = 1, 3, 5 normalised | 66.1 / 41.6 / 29.1 |
| kNN k = 1, 3, 5 in ms (C, λ, cs²) | 46.4 / 63.1 / 120.5 |
| *for information*: naive / analytic | 225.9 / 4.2 |

**Selected model (LR3)**: W/E[S] = 1.006 + 0.4947·x + 0.4955·cs²·x + 0.0002·x² + 0.0024·cs²·x².

**Reading**:
- The learned model **recovers the Pollaczek-Khinchine structure from the data alone**, whose
  coefficients are 1; 0.5; 0.5; 0; 0.
- The normalisation is decisive: in milliseconds, the same regression goes from 7.1 to 144.7 ms
  of validation MAE.
- The kNN models interpolate poorly on a curve this steep near saturation, with only 8 loads per
  curve.
- The learned model **does not beat** the theory on Poisson arrivals: this is expected, since the
  theory is exact there.

**Arrival process absent from training**:
- Training contains only Poisson arrivals (burst size = 1). The model has therefore learned no
  coefficient for bursts and uses only (ρ, cs²).
- A bursty configuration and its Poisson twin produce **exactly the same effective inputs**, hence
  the same prediction, while the measured delays differ by a factor of 2.4 to 3.7. The column
  `prediction_identical_to_twin` of `test_B_paired.csv` confirms this for all 18 pairs.

## 5. Test results (`metrics.csv`, `test_predictions.csv`)

Convention: error = prediction − simulated mean. A positive bias means the method overestimates
the delay (pessimistic). Every configuration has the same weight.

| Partition | Method | MAE (ms) | Bias (ms) | Mean relative error | False reassurances (of which 95% CI entirely > 400) |
|---|---|---|---|---|---|
| Test A (27) | naive | 177.4 | +41.1 | 150% | 7 (6) |
| Test A | analytic M/G/1 | **3.9** | +0.6 | 0.9% | 0 |
| Test A | LR3 model | 5.5 | +4.1 | 1.1% | 0 |
| Test B (18) | naive | 284.0 | −230.2 | 45% | 11 (10) |
| Test B | analytic, approximation ignoring bursts | 355.3 | −355.3 | 64% | 10 (9) |
| Test B | LR3 model | 355.1 | −355.1 | 64% | 10 (9) |

**Model MAE by load band**:
- Test A:
  - low (ρ < 0.6): 0.2 ms;
  - intermediate: 0.3 ms;
  - high (ρ ≥ 0.85): 9.8 ms, against 6.9 ms for the theory.
- Test B:
  - low: 148.5 ms;
  - intermediate: 391.3 ms;
  - high: 794.1 ms.

**Test A** (unseen capacity, interpolation):
- This is a success. The model stays within 1 ms of the simulation below ρ = 0.85.
- No prediction is falsely reassuring.
- Two configurations have a 95% CI overlapping 400 ms and cannot be decided:
  - exponential at ρ = 0.89: 394.9 ± 20.4 ms;
  - constant at ρ = 0.945: 402.6 ± 11.5 ms.

**Test B** (bursty arrivals): a clear failure, and a predictable one.
- The model and the analytic formula systematically underestimate the delay: the measured
  bursty/Poisson ratio ranges from 2.4 to 3.7.
- There are 10 falsely reassuring predictions, 9 of them with a clearly established crossing. The
  tenth is the exponential case at ρ = 0.60: 400.5 ± 3.8 ms, whose CI overlaps 400 ms.
- The naive reference has a lower MAE on B **by chance**: its constant value (320 ms) happens to
  be closer to the delays inflated by bursts. It remains unusable (MAE of 177 ms on A).

**Assumptions of the analytic formula violated by bursty arrivals**:
- arrivals are no longer a Poisson process;
- they are no longer individual and independent: 4 packets arrive simultaneously;
- interarrival times are no longer exponential (SCV = 7);
- counts are overdispersed.

It is therefore used on B only as an **approximation**, whose error is measured above.

**Largest error: Test B, constant sizes, ρ = 0.88.**
- Simulation: 1,091.8 ± 40.0 ms. Model: 297.3 ms, i.e. −794 ms, a factor of 3.7.
- Network explanation:
  - each packet waits on average for (B − 1)/2 = 1.5 packets of its own burst;
  - at the burst level, the variability term grows from (1 + cs²) to (B + cs²);
  - for constant sizes (cs² = 0), the queueing wait is therefore multiplied by about 4 at high
    load, against (4 + 1)/(1 + 1) = 2.5 for exponential sizes.
- This explanation is **supported**: the exact M^X/G/1 formula (fixed burst size) reproduces the
  18 simulated means within 3% (`sim_vs_MXG1_pct`). It also explains the measured ratios: 2.4 to
  2.5 for exponential, 2.6 rising to 3.7 for constant.
- This formula uses the burst size, which is absent from training. It serves only to check the
  simulator and explain the error, outside the comparison.

**Largest Test A error: exponential, ρ = 0.945, 150 kbit/s.**
- Simulation: 735.8 ± 36.2 ms. Model: 801.8 ms (+66 ms). Theory: 775.8 ms (+40 ms).
- Two plausible causes:
  1. The x² terms of LR3, fitted on noisy training points at ρ ≥ 0.92, add about 0.77·E[S], i.e.
     about 33 ms, to the theory. LR3 beat LR2 by only 1.5 ms in validation: this is a **plausible
     slight overfit**, which would make any extrapolation beyond ρ = 0.95 risky.
  2. The simulated mean is 5% below the theory, about 1.1 CI, which is typical of the large
     variance at high load.
- The error is on the pessimistic side.

## 6. Capacity planning at 150 kbit/s, a capacity never seen in training

**Procedure**:
1. For each packet-size distribution (Poisson arrivals), the frozen model gives the largest λ
   whose predicted mean system delay is strictly below 400 ms. The search step is 0.001
   packets/s. The predicted curve was checked to be increasing and to cross the threshold only
   once before saturation.
2. The prediction is **recorded** (`sizing_prediction.csv`, with the model hash).
3. Only then are 7 arrival rates simulated with **new seeds** (600,000 and above), at
   λ_predicted + {−0.8; −0.4; −0.2; 0; +0.2; +0.4; +0.8} packets/s, with 10 replications each.

| Distribution | Predicted λ limit (model) | ρ | M/G/1 theory | 95% CI entirely below 400 ms up to | At the predicted point | CI entirely above from | Measured crossing |
|---|---|---|---|---|---|---|---|
| exponential | **20.909** | 0.892 | 20.937 | 20.709 (375.0 ± 11.6 ms) | 393.3 ± 15.7 (undetermined) | 21.109 (446.9 ± 22.3) | ]20.71; 21.11[ |
| constant | **22.120** | 0.944 | 22.117 | 21.920 (347.8 ± 13.2) | 394.2 ± 11.9 (undetermined) | 22.320 (477.1 ± 30.7) | ]21.92; 22.32[ |
| bimodal | **21.101** | 0.900 | 21.127 | 20.901 (372.0 ± 10.1) | 394.6 ± 10.3 (undetermined) | 21.301 (434.3 ± 15.5) | ]20.90; 21.30[ |

**Conclusion**:
- For all three distributions, the predicted limit falls **inside** the measured crossing interval.
- The points 0.2 packets/s below are clearly below 400 ms, and those 0.2 packets/s above clearly
  above.
- The simulated means increase with λ.

**Precision allowed by the measurements**:
- About ± 0.2 packets/s, i.e. ± 1% of the arrival rate. It is set by the verification step and by
  the CI of ± 10 to 16 ms near the threshold.
- The difference between model and theory (at most 0.03 packets/s) is far finer than what the
  simulation can resolve.
- The model is very slightly conservative.

## 7. Warm-up and horizon (`sensitivity.csv`)

Four difficult scenarios were repeated with the horizon and the warm-up multiplied by 4:

| Scenario | Standard duration | Duration × 4 | Difference | Conclusion relative to 400 ms |
|---|---|---|---|---|
| bursty, exponential, ρ = 0.70, 100 kbit/s | 535.1 ± 9.7 | 537.4 ± 6.9 | +0.4% | above in both cases |
| bursty, exponential, ρ = 0.88, 100 kbit/s | 1,331.8 ± 50.8 | 1,317.3 ± 29.7 | −1.1% | above in both cases |
| Poisson, exponential, ρ = 0.89, 150 kbit/s | 394.9 ± 20.4 | 391.5 ± 5.1 | −0.9% | undetermined → below 400 ms |
| Poisson, exponential, ρ = 0.95, 300 kbit/s (5 standard replications) | 413.6 ± 29.3 | 425.1 ± 10.2 | +2.8% | undetermined → above |

- Longer runs **do not move the means**: all CIs overlap. They **narrow the intervals**.
- The two "undetermined" cases at standard duration are therefore too uncertain to decide without
  longer runs. Their theory values are 387.9 and 426.7 ms respectively.
- In train and validation, 7 configurations also have a CI overlapping 400 ms; they are marked
  "undetermined" in the summaries.

## 8. Checks run

- **33 unit tests** (16 for Sprint 1, unchanged, and 17 for Sprint 2):
  - generators: mean packet size and cs² of the three distributions, mean service time at 3
    capacities, offered arrival rate for Poisson and bursty arrivals, irregularity of bursts;
  - the Sprint 2 Poisson + exponential path **replays Sprint 1 exactly**;
  - reproducibility;
  - M/D/1, bimodal M/G/1 and M^X/G/1 within ± 3 standard errors;
  - W = Wq + S;
  - scale invariance;
  - the regression recovers the P-K coefficients;
  - allowed features;
  - same input → same prediction;
  - M/M/1 arrival-rate limit = 13.124 at 100 kbit/s, the exact value 13.125 being excluded;
  - detection of a partition overlap.
- **`verify_sprint2.py`**:
  - files present and counts per configuration;
  - summaries recomputed from the raw CSV files;
  - predictions, metrics and arrival-rate limits recomputed from the frozen model;
  - figures re-plotted from the CSV files and byte-identical;
  - hash chain of the original freeze records and their identity with the regenerated records.
- **Maximum observed system occupancy**: 215 packets, confirming that the unlimited queue is never
  a limitation.

## 9. Generalisation limits and failure conditions

- **Unknown arrival process**: this is the main failure (Test B). A model trained on Poisson
  arrivals cannot invent the effect of bursts. It needs either bursty data in training (for
  example B = 2 and 8, testing B = 4) or a theoretical structure, such as a "burst size" feature
  derived from M^X/G/1.
- **Outside the domain**: the model was trained for ρ ∈ [0.10; 0.95], C ∈ [64; 300] kbit/s, a mean
  packet size of 800 bytes and cs² ∈ {0; 0.83; 1}. Beyond ρ = 0.95, the x² terms amplify the error.
  Another mean packet size or a capacity outside the range has never been tested.
  `predict_delay.py` prints a warning in these cases.
- **No gain over the theory** for Poisson arrivals: the value of the learned model is to recover
  the physics from data and to remain applicable where measurements exist but no formula does.
  The latter still has to be demonstrated with realistic traffic profiles.
- **Uncertainty near 400 ms**: with 10 replications, the decision is reliable only to about
  ± 0.2 packets/s at 150 kbit/s. A mean system delay below 400 ms guarantees nothing packet by
  packet: the fraction of packets above 400 ms is recorded (`fraction_packets_W_above_400ms`) but
  was not modelled.
- **Outside the scope of this sprint**: losses, finite buffers, several links, and a test
  combining an unseen capacity with bursty arrivals.
