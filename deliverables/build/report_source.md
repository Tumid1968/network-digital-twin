::abstract
This report asks whether a data-driven digital twin of a single network link can predict the mean system delay of packets, defined as waiting time plus transmission (service) time, and support a capacity-planning decision under a 400 ms mean-delay target. We first validate a discrete-event FIFO simulator against M/M/1 queueing theory and against the course simulator QSim. We then generate 250 simulated configurations (1,600 replications, about 196 million packets), train a regression model on the delay expressed in units of the mean service time, freeze it, and test it on configurations that were set aside before training. On an unseen 150 kbit/s link (Test A), the learned model reaches a mean absolute error of 5.5 ms, close to the 3.9 ms of the exact analytical baseline, and its predicted 400 ms arrival-rate limits fall inside the intervals measured afterwards with independent simulations (resolution ±0.2 packet/s). When packets arrive in bursts of four (Test B), the same model underestimates the delay by a factor of 2.4 to 3.7 and gives 10 falsely reassuring decisions out of 18, because nothing in its inputs describes burstiness. The twin is useful for interpolating between known link capacities under the traffic it was trained on, but its predictions need an explicit warning whenever the arrival process differs from the training data.

# 1. Problem statement and objectives

A network engineer who provisions an access link has to answer a simple-sounding question: how much traffic can this link carry before packets wait too long? In this project the target is expressed as a mean: the average time a packet spends at the output port of a router, from its arrival until the last bit has been transmitted, must stay strictly below 400 ms. The answer depends on the link capacity, on the packet sizes and on how regularly packets arrive. Queueing theory gives closed-form answers for idealised traffic, and a simulator gives answers for any traffic we can describe, but a simulation run takes time and must be repeated for every new configuration.

A network digital twin addresses this gap. In the sense used by the project guidelines [1], it is a simplified model of a network built from data produced by a simulator or an experimental network, which can then predict performance for configurations that were not run. Our twin is deliberately small: one FIFO output link with one transmitter, whose behaviour we reproduce with a discrete-event simulator. A predictive model is trained on simulation results and then asked to predict the mean delay of configurations it has never seen. The predictor is only a means to an end: the project question is whether such a twin can support the 400 ms capacity-planning decision, and when it cannot.

The study is organised around three questions.

- **Q1. Validity of the reference.** Can our simulator reproduce established queueing results, and does it agree with QSim, the simulator distributed with the course lab [2]? A twin trained on a wrong simulator would learn the wrong network, so this question comes first.
- **Q2. Transfer to an unseen capacity.** Can a model trained only on simulation data at 64, 100, 200 and 300 kbit/s predict the mean system delay of a 150 kbit/s link that was withheld from training, and can its prediction be used to choose a maximum arrival rate?
- **Q3. Robustness to a different arrival process.** What happens to prediction accuracy, and to the 400 ms decision, when packets arrive in bursts instead of one at a time?

The objectives that follow from these questions are: (i) build a reproducible reference simulator and compare it with M/M/1 theory and QSim; (ii) define a controlled experimental plan in which the training, validation and test configurations are fixed before any model is fitted; (iii) compare a learned predictor with a naive baseline and with an analytical baseline; (iv) record a capacity-planning prediction before verifying it with independent simulations; and (v) identify the conditions in which the twin succeeds or fails. The primary metric throughout is the mean system delay in milliseconds. Losses, finite buffers and multi-hop paths are outside the scope of this work.

# 2. Related concepts and networking background

## 2.1 Delay at an output port

The delay of a packet crossing a router is usually decomposed into processing, queueing, transmission and propagation delay [3]. Processing and propagation do not depend on the traffic load, whereas queueing delay grows rapidly as the load approaches the link capacity. This project isolates the two load-dependent components at a single output port. The transmission time of a packet, called its service time S, is its size in bits divided by the link capacity C in bits per second. The waiting time Wq is the time the packet spends in the buffer before its transmission starts. The mean system delay is the sum of the two:

::eq W = Wq + S,   E[S] = (mean packet size) / C

With the baseline values of the lab sheet [2] (C = 100 kbit/s and a mean packet size of 800 bytes, i.e. 6,400 bits), the mean service time is E[S] = 6,400 / 100,000 = 0.064 s, so the link can transmit at most μ = 1/E[S] = 15.625 packets per second on average. We call μ the service rate and λ the arrival rate, both in packets per second.

## 2.2 Offered load and stability

The offered load ρ = λ/μ = λ·E[S] is the fraction of time the link would need to be busy to carry the traffic. A queue with an unlimited buffer has a steady state only if ρ < 1 [3]. Near ρ = 1, a small increase in traffic causes a large increase in delay, which is exactly where capacity-planning decisions are made. Lecture 2 states this behaviour with Kendall's notation A/S/c/B, where A and S describe the arrival and service processes (M for Markovian, D for deterministic), c is the number of servers and B the number of waiting places [3].

## 2.3 Queueing formulas used as baselines

For Poisson arrivals and exponential service (M/M/1 with an unlimited buffer), the mean system delay, the mean waiting time and the mean number of packets in the system are [3]:

::eq W = 1 / (μ − λ),   Wq = ρ / (μ − λ),   L = ρ / (1 − ρ)

For constant service times (M/D/1), the mean waiting time is half the M/M/1 value: Wq = ρ / (2μ(1 − ρ)) [3]. Both are special cases of the Pollaczek-Khinchine formula for Poisson arrivals and a general service-time distribution (M/G/1). Writing c_s² for the squared coefficient of variation of the service time (variance divided by the squared mean), it reads:

::eq W = E[S] + ρ·E[S]·(1 + c_s²) / (2(1 − ρ))

With c_s² = 1 this gives the M/M/1 result and with c_s² = 0 the M/D/1 result. The lecture gives only these two special cases. We use the general form as our analytical baseline because one of our packet-size distributions is neither exponential nor constant, and we check it against simulation rather than assuming it. The formula makes two assumptions that matter later: arrivals form a Poisson process, so packets arrive one at a time and independently of each other, and service times are independent of arrivals.

Little's law, L = λW, links the time-averaged number of packets in the system to the mean delay per packet [3]. It holds for any stable system and does not depend on the traffic distributions, which makes it a useful internal check of a simulator.

## 2.4 Burstiness

Real traffic is often burstier than a Poisson process: several packets can arrive almost together, for example when a sender transmits a window of packets back to back. Lecture 2 illustrates that two arrival processes with the same mean rate can produce very different queues [3]. A burst raises the delay for two reasons. A packet that arrives in a burst must wait for the packets of its own burst that are served before it, and bursts make the total work arriving in a short interval more variable. Section 6.3 returns to the formula that quantifies both effects for bursts of fixed size.

# 3. Methodology and design choices

## 3.1 Reference simulator

The simulator models one FIFO output link with one transmitter and an unlimited buffer, starting empty at time zero. For each packet i we draw an interarrival time and a packet size, compute the service time as size divided by capacity, and apply the FIFO recursion:

::eq start_i = max(arrival_i, end_(i−1)),   end_i = start_i + S_i

The delay of packet i is end_i − arrival_i, its waiting time is start_i − arrival_i, and the check W = Wq + S is made for every packet (the largest difference observed is below 10⁻⁹ s, i.e. floating-point rounding). Random numbers come from NumPy generators seeded explicitly: each replication receives one integer seed, from which two independent streams are derived, one for arrival times and one for packet sizes. The same seed therefore reproduces the same packets exactly. All computations are done in seconds; results are reported in milliseconds.

Measurement windows were defined before any result was examined. The mean delay is averaged over the packets that arrive in the observation window [a, b], counting each packet's full sojourn even if it leaves after b. Utilisation and the mean number in system L are time averages over [a, b] only: a packet already present at a counts only for its time inside the window, and sojourns that extend beyond b are truncated. Because L and W are measured in two different ways, Little's law provides an independent consistency check. We also record the maximum number of packets in the system, including the one being transmitted. The lab sheet specifies a buffer of 10⁶ packets; the largest occupancy observed in all our simulations is 236 packets, so treating the buffer as unlimited has no effect.

## 3.2 Traffic generation

Poisson arrivals are generated from exponential interarrival times with mean 1/λ. The lab sheet describes the packet size as "Poisson distributed" [2]. Taken literally, a Poisson number of bits with mean 6,400 would have a standard deviation of only 80 bits, giving an almost constant service time. We adopt the interpretation that matches the M/M/1 exercise: a continuous exponential size with mean 6,400 bits. Section 5.1 shows that QSim's output supports this choice.

For the predictive twin we use three packet-size distributions with the same mean of 800 bytes:

- **exponential**, c_s² = 1, the M/M/1 case;
- **constant**, c_s² = 0, the M/D/1 case;
- **bimodal**, 40-byte packets (acknowledgements) with probability 35/73 and 1,500-byte packets (Ethernet MTU) otherwise, which gives a mean of exactly 800 bytes and c_s² = 0.83125.

The bursty arrival process, used only in Test B, delivers packets in bursts of B = 4 packets that arrive at the same instant. Burst instants form a Poisson process with rate λ/4, so the mean arrival rate is exactly λ, as in the Poisson case. We verified this both by construction and by measurement: the observed arrival rate of every configuration is within 0.46% of the specified rate for bursty traffic and within 0.70% for Poisson traffic, which is consistent with counting noise. A test also confirms that bursty arrivals are more irregular: the squared coefficient of variation of interarrival times is 7 (2B − 1) instead of 1, and the variance-to-mean ratio of packet counts over 10 s windows is about 4 instead of 1.

## 3.3 Warm-up, horizon and replications

A simulation that starts empty underestimates the steady-state delay until the queue has reached its typical level. In Sprint 1, Experiment A reproduces the lab-sheet question about simulation length and deliberately uses no warm-up, so that the effect of the empty start remains visible. For all other experiments, the horizon and the warm-up are fixed in units of the mean service time: the horizon is 156,250·E[S] and the warm-up 7,812.5·E[S], i.e. 10,000 s and 500 s at 100 kbit/s. Every capacity therefore sees the same expected number of packets at the same load. We test this choice by repeating four difficult scenarios with both the horizon and the warm-up multiplied by four (Section 5.6).

Each configuration is replicated with independent seeds. We report the mean over replications, the standard deviation between replications, and the half-width of a Student 95% confidence interval (CI) on the mean. The interval assumes that replication means are independent and roughly Gaussian, which is reasonable for long runs. All seeds were fixed in advance by a documented rule, and no replication was discarded.

## 3.4 Baselines and the learned predictor

We compare three predictors of the mean system delay:

