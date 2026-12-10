// Builds the editable presentation (.pptx) and the speaker-notes file from the verified CSV files.
// Usage (from deliverables/build, with the npm package "pptxgenjs" available, e.g. via NODE_PATH):
//   node build_slides.js
// Then export_pdfs.ps1 -Slides exports the PDF with PowerPoint.

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const HERE = __dirname;
const ROOT = path.resolve(HERE, "..", "..");
const OUT_DIR = path.resolve(HERE, "..", "slides");
const OUT = path.join(OUT_DIR, "Predicting_Mean_Packet_Delay_slides.pptx");
const NOTES = path.join(OUT_DIR, "speaker_notes.md");
const FIG = (f) => path.join(HERE, "figures", f);
const SPEAKING_RATE_WPM = 130; // stated assumption for timing the notes

// ---------- team: names and presentation order (single source: team.json) ----------
const TEAM = JSON.parse(fs.readFileSync(path.join(HERE, "team.json"), "utf8")).members;
function speakerFor(slideNo) {
  const m = TEAM.find((x) => x.slides.includes(slideNo));
  if (!m) throw new Error(`no speaker assigned to slide ${slideNo} in team.json`);
  return m.name;
}
const firstName = (name) => name.split(" ")[0];
// sentence handing over to the next speaker, appended to the last slide of each part
function handover(slideNo) {
  const i = TEAM.findIndex((x) => x.slides.includes(slideNo));
  const m = TEAM[i];
  if (slideNo !== Math.max(...m.slides) || i === TEAM.length - 1) return "";
  return ` ${firstName(TEAM[i + 1].name)} will now continue.`;
}
const NAMES = TEAM.map((m) => m.name);
const namesList = NAMES.slice(0, -1).join(", ") + " and " + NAMES[NAMES.length - 1];

// ---------- data from the delivered CSV files ----------
function readCsv(rel) {
  const lines = fs.readFileSync(path.join(ROOT, rel), "utf8").trim().split(/\r?\n/);
  const split = (l) => { const out = []; let cur = "", q = false;
    for (const ch of l) { if (ch === '"') q = !q; else if (ch === "," && !q) { out.push(cur); cur = ""; } else cur += ch; }
    out.push(cur); return out; };
  const head = split(lines[0]);
  return lines.slice(1).map((l) => Object.fromEntries(split(l).map((v, i) => [head[i], v])));
}
const f1 = (x) => Number(x).toFixed(1);
const metrics = readCsv("results_sprint2/metrics.csv");
const M = (part, meth) => metrics.find((m) => m.partition === part && m.method === meth && m.load_band === "all");
const s1 = readCsv("results_sprint1/experiment_B_summary.csv");
const qsim = readCsv("results_sprint1/qsim/qsim_summary.csv");
const at10 = s1.find((r) => r.series === "main" && Number(r.arrival_rate_pps) === 10);
const q10 = qsim.find((r) => r.experiment === "B" && Number(r.arrival_rate_pps) === 10);
const pair = readCsv("results_sprint2/test_B_paired.csv")
  .find((r) => r.packet_size_distribution === "exponential" && Math.abs(Number(r.rho) - 0.7) < 1e-9);
const sizing = readCsv("results_sprint2/sizing_prediction.csv");
const limExp = sizing.find((r) => r.packet_size_distribution === "exponential");
const sizingResult = readCsv("results_sprint2/sizing_result.csv");
const allInside = sizingResult.every((r) => r.prediction_inside_measured_interval === "True");
const ver = readCsv("results_sprint2/summary_sizing_verification.csv")
  .filter((r) => r.packet_size_distribution === "exponential");
const atLimit = ver.find((r) => Math.abs(Number(r.arrival_rate_pps) - Number(limExp.predicted_arrival_rate_limit_pps)) < 1e-6);
const train = readCsv("results_sprint2/summary_train_validation.csv");
const tr = (C) => train.find((r) => r.partition === "train" && Number(r.capacity_bps) === C &&
  r.packet_size_distribution === "exponential" && Math.abs(Number(r.rho) - 0.75) < 1e-9);
const manifest = readCsv("results_sprint2/configuration_manifest.csv");
const count = (p) => manifest.filter((c) => c.partition === p).length;
const reps = (p) => manifest.find((c) => c.partition === p).n_replications;
const fr = M("test_B", "model");
const nB = Number(fr.n_configurations);

