# Speaker notes — Predicting Mean Packet Delay with a Network Digital Twin

Timing assumption: 130 words per minute (a moderate presentation pace). The same notes are stored in the notes pane of the slides.
Presentation order (from team.json): Zoubir (slides 1–2), Salmen (slides 3–4), Camille (slides 5–6), Jad Messoudi (slides 7–8).

## Slide 1 — Zoubir (planned 0:00–0:45; 126 words ≈ 58 s)

Good morning. We are Zoubir, Salmen, Camille and Jad Messoudi. Our project is topic 18, a network digital twin for performance prediction. We start from an engineering decision. A router sends packets onto an output link. When too many packets arrive, they queue, and the delay grows very fast near the link capacity. Our target is that the mean delay of a packet stays below 400 milliseconds. So the question is: how much traffic can the link carry under that target? And can a model trained on simulations answer it for a link we have never simulated? In the next eight minutes we answer three questions: is our simulator right, does the twin transfer to a new link capacity, and what happens when traffic becomes bursty.

## Slide 2 — Zoubir (planned 0:45–1:45; 145 words ≈ 67 s)

Here is the network we simulate. Packets arrive at a rate lambda, in packets per second. They wait in a first-in first-out buffer, then a single transmitter sends them onto a link of capacity C bits per second. A packet experiences two delays: the waiting time in the buffer, and the transmission time, which is its size divided by the capacity. Their sum, averaged over packets, is the mean system delay, our target metric. The twin takes what an engineer knows before running anything: the capacity, the arrival rate, the packet-size distribution and the arrival process. It returns a predicted mean delay in milliseconds and, from it, the largest arrival rate that keeps the mean below 400 milliseconds. Behind it sits a discrete-event simulator that we wrote in Python, with fixed seeds, so every number in this talk can be reproduced. Salmen will now continue.

## Slide 3 — Salmen (planned 1:45–2:45; 123 words ≈ 57 s)

Before trusting a twin, we must trust the simulator it learns from. We repeated the queueing lab: a 100 kilobit-per-second link and 800-byte packets on average. The black curve is M/M/1 theory; the dots are our simulator, ten independent runs each. They agree within half a percent up to 14 packets per second. At 10 packets per second, theory gives 177.8 milliseconds, our simulator 178.4 and the course simulator QSim 179.6. Theory puts the 400-millisecond threshold at 13.125 packets per second, and our simulations place the crossing between 13 and 13.25. One caution from this step: short runs are misleading. A ten-second run gave anywhere from 96 to 249 milliseconds. That is why every later experiment uses long runs, a warm-up and replications.

## Slide 4 — Salmen (planned 2:45–4:00; 145 words ≈ 67 s)

Now the twin itself. We simulated four link capacities, three packet-size distributions and many loads: 96 training configurations, plus 84 validation configurations at other loads, used only to choose the model. The key idea is the target. We do not predict milliseconds directly; we count the delay in packet transmission times. On a faster link the same queue simply runs faster. For example, at 75 percent load, the 64-kilobit link gives 400 milliseconds and the 300-kilobit link 87 milliseconds, but both are about four transmission times. We compared linear regression with nearest neighbours. A simple regression won on validation, and its coefficients came out almost exactly equal to the textbook Pollaczek-Khinchine formula. We froze that model at 16:11:07, before a single test configuration had been simulated. Two tests were reserved: test A, an unseen 150-kilobit link, and test B, bursty traffic. Camille will now continue.

## Slide 5 — Camille (planned 4:00–5:05; 118 words ≈ 54 s)

Test A: 27 configurations on the 150-kilobit link, never seen in training. Each dot compares a prediction with the mean of ten new simulations. The points sit on the diagonal, from about 50 to 740 milliseconds. The learned model's mean absolute error is 5.5 milliseconds. The exact theory does slightly better, 3.9 milliseconds, and that is expected: for Poisson traffic the formula is exact, so its only error is simulation noise. A naive guess, the average training delay, is off by 177 milliseconds. The important result is transfer: the model learned from four other capacities, and here it gives no falsely reassuring answer. Without the time normalisation, the same regression has an error of 145 milliseconds on validation.

## Slide 6 — Camille (planned 5:05–6:20; 145 words ≈ 67 s)

The twin's real job is a decision. At 150 kilobits per second, with exponential packet sizes, it predicts that the mean delay stays below 400 milliseconds up to 20.909 packets per second. That prediction was written to a file at 16:11:24, with the model's hash. Only then did we run new simulations with new seeds: the black squares. 0.2 packets per second below the limit, the mean is clearly below 400; 0.2 above, clearly above; at the limit itself, the confidence interval contains 400. The same holds for constant and bimodal packet sizes. Two honest caveats. The model searches with a step of 0.001, but our simulations can only confirm the limit to about plus or minus 0.2 packets per second. And this is a mean: at the limit, about 36 percent of individual packets still take longer than 400 milliseconds. Jad will now continue.

## Slide 7 — Jad Messoudi (planned 6:20–7:30; 127 words ≈ 59 s)

Test B is where the twin fails, and we show it with one matched pair. Same 100-kilobit link, same 70 percent load, same packet sizes; only the arrivals change. With Poisson arrivals the measured mean delay is 214 milliseconds. When packets arrive in bursts of four, it is 535: two and a half times more, well above the target. The twin predicts 213 milliseconds in both cases. It cannot do otherwise: its inputs, load, size variability and service time, are identical for both, and it never saw a burst in training. Across the 18 bursty configurations, 10 answers are falsely reassuring. After the test, a batch-arrival formula explains the 535 milliseconds almost exactly, but that is a retrospective explanation, not information the twin had when it predicted.

## Slide 8 — Jad Messoudi (planned 7:30–8:30; 116 words ≈ 54 s)

To conclude. The simulator agrees with theory and with QSim. Trained on simulations, the twin transfers to an unseen link capacity with a 5.5-millisecond error, and its capacity limits were confirmed by independent simulations. It is useful for interpolating between capacities for the kind of traffic it was trained on. It needs a warning whenever the traffic differs from training, as the bursts showed, and it predicts a mean, not a per-packet guarantee. Our prediction tool already prints that warning. The next steps are to train on several burst sizes, to predict the share of packets above 400 milliseconds, and to calibrate the twin on real traffic traces. Thank you; we are happy to take questions.

## Timing summary

- Zoubir: 271 words ≈ 2.1 min
- Salmen: 268 words ≈ 2.1 min
- Camille: 263 words ≈ 2.0 min
- Jad Messoudi: 243 words ≈ 1.9 min
- Total: 1045 words ≈ 8.0 min at 130 words/min (limit: under 10 min).