- a **naive baseline**, which predicts the mean delay of all training configurations (319.6 ms) whatever the input;
- an **analytical baseline**, the M/G/1 formula of Section 2.3, which needs only ρ, c_s² and E[S] and is exact in expectation for Poisson arrivals;
- a **learned model**, fitted to simulation results only.

The inputs available to any predictor are the specification of the experiment, known before simulation: link capacity, mean packet size, arrival rate, packet-size distribution and arrival process, together with quantities computed from them (E[S], ρ, c_s² and the burst size). Measured outputs such as the observed delay, occupancy or utilisation, seeds and partition names are never used as inputs, and the code checks this list.

The central design choice is the target. Instead of predicting the delay in milliseconds, the model predicts the delay measured in units of the mean service time, y = W / E[S], and converts back afterwards. In plain terms: changing the capacity of a FIFO link changes only the speed of its clock. If a 300 kbit/s link and a 64 kbit/s link carry the same offered load with the same traffic shape, everything that happens on the fast link happens on the slow link too, only stretched in time by the ratio of their service times. Counted in "packet transmission times", the two delays are the same number.

Our data show this directly. At ρ = 0.75 with exponential packet sizes, the measured mean delay is 399.7 ms on the 64 kbit/s link (E[S] = 100 ms) and 86.8 ms on the 300 kbit/s link (E[S] = 21.3 ms). The delays differ by a factor of 4.6, but divided by E[S] they become 4.00 and 4.07: the same number, close to the M/M/1 value 1/(1 − 0.75) = 4. This is why a 150 kbit/s link, never seen in training, is not unknown territory for a model that works in these units. For example, at ρ = 0.80 with exponential sizes the selected model predicts y = 5.01 service times; with E[S] = 6,400/150,000 s = 42.7 ms this becomes a predicted delay of 213.7 ms, and the independent Test A simulation measured 213.6 ± 2.3 ms. A test in the code confirms the scaling exactly: with the same seed and the same ρ, two capacities give the same W/E[S] to within 10⁻⁹.

We compared two families of learned models, both fitted with one row per training configuration and equal weights:

- **linear regression** on functions of x = ρ/(1 − ρ), the quantity that diverges as the link saturates. Three nested feature sets were tried: LR1 uses (1, x); LR2 adds c_s²·x; LR3 adds x² and c_s²·x². A fourth variant, LR2 with a raw millisecond target instead of the normalised one, isolates the effect of normalisation;
- **k nearest neighbours** (k = 1, 3, 5) on standardised inputs, either (ρ, c_s²) with the normalised target or (C, λ, c_s²) with the raw millisecond target.

Linear regression on x was chosen because it is simple enough to explain and because its coefficients can be compared with theory; k nearest neighbours represents a model that assumes no functional form at all.

## 3.5 Partitions, selection and freezing

Every configuration was assigned to exactly one partition in a manifest written before any model was fitted. All replications of a configuration belong to the same partition, and a program checks that identifiers, parameter sets and seeds never overlap across partitions.

- **Training** (96 configurations, 5 replications each): capacities 64, 100, 200 and 300 kbit/s; three packet-size distributions; Poisson arrivals; ρ in {0.10, 0.35, 0.60, 0.75, 0.83, 0.88, 0.92, 0.95}.
- **Validation** (84 configurations, 5 replications): same capacities and distributions, but loads that are not in the training set, ρ in {0.25, 0.50, 0.70, 0.79, 0.855, 0.90, 0.935}. It is used only to choose among the candidate models.
- **Test A** (27 configurations, 10 replications): an unseen capacity, 150 kbit/s, with the three training distributions, Poisson arrivals and nine loads from 0.15 to 0.945.
- **Test B** (18 configurations, 10 replications): bursty arrivals at 100 kbit/s, with exponential and constant packet sizes, at nine loads that already appear in training or validation with Poisson arrivals. Each Test B configuration therefore has a Poisson "twin" with the same capacity, load and size distribution, so the effect of the arrival process is isolated.

The candidate with the lowest validation mean absolute error was selected, its parameters were written to a file, and the file's SHA-256 hash was recorded in a freeze log before any test configuration was simulated. Section 5.4 uses the original freeze records to document this order.

## 3.6 Evaluation and uncertainty

The main metric is the mean absolute error (MAE) in milliseconds, with every test configuration weighted equally. The signed bias is the mean of prediction minus simulated mean, so a positive bias means the predictor overestimates the delay and errs on the safe side. Because the decision is about 400 ms, we also count false reassurances: configurations where a predictor says "below 400 ms" while the simulated mean is above 400 ms. We distinguish crossings that are clearly established, where the whole 95% CI of the simulated mean is above 400 ms, from cases where the CI overlaps 400 ms and the simulation itself cannot decide.

# 4. Experimental setup, parameters, assumptions and tools

The common setting is a single FIFO output link with one transmitter, an unlimited buffer, a mean packet size of 800 bytes and an empty system at time zero. Capacities use the decimal convention of the lab sheet (100 kbit/s = 100,000 bit/s). Table 1 summarises the experiments; Sprint 1 corresponds to Q1 and Sprint 2 to Q2 and Q3.