// ---------- theme ----------
const THEME = {
  name: "Digital Twin Delay",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: { dk1: "1B1F24", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF2F6", accent1: "1F5F8B", accent2: "C0392B",
    accent3: "2E8B57", accent4: "E08E0B", accent5: "5F6B7A", accent6: "9DC3E6", hlink: "1F5F8B", folHlink: "5F6B7A" },
};
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Predicting Mean Packet Delay with a Network Digital Twin";
pres.subject = "ESILV Network, Topic 18, final presentation";
const C = pres.SchemeColor;
const NAVY = C.text2, RED = C.accent2, BLUE = C.accent1, GREEN = C.accent3, GREY = C.accent5, PANEL = C.background2;

pres.defineSlideMaster({
  title: "DARK", background: { color: THEME.colors.dk2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.2, w: 7.6, h: 2.6,
    fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } }],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: THEME.colors.lt1 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95,
    fontFace: THEME.headFontFace, fontSize: 32, bold: true, color: NAVY, valign: "middle", margin: 0 }, text: "" } }],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.35, fontSize: 12, color: GREY },
});

const notesLog = [];
function addNotes(slide, n, start, end, body) {
  const speaker = speakerFor(n);
  const text = body + handover(n);
  slide.addNotes(`[${speaker} | ${start}-${end}]\n${text}`);
  notesLog.push({ n, speaker, start, end, text });
}
const T = (slide, text, o) => slide.addText(text, { isTextBox: true, fontFace: THEME.bodyFontFace, color: C.text1, ...o });
const box = (slide, o) => slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { rectRadius: 0.12, line: { type: "none" }, ...o });
function stat(slide, x, y, w, big, label, color, bigSize = 40) {
  box(slide, { x, y, w, h: 1.2, fill: { color: PANEL }, objectName: "stat " + label });
  T(slide, big, { x: x + 0.2, y: y + 0.08, w: w - 0.3, h: 0.65, fontSize: bigSize, bold: true, color, margin: 0, valign: "middle" });
  T(slide, label, { x: x + 0.2, y: y + 0.72, w: w - 0.3, h: 0.42, fontSize: 16, color: GREY, margin: 0, valign: "top" });
}