::table Table 1. Experiments, parameters and replications.
| Experiment | Capacity C | Traffic | Loads or arrival rates | Duration and warm-up | Replications |
| Sprint 1, Exp. A (lab exp. 1) | 100 kbit/s | Poisson, exponential sizes | λ = 10 packets/s | 10, 100, 1,000, 10,000 s; no warm-up | 10 per duration |
| Sprint 1, Exp. B (lab exp. 2) | 100 kbit/s | Poisson, exponential sizes | λ = 1, 4, 7, 10, 13, 14, 15 + extra points 12.5 to 13.5 | 10,000 s; 500 s warm-up | 10 per rate |
| Sprint 1, QSim | 100 kbit/s | QSim options "p" and "c" | as Exp. A and B | as Exp. A and B; no warm-up | 5 per setting |
| Sprint 2, training | 64, 100, 200, 300 kbit/s | Poisson; exponential, constant, bimodal | 8 loads, 0.10 to 0.95 | 156,250·E[S]; 7,812.5·E[S] | 5 (96 configurations) |
| Sprint 2, validation | 64, 100, 200, 300 kbit/s | as training | 7 other loads, 0.25 to 0.935 | as training | 5 (84 configurations) |
| Sprint 2, Test A | 150 kbit/s | as training | 9 loads, 0.15 to 0.945 | as training | 10 (27 configurations) |
| Sprint 2, Test B | 100 kbit/s | bursts of 4; exponential, constant | 9 loads, 0.10 to 0.88 | as training | 10 (18 configurations) |
| Sprint 2, sensitivity | 100, 150, 300 kbit/s | 4 difficult scenarios | — | horizon and warm-up × 4 | 10 (4 configurations) |
| Sprint 2, sizing verification | 150 kbit/s | Poisson; 3 distributions | 7 rates around each predicted limit | as training | 10 (21 configurations) |

In total, Sprint 2 simulated 250 configurations, 1,600 replications and about 196 million packets. A pilot batch of 24 heavy replications, run before the plan was fixed, showed that the full plan would take about one minute on the 12 logical cores of the test machine, so a full product of capacity, distribution and load was affordable. We nevertheless kept only eight training loads and seven validation loads per curve. Replications run in parallel, but results are written in manifest order, so the output files do not depend on the number of cores.

The simulator and the twin are written in Python 3.13.5 with NumPy 2.5.5 and Matplotlib 3.11.2 [5], and run under Windows 11 from PowerShell. Every result in this report is produced by two entry points, one per sprint, which also run the deliverable checks: summaries recomputed from the raw per-seed files, predictions recomputed from the frozen model file, and figures re-plotted from the CSV files and compared byte for byte. A test suite of 33 targeted checks covers a hand-computed FIFO example, units, input validation, the theoretical reference values, reproducibility, Little's law, the traffic generators, the scale invariance described above, and the partition checks. The full commands are given in Appendix A.

QSim [4] was run from an isolated copy of the executable distributed with the lab, without modifying the original installation. It accepts no seed: two launches within the same clock second gave identical output, so successive launches were spaced by at least 1.1 s, and no duplicate output occurred in 60 runs. Its results cannot be reproduced exactly and are reported separately from the Python results.

The main assumptions are: Poisson arrivals except in Test B, packet sizes independent of arrivals, an unlimited buffer, a single link without propagation or processing delay, and the decision criterion applied to the mean delay rather than to individual packets.

# 5. Results

## 5.1 Q1: the simulator reproduces queueing theory and agrees with QSim

Experiment A repeats lab experiment 1 at λ = 10 packets/s (ρ = 0.64), where theory gives W = 177.8 ms. Short runs are far from this value: over 10 s, which is about 100 packets, the mean of ten replications is 147.9 ms, and individual replications range from 95.8 to 248.8 ms. Starting from an empty system removes waiting time at the beginning of each run, and with so few packets the result depends heavily on the random draw. The mean approaches the theory as the duration grows (173.5 ms at 100 s, 177.0 ms at 1,000 s), but the error does not shrink at every step: at 10,000 s the mean is 175.9 ms and its 95% CI, [174.7, 177.1] ms, narrowly excludes the theoretical value. A separate diagnostic with 100 additional seeds gave 178.13 ± 0.45 ms, consistent with theory. It also showed that the ten-replication estimate of the standard deviation (1.6 ms) understated the true dispersion (about 2.3 ms). We therefore read the 10,000 s result as an unlikely but possible sampling fluctuation, not as a bias, and we kept it in the results.

Experiment B sweeps the arrival rate with a 500 s warm-up (Figure 1). The simulated means agree with M/M/1 within 0.5% from λ = 1 to λ = 14, and within 2.4% at λ = 15 (ρ = 0.96), where the dispersion between replications reaches 15% of the mean. Little's law holds within 0.06% for every run of 1,000 s or more. In short runs the discrepancy reaches 6.6%, as expected from packets that straddle the window boundaries.

::figure figures/fig1_validation.png | Figure 1. Mean system delay versus arrival rate on the 100 kbit/s link (Sprint 1, Experiment B). Points are means over 10 replications with Student 95% confidence intervals; the black curve is M/M/1 theory and the red dashed line the 400 ms target. Panel (b) enlarges the region where the target is crossed; the dotted line marks the theoretical threshold λ* = 13.125 packets/s. Source: results_sprint1/experiment_B_summary.csv.

The figure shows that simulation and theory agree everywhere, and that the 400 ms target is crossed on the steep part of the curve. Theory places the threshold at λ* = μ − 1/0.4 = 13.125 packets/s. On the lab grid, the largest arrival rate whose simulated mean stays below 400 ms is 13 packets/s (379.2 ms), and 14 packets/s gives 618.4 ms. The extra points narrow the crossing: the 95% CI is entirely below 400 ms up to 13 packets/s and entirely above from 13.25 packets/s, while at 13.125 packets/s it contains 400 ms. Even below the threshold, an individual replication can exceed 400 ms, since 1 replication out of 10 does so at 13 packets/s in each series.

QSim agrees with both theory and our simulator (Table 2). With option "p", its mean delay is within 2% of M/M/1 from λ = 1 to 14 packets/s. With option "c" (constant packet size), it gives 120.4 ms against 120.9 ms for M/D/1. The "p" results are consistent with exponential service times and not with a literal Poisson number of bits, which would behave like M/D/1. This supports our interpretation of the lab sheet, although we cannot inspect QSim's code. Like our simulator, QSim also crosses 400 ms between 13 and 14 packets/s. The answer to Q1 is therefore positive: the simulator reproduces the established M/M/1 and M/D/1 results and agrees with the course simulator.

::table Table 2. Mean system delay (ms) at 100 kbit/s: theory, Python simulation (10 replications, 500 s warm-up) and QSim (5 runs, no warm-up), 10,000 s runs.
| λ (packets/s) | ρ | Theory | Python mean ± 95% CI | QSim mean (std) |
| 1 | 0.064 | 68.4 | 68.3 ± 0.6 | 68.3 (0.8) |
| 7 | 0.448 | 115.9 | 115.8 ± 0.6 | 116.4 (1.5) |
| 10 | 0.640 | 177.8 | 178.4 ± 0.9 | 179.6 (1.8) |
| 13 | 0.832 | 381.0 | 379.2 ± 12.4 | 377.4 (6.9) |
| 14 | 0.896 | 615.4 | 618.4 ± 20.2 | 604.1 (27.7) |
| 15 | 0.960 | 1,600.0 | 1,638.9 ± 173.2 | 1,695.3 (545.8) |
| 10, constant size ("c") | 0.640 | 120.9 (M/D/1) | — | 120.4 (0.4) |

## 5.2 Model selection on the validation partition

Figure 2 compares the validation error of every candidate. The selected model is LR3, with a validation MAE of 5.6 ms. In service-time units it reads:

::eq W/E[S] = 1.006 + 0.4947·x + 0.4955·c_s²·x + 0.0002·x² + 0.0024·c_s²·x²,   x = ρ/(1 − ρ)

::figure figures/fig2_model_selection.png | Figure 2. Validation mean absolute error of each candidate predictor (log scale). Grey bars are the two baselines, light blue bars the learned candidates and the dark blue bar the selected model. Source: results_sprint2/model_selection.csv.

The reader should notice two things in Figure 2. First, normalisation matters more than model family. The same LR2 regression has a validation MAE of 7.1 ms with the normalised target and 144.7 ms when it predicts milliseconds directly, because a single line in milliseconds cannot fit four capacities whose delays differ by a factor of almost five. Second, k nearest neighbours performs poorly (29 to 120 ms), because with eight loads per curve it must interpolate across steps on a curve that is very steep near saturation.

The fitted coefficients are themselves a result. Without being given the formula, the regression recovered almost exactly the Pollaczek-Khinchine structure, whose coefficients would be 1, 0.5, 0.5, 0 and 0. The two small x² terms were fitted on noisy high-load training points and improved the validation error over LR2 by only 1.5 ms. The analytical baseline, with a validation MAE of 4.2 ms, was better than every learned candidate. It was reported for reference but was not eligible for selection, since the purpose was to test a model learned from data.

The selected predictor uses three inputs: the offered load ρ, the squared coefficient of variation c_s² of the packet-size distribution, and the mean service time E[S], which converts W/E[S] back to milliseconds. The capacity, the mean packet size and the arrival rate enter only through E[S] and ρ. The burst size, although available, is not used: every training configuration has Poisson arrivals, so it was constant in training and no coefficient could be learned for it.

## 5.3 Q2: transfer to an unseen 150 kbit/s link (Test A)

Table 3 and Figure 3a summarise the 27 Test A configurations. The learned model has an MAE of 5.5 ms and a bias of +4.1 ms, against 3.9 ms and +0.6 ms for the analytical baseline. The naive baseline is unusable, with an MAE of 177.4 ms and 7 falsely reassuring decisions. Neither the analytical baseline nor the learned model gives any false reassurance. Below ρ = 0.85, the learned model is within 0.3 ms of the simulated mean on average, and its median absolute error over all 27 configurations is 0.82 ms, compared with 1.14 ms for the formula.

::table Table 3. Test A (150 kbit/s, 27 configurations) and Test B (bursts of 4 at 100 kbit/s, 18 configurations). Error = prediction − simulated mean; false reassurance = predicted mean below 400 ms while the simulated mean is above 400 ms (in brackets: cases whose whole 95% CI is above 400 ms).
| Test | Predictor | MAE (ms) | Bias (ms) | Mean relative error | False reassurances |
| A | Naive (training mean) | 177.4 | +41.1 | 150% | 7 (6) |
| A | Analytical M/G/1 | 3.9 | +0.6 | 0.9% | 0 |
| A | Learned model LR3 | 5.5 | +4.1 | 1.1% | 0 |
| B | Naive (training mean) | 284.0 | −230.2 | 45% | 11 (10) |
| B | Analytical M/G/1, ignoring bursts | 355.3 | −355.3 | 64% | 10 (9) |
| B | Learned model LR3 | 355.1 | −355.1 | 64% | 10 (9) |