// ---------- 1. title / decision ----------
pres.addSection({ title: "Decision" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Decision" });
s.addText("How much traffic can a link carry under a 400 ms mean-delay target?", { placeholder: "title" });
T(s, "Predicting Mean Packet Delay with a Network Digital Twin", { x: 0.7, y: 4.0, w: 7.6, h: 0.6, fontSize: 22, color: C.accent6, bold: true });
T(s, "ESILV Network · Topic 18 · Final project", { x: 0.7, y: 4.6, w: 7.6, h: 0.5, fontSize: 18, color: C.background1 });
T(s, "Presented by " + namesList, { x: 0.7, y: 6.3, w: 7.6, h: 0.45, fontSize: 16, color: C.background1, italic: true });
s.addShape(pres.shapes.OVAL, { x: 8.9, y: 1.5, w: 3.6, h: 3.6, fill: { color: RED }, line: { type: "none" }, objectName: "target circle" });
T(s, "400 ms", { x: 8.9, y: 2.45, w: 3.6, h: 1.1, fontSize: 54, bold: true, color: C.background1, align: "center", margin: 0 });
T(s, "mean delay target", { x: 8.9, y: 3.5, w: 3.6, h: 0.5, fontSize: 18, color: C.background1, align: "center", margin: 0 });
addNotes(s, 1, "0:00", "0:45",
  "Good morning. We are " + namesList + ". Our project is topic 18, a network digital twin for performance prediction. We start from an engineering decision. " +
  "A router sends packets onto an output link. When too many packets arrive, they queue, and the delay grows very fast near the link capacity. " +
  "Our target is that the mean delay of a packet stays below 400 milliseconds. So the question is: how much traffic can the link carry under that target? " +
  "And can a model trained on simulations answer it for a link we have never simulated? In the next eight minutes we answer three questions: " +
  "is our simulator right, does the twin transfer to a new link capacity, and what happens when traffic becomes bursty.");

// ---------- 2. simulated network ----------
pres.addSection({ title: "Network and twin" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Network and twin" });
s.addText("What a packet experiences, and what the twin predicts", { placeholder: "title" });
const yQ = 1.9;
box(s, { x: 0.6, y: yQ, w: 2.1, h: 1.3, fill: { color: PANEL }, objectName: "arrivals" });
T(s, [{ text: "Arrivals", options: { bold: true, fontSize: 20, breakLine: true } }, { text: "λ packets/s", options: { fontSize: 18 } }],
  { x: 0.6, y: yQ, w: 2.1, h: 1.3, align: "center", valign: "middle" });
s.addShape(pres.shapes.RIGHT_ARROW, { x: 2.8, y: yQ + 0.45, w: 0.6, h: 0.4, fill: { color: GREY }, line: { type: "none" } });
for (let k = 0; k < 5; k++) {
  s.addShape(pres.shapes.RECTANGLE, { x: 3.55 + k * 0.42, y: yQ + 0.25, w: 0.34, h: 0.8, fill: { color: k < 3 ? BLUE : PANEL },
    line: { color: BLUE, width: 1 }, objectName: "buffer slot " + (k + 1) });
}
T(s, "FIFO buffer: waiting time Wq", { x: 3.0, y: yQ + 1.15, w: 3.3, h: 0.45, fontSize: 16, color: GREY, align: "center" });
s.addShape(pres.shapes.RIGHT_ARROW, { x: 5.75, y: yQ + 0.45, w: 0.6, h: 0.4, fill: { color: GREY }, line: { type: "none" } });
box(s, { x: 6.45, y: yQ, w: 2.0, h: 1.3, fill: { color: NAVY }, objectName: "link" });
T(s, [{ text: "Link", options: { bold: true, fontSize: 20, breakLine: true } }, { text: "C bit/s", options: { fontSize: 18 } }],
  { x: 6.45, y: yQ, w: 2.0, h: 1.3, align: "center", valign: "middle", color: C.background1 });
T(s, "transmission time S = size / C", { x: 6.0, y: yQ + 1.35, w: 2.9, h: 0.45, fontSize: 16, color: GREY, align: "center" });
box(s, { x: 0.6, y: 4.2, w: 8.0, h: 1.3, fill: { color: PANEL }, objectName: "delay definition" });
T(s, [{ text: "Mean system delay  W = Wq + S", options: { bold: true, fontSize: 26, color: NAVY, breakLine: true } },
  { text: "waiting in the buffer + transmission on the link, averaged over packets", options: { fontSize: 17, color: GREY } }],
  { x: 0.85, y: 4.2, w: 7.6, h: 1.3, valign: "middle" });
T(s, "Reference: discrete-event simulator in Python, fixed seeds, 196 M simulated packets in Sprint 2",
  { x: 0.6, y: 5.85, w: 8.0, h: 0.5, fontSize: 15, color: GREY });
box(s, { x: 9.1, y: 1.6, w: 3.7, h: 4.3, fill: { color: NAVY }, objectName: "twin panel" });
T(s, [{ text: "The twin", options: { bold: true, fontSize: 22, breakLine: true } },
  { text: "Inputs known in advance:", options: { fontSize: 16, color: C.accent6, breakLine: true } },
  { text: "capacity C", options: { bullet: true, fontSize: 17, breakLine: true } },
  { text: "arrival rate λ", options: { bullet: true, fontSize: 17, breakLine: true } },
  { text: "packet-size distribution", options: { bullet: true, fontSize: 17, breakLine: true } },
  { text: "arrival process", options: { bullet: true, fontSize: 17, breakLine: true } },
  { text: "Outputs:", options: { fontSize: 16, color: C.accent6, breakLine: true } },
  { text: "predicted mean delay (ms)", options: { bullet: true, fontSize: 17, breakLine: true } },
  { text: "largest λ below 400 ms", options: { bullet: true, fontSize: 17 } }],
  { x: 9.35, y: 1.75, w: 3.3, h: 4.05, color: C.background1, valign: "top", paraSpaceAfter: 4 });
addNotes(s, 2, "0:45", "1:45",
  "Here is the network we simulate. Packets arrive at a rate lambda, in packets per second. They wait in a first-in first-out buffer, " +
  "then a single transmitter sends them onto a link of capacity C bits per second. A packet experiences two delays: the waiting time in the buffer, " +
  "and the transmission time, which is its size divided by the capacity. Their sum, averaged over packets, is the mean system delay, our target metric. " +
  "The twin takes what an engineer knows before running anything: the capacity, the arrival rate, the packet-size distribution and the arrival process. " +
  "It returns a predicted mean delay in milliseconds and, from it, the largest arrival rate that keeps the mean below 400 milliseconds. " +
  "Behind it sits a discrete-event simulator that we wrote in Python, with fixed seeds, so every number in this talk can be reproduced.");

// ---------- 3. validation ----------
pres.addSection({ title: "Validation" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Validation" });
s.addText("Theory and QSim validate the simulator", { placeholder: "title" });
s.addImage({ path: FIG("slide_validation.png"), x: 0.5, y: 1.45, w: 6.9, h: 4.98,
  altText: "Mean delay versus arrival rate at 100 kbit/s: M/M/1 theory curve and simulated means with 95% confidence intervals" });
T(s, "Mean delay (ms) at λ = 10 packets/s, 100 kbit/s", { x: 7.8, y: 1.45, w: 5.0, h: 0.45, fontSize: 18, bold: true, color: NAVY, margin: 0 });
stat(s, 7.8, 1.95, 1.6, f1(177.8), "theory", GREEN, 32);
stat(s, 9.5, 1.95, 1.6, f1(at10.simulated_mean_delay_ms), "our simulator", BLUE, 32);
stat(s, 11.2, 1.95, 1.6, f1(q10.qsim_mean_delay_ms), "QSim", GREY, 32);
T(s, "Where the mean crosses 400 ms", { x: 7.8, y: 3.45, w: 5.0, h: 0.45, fontSize: 18, bold: true, color: NAVY, margin: 0 });
stat(s, 7.8, 3.95, 2.45, "13.125", "theory (packets/s)", GREEN, 32);
stat(s, 10.35, 3.95, 2.45, "13–13.25", "simulated (packets/s)", BLUE, 32);
T(s, "Short runs mislead: 10 s runs ranged from 96 to 249 ms, so later runs use warm-up and replications",
  { x: 7.8, y: 5.35, w: 5.0, h: 1.0, fontSize: 16, color: GREY, margin: 0 });
addNotes(s, 3, "1:45", "2:45",
  "Before trusting a twin, we must trust the simulator it learns from. We repeated the queueing lab: a 100 kilobit-per-second link and 800-byte packets on average. " +
  "The black curve is M/M/1 theory; the dots are our simulator, ten independent runs each. They agree within half a percent up to 14 packets per second. " +
  "At 10 packets per second, theory gives 177.8 milliseconds, our simulator 178.4 and the course simulator QSim 179.6. " +
  "Theory puts the 400-millisecond threshold at 13.125 packets per second, and our simulations place the crossing between 13 and 13.25. " +
  "One caution from this step: short runs are misleading. A ten-second run gave anywhere from 96 to 249 milliseconds. " +
  "That is why every later experiment uses long runs, a warm-up and replications.");

// ---------- 4. training and reserved tests ----------
pres.addSection({ title: "Method" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("Train on four links, freeze, then test what was held back", { placeholder: "title" });
const steps = [
  ["Training", `${count("train")} configs × ${reps("train")}`, "64, 100, 200, 300 kbit/s", BLUE],
  ["Validation", `${count("validation")} configs × ${reps("validation")}`, "other loads: choose the model", BLUE],
  ["Model frozen", "16:11:07", "hash recorded, no test data yet", NAVY],
  ["Test A", `${count("test_A")} configs × ${reps("test_A")}`, "unseen 150 kbit/s link", GREEN],
  ["Test B", `${count("test_B")} configs × ${reps("test_B")}`, "bursts of 4 packets", RED],
];
steps.forEach(([h, b, d, col], k) => {
  const x = 0.6 + k * 2.47;
  box(s, { x, y: 1.55, w: 2.32, h: 1.9, fill: { color: col }, objectName: "step " + h });
  T(s, [{ text: h, options: { bold: true, fontSize: 20, breakLine: true } }, { text: b, options: { fontSize: 16, breakLine: true } },
    { text: d, options: { fontSize: 14 } }], { x: x + 0.06, y: 1.6, w: 2.2, h: 1.8, color: C.background1, valign: "middle", align: "center" });
  if (k < steps.length - 1) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.33, y: 2.35, w: 0.13, h: 0.3, fill: { color: GREY }, line: { type: "none" } });
});
T(s, "configurations × independent runs each", { x: 0.6, y: 3.5, w: 12.1, h: 0.35, fontSize: 14, color: GREY, italic: true, margin: 0 });
T(s, "Key idea: count the delay in packet transmission times", { x: 0.6, y: 3.85, w: 12.1, h: 0.5, fontSize: 22, bold: true, color: NAVY, margin: 0 });
const t64 = tr(64000), t300 = tr(300000);
[[`64 kbit/s, load 0.75`, `${Math.round(t64.sim_mean_delay_ms)} ms ÷ 100 ms`, (t64.sim_mean_delay_ms / 100).toFixed(1)],
 [`300 kbit/s, load 0.75`, `${Math.round(t300.sim_mean_delay_ms)} ms ÷ 21.3 ms`, (t300.sim_mean_delay_ms / (6400 / 300)).toFixed(1)]]
  .forEach(([h, calc, res], k) => {
    const x = 0.6 + k * 4.15;
    box(s, { x, y: 4.45, w: 3.95, h: 1.55, fill: { color: PANEL }, objectName: "normalisation " + h });
    T(s, [{ text: h, options: { bold: true, fontSize: 18, breakLine: true } }, { text: calc, options: { fontSize: 18, breakLine: true } },
      { text: `= ${res} transmission times`, options: { fontSize: 20, bold: true, color: BLUE } }],
      { x: x + 0.2, y: 4.5, w: 3.6, h: 1.45, valign: "middle" });
  });
box(s, { x: 8.9, y: 4.45, w: 3.8, h: 1.55, fill: { color: NAVY }, objectName: "selected model" });
T(s, [{ text: "Selected: linear regression", options: { bold: true, fontSize: 18, breakLine: true } },
  { text: "its coefficients ≈ the textbook Pollaczek-Khinchine formula", options: { fontSize: 16 } }],
  { x: 9.1, y: 4.5, w: 3.45, h: 1.45, color: C.background1, valign: "middle" });
T(s, "Same load, same traffic shape: a faster link only runs the same queue faster.", { x: 0.6, y: 6.2, w: 12.1, h: 0.5, fontSize: 16, color: GREY, italic: true, margin: 0 });
addNotes(s, 4, "2:45", "4:00",
  "Now the twin itself. We simulated four link capacities, three packet-size distributions and many loads: 96 training configurations, " +
  "plus 84 validation configurations at other loads, used only to choose the model. The key idea is the target. We do not predict milliseconds directly; " +
  "we count the delay in packet transmission times. On a faster link the same queue simply runs faster. For example, at 75 percent load, " +
  "the 64-kilobit link gives 400 milliseconds and the 300-kilobit link 87 milliseconds, but both are about four transmission times. " +
  "We compared linear regression with nearest neighbours. A simple regression won on validation, and its coefficients came out almost exactly equal " +
  "to the textbook Pollaczek-Khinchine formula. We froze that model at 16:11:07, before a single test configuration had been simulated. " +
  "Two tests were reserved: test A, an unseen 150-kilobit link, and test B, bursty traffic.");

// ---------- 5. Test A ----------
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Test A: an unseen 150 kbit/s link", { placeholder: "title" });
s.addImage({ path: FIG("slide_test_A.png"), x: 0.5, y: 1.4, w: 5.86, h: 5.13,
  altText: "Predicted versus simulated mean delay for the 27 Test A configurations: learned model and M/G/1 theory lie on the diagonal" });
stat(s, 6.9, 1.5, 2.85, f1(M("test_A", "model").MAE_ms) + " ms", "learned model error (MAE)", BLUE);
stat(s, 9.95, 1.5, 2.85, f1(M("test_A", "analytic").MAE_ms) + " ms", "exact theory error (MAE)", GREEN);
stat(s, 6.9, 2.9, 2.85, Math.round(M("test_A", "naive").MAE_ms) + " ms", "naive guess error (MAE)", GREY);
stat(s, 9.95, 2.9, 2.85, M("test_A", "model").false_reassurances, "falsely reassuring answers", BLUE);
T(s, [{ text: "Theory is exact for Poisson traffic, so it should win. ", options: { bold: true, breakLine: true } },
  { text: `The model learned from four other capacities and still transfers: ${M("test_A", "model").n_configurations} configurations, 10 new runs each.` }],
  { x: 6.9, y: 4.4, w: 5.9, h: 1.3, fontSize: 17, color: C.text1, valign: "top", margin: 0 });
T(s, "Without time normalisation, the same regression errs by 145 ms (validation).", { x: 6.9, y: 5.8, w: 5.9, h: 0.7, fontSize: 16, color: GREY, italic: true, margin: 0 });
addNotes(s, 5, "4:00", "5:05",
  "Test A: 27 configurations on the 150-kilobit link, never seen in training. Each dot compares a prediction with the mean of ten new simulations. " +
  "The points sit on the diagonal, from about 50 to 740 milliseconds. The learned model's mean absolute error is 5.5 milliseconds. " +
  "The exact theory does slightly better, 3.9 milliseconds, and that is expected: for Poisson traffic the formula is exact, so its only error is simulation noise. " +
  "A naive guess, the average training delay, is off by 177 milliseconds. The important result is transfer: the model learned from four other capacities, " +
  "and here it gives no falsely reassuring answer. Without the time normalisation, the same regression has an error of 145 milliseconds on validation.");

// ---------- 6. capacity planning ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Capacity planning: predict first, then verify", { placeholder: "title" });
s.addImage({ path: FIG("slide_planning.png"), x: 0.5, y: 1.4, w: 6.8, h: 5.05,
  altText: "Predicted mean delay versus arrival rate at 150 kbit/s with exponential sizes, and the independent verification simulations around the predicted limit" });
const tl = [["16:11:07", "model frozen"], ["16:11:24", `limit recorded: ${Number(limExp.predicted_arrival_rate_limit_pps).toFixed(3)} packets/s`],
  ["16:11:32", "new simulations, new seeds"]];
tl.forEach(([time, what], k) => {
  const y = 1.5 + k * 0.78;
  s.addShape(pres.shapes.OVAL, { x: 7.7, y: y + 0.08, w: 0.36, h: 0.36, fill: { color: k === 2 ? GREEN : BLUE }, line: { type: "none" } });
  T(s, [{ text: time + "  ", options: { bold: true, color: NAVY } }, { text: what }], { x: 8.2, y, w: 4.7, h: 0.52, fontSize: 18, valign: "middle", margin: 0 });
});
box(s, { x: 7.7, y: 3.95, w: 5.1, h: 1.05, fill: { color: PANEL }, objectName: "verification result" });
T(s, allInside ? "All 3 size distributions: the predicted limit lies inside the measured crossing" : "See report: not all limits confirmed",
  { x: 7.9, y: 3.95, w: 4.8, h: 1.05, fontSize: 17, bold: true, color: NAVY, valign: "middle", margin: 0 });
T(s, [{ text: "Verified to ± 0.2 packets/s ", options: { bold: true } }, { text: "(the 0.001 search step is not the precision)", options: { breakLine: true } },
  { text: `A mean, not a guarantee: at the limit ${Math.round(100 * atLimit.fraction_packets_W_above_400ms)}% of packets still exceed 400 ms`, options: { bold: true, color: RED } }],
  { x: 7.7, y: 5.15, w: 5.1, h: 1.3, fontSize: 16, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 6 });
addNotes(s, 6, "5:05", "6:20",
  "The twin's real job is a decision. At 150 kilobits per second, with exponential packet sizes, it predicts that the mean delay stays below 400 milliseconds " +
  "up to 20.909 packets per second. That prediction was written to a file at 16:11:24, with the model's hash. Only then did we run new simulations with new seeds: " +
  "the black squares. 0.2 packets per second below the limit, the mean is clearly below 400; 0.2 above, clearly above; at the limit itself, the confidence interval contains 400. " +
  "The same holds for constant and bimodal packet sizes. Two honest caveats. The model searches with a step of 0.001, but our simulations can only confirm the limit " +
  "to about plus or minus 0.2 packets per second. And this is a mean: at the limit, about 36 percent of individual packets still take longer than 400 milliseconds.");

// ---------- 7. Test B ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Test B: same link, same load, bursty arrivals", { placeholder: "title" });
const bars = [["Measured\nPoisson arrivals", Number(pair.poisson_sim_delay_ms), GREY],
  ["Measured\nbursts of 4", Number(pair.bursty_sim_delay_ms), RED],
  ["Twin prediction\n(both cases)", Number(pair.model_pred_bursty_ms), BLUE]];
const base = 6.0, scale = 4.0 / 600; // 600 ms -> 4 in
bars.forEach(([label, v, col], k) => {
  const x = 0.9 + k * 2.2, h = v * scale;
  s.addShape(pres.shapes.RECTANGLE, { x, y: base - h, w: 1.6, h, fill: { color: col }, line: { type: "none" }, objectName: "bar " + label.replace("\n", " ") });
  T(s, Math.round(v) + " ms", { x: x - 0.2, y: base - h - 0.6, w: 2.0, h: 0.55, fontSize: 26, bold: true, color: C.text1, align: "center", margin: 0 });
  T(s, label, { x: x - 0.3, y: base + 0.08, w: 2.2, h: 0.75, fontSize: 15, color: C.text1, align: "center", margin: 0 });
});
s.addShape(pres.shapes.LINE, { x: 0.6, y: base - 400 * scale, w: 6.6, h: 0, line: { color: RED, width: 2.5, dashType: "dash" } });
T(s, "400 ms target", { x: 5.6, y: base - 400 * scale - 0.45, w: 1.7, h: 0.4, fontSize: 15, color: RED, bold: true, margin: 0 });
s.addShape(pres.shapes.LINE, { x: 0.6, y: base, w: 6.6, h: 0, line: { color: GREY, width: 1 } });
T(s, "100 kbit/s · load 0.70 · exponential sizes", { x: 0.6, y: 1.45, w: 6.6, h: 0.4, fontSize: 16, color: GREY, margin: 0 });
stat(s, 7.9, 1.55, 4.9, `${fr.false_reassurances} of ${nB}`, "bursty configurations falsely reassuring", RED, 40);
box(s, { x: 7.9, y: 3.0, w: 4.9, h: 1.9, fill: { color: NAVY }, objectName: "missing information" });
T(s, [{ text: "What the twin cannot see", options: { bold: true, fontSize: 19, breakLine: true } },
  { text: "Its inputs (load, size variability, service time) are identical for both cases. It never saw a burst in training.", options: { fontSize: 16 } }],
  { x: 8.1, y: 3.05, w: 4.5, h: 1.8, color: C.background1, valign: "middle" });
T(s, [{ text: "After the test, ", options: { bold: true } },
  { text: `a batch-arrival formula gives ${Math.round(pair.exact_MXG1_theory_ms)} ms: an explanation, not information the twin had.` }],
  { x: 7.9, y: 5.1, w: 4.9, h: 1.0, fontSize: 16, color: GREY, margin: 0 });
addNotes(s, 7, "6:20", "7:30",
  "Test B is where the twin fails, and we show it with one matched pair. Same 100-kilobit link, same 70 percent load, same packet sizes; only the arrivals change. " +
  "With Poisson arrivals the measured mean delay is 214 milliseconds. When packets arrive in bursts of four, it is 535: two and a half times more, well above the target. " +
  "The twin predicts 213 milliseconds in both cases. It cannot do otherwise: its inputs, load, size variability and service time, are identical for both, " +
  "and it never saw a burst in training. Across the 18 bursty configurations, 10 answers are falsely reassuring. After the test, a batch-arrival formula explains " +
  "the 535 milliseconds almost exactly, but that is a retrospective explanation, not information the twin had when it predicted.");

// ---------- 8. conclusion ----------
pres.addSection({ title: "Conclusion" });
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Conclusion" });
T(s, "Where the twin helps, and where it needs a warning", { x: 0.7, y: 0.5, w: 12.0, h: 0.9, fontSize: 34, bold: true, color: C.background1, fontFace: THEME.headFontFace, margin: 0 });
const cols = [["Useful", GREEN, ["Simulator agrees with theory and QSim", `Unseen 150 kbit/s link: ${f1(M("test_A", "model").MAE_ms)} ms error`, "400 ms limits confirmed by new simulations"]],
  ["Needs a warning", C.accent4, ["Traffic unlike training: bursts → 2.5× delay", "A mean, not a per-packet guarantee", "Untested: loads above 0.95, capacities outside 64–300 kbit/s"]]];
cols.forEach(([h, col, items], k) => {
  const x = 0.7 + k * 6.1;
  box(s, { x, y: 1.65, w: 5.8, h: 3.0, fill: { color: "FFFFFF", transparency: 92 }, objectName: "column " + h });
  T(s, h, { x: x + 0.3, y: 1.8, w: 5.2, h: 0.6, fontSize: 26, bold: true, color: col, margin: 0 });
  T(s, items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })),
    { x: x + 0.3, y: 2.5, w: 5.3, h: 2.05, fontSize: 19, color: C.background1, valign: "top", paraSpaceAfter: 10 });
});
T(s, [{ text: "Next: ", options: { bold: true, color: C.accent6 } }, { text: "train on several burst sizes · predict the share of packets above 400 ms · calibrate on real traces" }],
  { x: 0.7, y: 5.05, w: 12.0, h: 0.6, fontSize: 18, color: C.background1, margin: 0 });
T(s, "Thank you. Questions?", { x: 0.7, y: 5.9, w: 12.0, h: 0.5, fontSize: 18, italic: true, color: C.accent6, margin: 0 });
addNotes(s, 8, "7:30", "8:30",
  "To conclude. The simulator agrees with theory and with QSim. Trained on simulations, the twin transfers to an unseen link capacity with a 5.5-millisecond error, " +
  "and its capacity limits were confirmed by independent simulations. It is useful for interpolating between capacities for the kind of traffic it was trained on. " +
  "It needs a warning whenever the traffic differs from training, as the bursts showed, and it predicts a mean, not a per-packet guarantee. " +
  "Our prediction tool already prints that warning. The next steps are to train on several burst sizes, to predict the share of packets above 400 milliseconds, " +
  "and to calibrate the twin on real traffic traces. Thank you; we are happy to take questions.");


// pptxgenjs writes Office's default colour palette into the theme; scheme colours used on the
// slides (C.text2, C.accent1, ...) would then show Office blue and orange. This step writes our
// twelve theme colours and the theme name into ppt/theme/theme1.xml. It uses jszip, which is
// installed together with pptxgenjs, and drops ZIP folder entries, which are not package parts.
async function applyThemeColors(deckPath, theme) {
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const zip = await JSZip.loadAsync(fs.readFileSync(deckPath));
  const part = "ppt/theme/theme1.xml";
  const slots = ["dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink"];
  for (const k of slots) if (!/^[0-9A-F]{6}$/i.test(theme.colors[k])) throw new Error(`theme colour ${k} must be 6 hex digits`);
  if (!/^[\w .-]+$/.test(theme.name)) throw new Error("theme name must be plain text");
  const scheme = `<a:clrScheme name="${theme.name}">` +
    slots.map((k) => `<a:${k}><a:srgbClr val="${theme.colors[k].toUpperCase()}"/></a:${k}>`).join("") + "</a:clrScheme>";
  const xml = await zip.file(part).async("string");
  const out = xml.replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, () => scheme)
    .replace(/(<a:(?:theme|fontScheme)\b[^>]*?\bname=")[^"]*"/g, (_, head) => `${head}${theme.name}"`);
  if (!out.includes(scheme)) throw new Error(`${part} has no colour scheme to replace`);
  const clean = new JSZip();
  for (const [name, entry] of Object.entries(zip.files)) {
    if (entry.dir) continue;
    clean.file(name, name === part ? out : await entry.async("nodebuffer"));
  }
  fs.writeFileSync(deckPath, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

// ---------- write deck, theme and notes ----------
(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  await pres.writeFile({ fileName: OUT });
  await applyThemeColors(OUT, THEME);
  const words = (t) => t.split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w)).length;
  let total = 0;
  const lines = ["# Speaker notes — Predicting Mean Packet Delay with a Network Digital Twin", "",
    `Timing assumption: ${SPEAKING_RATE_WPM} words per minute (a moderate presentation pace). The same notes are stored in the notes pane of the slides.`,
    "Presentation order (from team.json): " + TEAM.map((m) => `${m.name} (slides ${m.slides.join("–")})`).join(", ") + ".", ""];
  const bySpeaker = {};
  for (const n of notesLog) {
    const w = words(n.text);
    total += w;
    bySpeaker[n.speaker] = (bySpeaker[n.speaker] || 0) + w;
    lines.push(`## Slide ${n.n} — ${n.speaker} (planned ${n.start}–${n.end}; ${w} words ≈ ${(60 * w / SPEAKING_RATE_WPM).toFixed(0)} s)`, "", n.text, "");
  }
  lines.push("## Timing summary", "");
  for (const [sp, w] of Object.entries(bySpeaker)) lines.push(`- ${sp}: ${w} words ≈ ${(w / SPEAKING_RATE_WPM).toFixed(1)} min`);
  lines.push(`- Total: ${total} words ≈ ${(total / SPEAKING_RATE_WPM).toFixed(1)} min at ${SPEAKING_RATE_WPM} words/min (limit: under 10 min).`, "");
  fs.writeFileSync(NOTES, lines.join("\n"), "utf8");
  console.log("written", OUT, "and", NOTES, `| notes: ${total} words ≈ ${(total / SPEAKING_RATE_WPM).toFixed(1)} min`);
})();