::figure figures/fig3_predicted_vs_simulated.png | Figure 3. Predicted versus simulated mean system delay for every test configuration (log scales). Points on the black diagonal are perfect predictions; points in the shaded region are falsely reassuring (predicted below 400 ms, simulated above). (a) Test A, unseen capacity. (b) Test B, bursty arrivals. Source: results_sprint2/test_predictions.csv.

In Figure 3a all points lie on the diagonal over a range from 46 ms to 736 ms. The largest error concerns exponential sizes at ρ = 0.945: the simulated mean is 735.8 ± 36.2 ms, while the model predicts 801.8 ms and the formula 775.8 ms. Two effects add up. The x² terms of LR3 add about 33 ms to the Pollaczek-Khinchine value at this load, and the simulated mean itself lies about one confidence half-width below theory, which is typical of the large variance at high load. This error is on the safe side. Two Test A configurations have a confidence interval that overlaps 400 ms: exponential sizes at ρ = 0.89 (394.9 ± 20.4 ms) and constant sizes at ρ = 0.945 (402.6 ± 11.5 ms). For these two, the simulation cannot say on which side of the target the true mean lies.

## 5.4 Capacity planning: a prediction recorded before verification

The engineering use of the twin is to answer the project question at 150 kbit/s: what is the largest arrival rate whose predicted mean delay stays strictly below 400 ms? For each packet-size distribution, the frozen model was evaluated on a grid of arrival rates with a step of 0.001 packet/s up to saturation. The program checked that the predicted curve is increasing and crosses 400 ms exactly once. The limits were then written to a file together with the hash of the model that produced them, and only afterwards were seven new arrival rates simulated around each limit with seeds never used before: the predicted limit and offsets of ±0.2, ±0.4 and ±0.8 packet/s, with 10 replications each.

The original records of the run, kept unchanged in the repository's provenance folder, document this order:

- the configuration manifest was frozen at 16:10:45 on 10 December 2026;
- the selected model was frozen at 16:11:07, with its SHA-256 hash in the freeze log, which also states that no test file existed at that moment;
- the test simulations were written at 16:11:23;
- the predicted limits were recorded at 16:11:24, citing the same model hash;
- the verification simulations were written at 16:11:32.

A verification program confirms that the hashes in the log are those of the preserved manifest and model files.

::table Table 4. Predicted 400 ms arrival-rate limits at 150 kbit/s (Poisson arrivals) and independent verification (10 replications per rate, new seeds). The model search step is 0.001 packet/s; the verification grid step is 0.2 packet/s.
| Packet sizes | Predicted limit (packets/s) | Theory limit | Highest rate clearly below 400 ms | At the predicted limit | Lowest rate clearly above 400 ms |
| Exponential | 20.909 (ρ = 0.892) | 20.937 | 20.709: 375.0 ± 11.6 ms | 393.3 ± 15.7 ms | 21.109: 446.9 ± 22.3 ms |
| Constant | 22.120 (ρ = 0.944) | 22.117 | 21.920: 347.8 ± 13.2 ms | 394.2 ± 11.9 ms | 22.320: 477.1 ± 30.7 ms |
| Bimodal | 21.101 (ρ = 0.900) | 21.127 | 20.901: 372.0 ± 10.1 ms | 394.6 ± 10.3 ms | 21.301: 434.3 ± 15.5 ms |

For all three distributions, the predicted limit falls inside the interval where the measured mean crosses 400 ms (Table 4, Figure 4). The rates 0.2 packet/s below the limit are clearly below the target and those 0.2 packet/s above are clearly above it, while at the limit itself the confidence interval contains 400 ms, as it should. The measured means also increase with the arrival rate.

These statements must be read at the right resolution. The model's limit is given to 0.001 packet/s only because that is the step of the search; the simulations can locate the crossing to within about ±0.2 packet/s, roughly ±1% of the arrival rate. The difference between the model's limit and the theoretical limit (at most 0.03 packet/s) is far below what our verification can resolve.

::figure figures/fig4_capacity_planning.png | Figure 4. Capacity planning at 150 kbit/s. Blue curves are the frozen model's predictions, recorded before the verification runs; black squares are the independent verification simulations (mean ± 95% CI over 10 replications); the dotted line is the predicted limit. Source: results_sprint2/sizing_prediction.csv and summary_sizing_verification.csv.

## 5.5 Q3: what happens with bursty arrivals (Test B)

Test B is a clear failure, and a predictable one. The model and the formula underestimate every configuration (bias −355 ms) and give 10 falsely reassuring decisions out of 18, 9 of which are clearly established (Table 3, Figure 3b). The naive baseline has a slightly lower MAE (284.0 ms), but only because its constant guess of 320 ms happens to be closer to delays inflated by bursts; it is still unusable, as Test A showed.

A single matched pair makes the failure concrete (Figure 5). Take the 100 kbit/s link at ρ = 0.70, λ = 10.94 packets/s, with exponential packet sizes. With Poisson arrivals, the measured mean delay is 214.1 ± 4.3 ms (validation configuration, 5 replications). With bursts of four packets, the same capacity, load and size distribution give 535.1 ± 9.7 ms (10 replications), 2.5 times more and clearly above the 400 ms target. The learned model predicts 213.2 ms in both cases, and the formula 213.3 ms. A planner relying on either would accept a load that violates the target.

::figure figures/fig5_burst_pair.png | Figure 5. One matched pair from Test B: same capacity (100 kbit/s), offered load (ρ = 0.70) and packet-size distribution (exponential); only the arrival process changes. Measured bars show means ± 95% CI. The batch-arrival formula on the right was computed after the test and is not available to the predictor. Source: results_sprint2/test_B_paired.csv.

Across all 18 pairs, the burst multiplies the measured delay by 2.4 to 2.5 for exponential sizes and by 2.6 to 3.7 for constant sizes, the factor growing with load. The model's prediction for each bursty configuration is identical to its prediction for the Poisson twin, which the code verifies for all 18 pairs.

## 5.6 Sensitivity to warm-up and horizon

Four difficult scenarios were repeated with horizon and warm-up multiplied by four: two bursty configurations (ρ = 0.70 and 0.88), the exponential Test A configuration at ρ = 0.89, and the most heavily loaded training configuration (300 kbit/s, ρ = 0.95). The means changed by −1.1% to +2.8%, and all confidence intervals overlapped. Longer runs therefore did not move the estimates, they only narrowed them. Two configurations that were undetermined at the standard duration became decided: the 150 kbit/s case at ρ = 0.89 moved to 391.5 ± 5.1 ms (below 400 ms) and the 300 kbit/s case at ρ = 0.95 to 425.1 ± 10.2 ms (above), consistent with their theoretical values of 387.9 and 426.7 ms. Close to the target, the standard runs are too short to decide on which side a configuration lies, but our conclusions do not depend on the warm-up choice.

# 6. Discussion and interpretation

## 6.1 A fair comparison with the analytical baseline

The analytical baseline wins Test A on MAE (3.9 ms against 5.5 ms), and this is the expected result. For Poisson arrivals and packet sizes independent of arrivals, the Pollaczek-Khinchine formula is exact in expectation, so its only error is the sampling noise of the simulation itself. It falls within the 95% CI of the simulated mean in 26 of the 27 Test A configurations, against 23 for the learned model. No model trained on noisy estimates of the same quantity can be expected to beat an exact formula on the formula's own ground. Most of the learned model's extra error comes from the high-load configurations, where its small x² terms add a few percent. On typical configurations the two are indistinguishable: the median absolute error is even slightly lower for the learned model (0.82 against 1.14 ms), and the learned model is closer to the simulation in 10 of the 27 cases. Its bias is positive, so on this test its mistakes overestimate the delay rather than underestimate it.

What Test A demonstrates is therefore not that learning beats theory, but that a model fitted to simulation data at four capacities transfers to a capacity it has never seen, with an error comparable to the exact solution and no false reassurance. This transfer is not an accident of interpolation between neighbouring capacities: the same regression trained on raw milliseconds fails (144.7 ms on validation). The transfer works because the target was expressed in units of the mean service time, which encodes the physical fact that capacity only rescales time. The learned coefficients then rediscover the structure of the theory from the data. The practical value of this result appears when a reliable formula does not exist but simulations or measurements do. Our experiment shows that the learning procedure and the normalisation are sound in a setting where the right answer is known. It does not show an advantage over theory in this setting.

## 6.2 The capacity-planning decision

The recorded limits pass an independent test: for each distribution, new simulations at 0.2 packet/s below and above the predicted limit fall clearly on the expected side of 400 ms. Two caveats bound this result. First, the precision of the verification (about ±0.2 packet/s) is set by the verification grid and by the 10 replications, not by the 0.001 packet/s step of the model's search. Claiming a limit of 20.909 packets/s means "about 20.9 ± 0.2 packets/s according to the evidence", not a value known to the third decimal.

Second, the target concerns a mean, which is different from the probability that an individual packet waits too long. At the predicted limits, where the mean delay is about 394 ms, the simulations show that 36% to 37% of packets have an individual delay above 400 ms. For exponential sizes this matches the M/M/1 result P(W > t) = exp(−(μ − λ)t), which gives e⁻¹ ≈ 0.37 when the mean equals t. Even at ρ = 0.70 with Poisson arrivals, where the mean is only 214 ms, 15% of packets exceed 400 ms. A requirement such as "95% of packets below 400 ms" would therefore lead to much lower admissible arrival rates. The twin as built predicts only the mean, and its answer must not be presented as a per-packet guarantee.

## 6.3 Why the twin fails on bursts

The model's failure on Test B is not a numerical accident but a matter of information. At prediction time the model receives ρ, c_s² and E[S]. A bursty configuration and its Poisson twin have identical values of all three, so the model must give them the same prediction. The burst size was in fact available as an input, but every training configuration had Poisson arrivals, so it never varied and no coefficient could be learned for it. The model has no way to know that a burst of four packets behaves differently from four independent packets. It is not making a poor estimate of a factor it knows about: it is extrapolating to a regime its training data never covered. The analytical baseline fails for the same reason: it assumes single, independent arrivals, and bursts violate this assumption, as well as the exponential interarrival times and the variability of arrival counts implied by a Poisson process.

After the test, we can explain the size of the error with a formula for arrivals in bursts of fixed size B (the M^X/G/1 queue). A packet waits on average for (B − 1)/2 packets of its own burst, and at the level of bursts the variability term of Pollaczek-Khinchine becomes (B + c_s²) instead of (1 + c_s²):

::eq W = E[S] + ρ·E[S]·(B + c_s²) / (2(1 − ρ)) + E[S]·(B − 1)/2

For exponential sizes the queueing term is multiplied by (4 + 1)/(1 + 1) = 2.5, and for constant sizes by (4 + 0)/(1 + 0) = 4 at high load. These factors match the measured ratios of 2.4 to 2.5 and up to 3.7. The formula reproduces all 18 simulated means within 3% and gives 533.3 ms for the matched pair of Figure 5, where 535.1 ms was measured. This is a retrospective explanation and should not be confused with a prediction. We derived and checked the formula after seeing the test results, and it uses the burst size, which our model had no means of using. It confirms that the simulator behaves correctly under bursts and that the missing information is the burst structure. It does not show that the twin could have predicted Test B.

## 6.4 Threats to validity

Several limits apply to the evidence. The training and validation partitions use five replications per configuration, so their targets carry sampling noise, especially above ρ = 0.9. With ten replications, the standard deviation itself is estimated imprecisely, as the Experiment A diagnostic showed. During development the Sprint 2 pipeline was run several times with the same fixed seeds and identical results. Between runs, only figure formatting and a floating-point rule in the limit search were changed: the candidate set, the selection rule, the partitions and the recorded limits did not change after test results were seen. Finally, all evidence comes from one simulator of one idealised link; it is validated against theory and QSim, not against measured traffic.

# 7. Conclusions, limitations and future work

We built a small network digital twin and answered three questions. **(Q1)** The discrete-event FIFO simulator reproduces M/M/1 and M/D/1 results within statistical uncertainty and agrees with the course simulator QSim, including the crossing of the 400 ms target between 13 and 14 packets/s on the 100 kbit/s lab link. **(Q2)** A linear model trained on simulated delays expressed in units of the mean service time transfers to an unseen 150 kbit/s link with an MAE of 5.5 ms and no false reassurance. The exact analytical baseline remains slightly better at 3.9 ms, as expected under its own assumptions. The model's 400 ms arrival-rate limits, recorded before verification, were confirmed by independent simulations to within ±0.2 packet/s for all three packet-size distributions. **(Q3)** When packets arrive in bursts of four, the twin underestimates the delay by a factor of 2.4 to 3.7 and gives 10 falsely reassuring decisions out of 18, because nothing in its training data describes burstiness.

The twin is therefore useful for one task: interpolating between known capacities for traffic like the traffic it was trained on. Its predictions need a warning whenever the arrival process, the packet-size distribution or the load range differ from training. Our prediction tool already prints such a warning for bursty traffic and for loads or capacities outside the training domain.

The main limitations are the idealised single-link model; the mean-delay criterion, which says nothing about the tail of the delay distribution; the training load range (ρ from 0.10 to 0.95), beyond which the quadratic terms would amplify errors; a single mean packet size of 800 bytes; and the absence of losses and finite buffers. Future work should first add arrival processes with different burst sizes to training (for example B = 1, 2 and 8) while keeping B = 4 for testing, so that the model can learn a burst feature instead of ignoring it. Two further steps follow: predict a delay percentile or the probability of exceeding 400 ms instead of the mean, which is closer to user experience, and calibrate the twin on measured traffic traces rather than simulated traffic only.

::refs
[1] H. Dutta, "Network: MESIIN475226 — Final Project Details and Guidelines," ESILV, course document (Final_Project_Guidelines.pdf), consulted pp. 1, 2 and 5.
[2] H. Dutta, "Project #2: Delay and Performance Analysis of Network Queuing Systems," ESILV lab sheet, 2026 (TP_2_Queueing.pdf), pp. 1–2.
[3] H. Dutta, "Computer Networks, Lecture 2: Queues, Congestion and Delay," ESILV lecture slides (Lecture_2_Queueing.pdf), PDF pp. 3–10, 14–22 and 29–31.
[4] QSim queue simulator, executable Qsim.exe distributed with the lab sheet [2]; run locally on 10 December 2026.
[5] Python 3.13.5, NumPy 2.5.5 and Matplotlib 3.11.2, used for all simulations, models and figures.

::appendix Appendix A. Source code and reproduction

The source code is available at the repository link given on the title page.

All commands are run in Windows PowerShell from the project folder, after creating the virtual environment once with python -m venv .venv and .\.venv\Scripts\python.exe -m pip install -r requirements.txt. The first line below stores the path of the environment's Python interpreter in $py.

::code $py = ".\.venv\Scripts\python.exe"
::code & $py run_sprint1.py
::code & $py run_sprint2.py
::code & $py -m unittest discover -s tests -v
::code & $py verify_sprint1.py
::code & $py verify_sprint2.py
::code & $py predict_delay.py --capacity-bps 150000 --arrival-rate 20 `
::code       --packet-size-distribution exponential
::code & $py predict_delay.py --capacity-bps 150000 `
::code       --packet-size-distribution constant --find-limit

run_sprint1.py reproduces the Sprint 1 experiments (about 14 s) and run_sprint2.py the whole Sprint 2 pipeline, from the frozen manifest to the capacity-planning verification (about 50–60 s on 12 cores). The results are written to results_sprint1/ and results_sprint2/. Fixed seeds make every numerical result reproducible. The original records of the Sprint 2 freeze, with their hashes, are kept unchanged in provenance/original_outputs/resultats_sprint2/ (French file names, translated in provenance/README.md). The figures of this report are drawn from the same CSV files by deliverables/build/make_report_figures.py.
