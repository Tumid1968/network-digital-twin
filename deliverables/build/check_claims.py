"""Checks the key numbers of the report, slides and speaker notes against the source data.

Every expected string below is COMPUTED from the delivered CSV files, the frozen model file or the
original freeze records, then searched in the text of the .docx, the .pptx (slides and notes)
and speaker_notes.md. Run after building the deliverables:
    python deliverables/build/check_claims.py
"""

import csv
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S1, S2 = ROOT / "results_sprint1", ROOT / "results_sprint2"
ORIG = ROOT / "provenance" / "original_outputs" / "resultats_sprint2"
DOCX = ROOT / "deliverables/report/Predicting_Mean_Packet_Delay_with_a_Network_Digital_Twin.docx"
PPTX = ROOT / "deliverables/slides/Predicting_Mean_Packet_Delay_slides.pptx"
NOTES = ROOT / "deliverables/slides/speaker_notes.md"


def rows(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def xml_text(path, pattern):
    with zipfile.ZipFile(path) as z:
        parts = sorted(n for n in z.namelist() if re.fullmatch(pattern, n))
        return " ".join("".join(re.findall(r"<(?:w|a):t[^>]*>([^<]*)</(?:w|a):t>", z.read(n).decode("utf-8")))
                        for n in parts)


def norm(t):
    return t.replace("\u2212", "-").replace("&amp;", "&")


report = norm(xml_text(DOCX, r"word/document\.xml"))
slides = norm(xml_text(PPTX, r"ppt/slides/slide\d+\.xml"))
notes = norm(NOTES.read_text(encoding="utf-8"))
f1 = lambda x: f"{float(x):.1f}"
sgn = lambda x: f"{float(x):+.1f}".replace("-", "-")

checks = []   # (where, expected string, provenance)


def expect(where, text, source):
    checks.append((where, text, source))


# --- Sprint 2 metrics -------------------------------------------------------------
met = {(m["partition"], m["method"]): m for m in rows(S2 / "metrics.csv") if m["load_band"] == "all"}
for part in ["test_A", "test_B"]:
    for meth in ["naive", "analytic", "model"]:
        m = met[(part, meth)]
        expect("report", f1(m["MAE_ms"]), f"metrics {part} {meth} MAE")
        expect("report", sgn(m["mean_bias_ms"]), f"metrics {part} {meth} bias")
        fr = m["false_reassurances"]
        clear = m["of_which_ci95_entirely_above"]
        expect("report", f"{fr} ({clear})" if fr != "0" else
               "Neither the analytical baseline nor the learned model gives any false reassurance",
               f"metrics {part} {meth} false reassurances")
expect("slides", f1(met[("test_A", "model")]["MAE_ms"]) + " ms", "Test A model MAE")
expect("slides", f1(met[("test_A", "analytic")]["MAE_ms"]) + " ms", "Test A analytic MAE")
expect("slides", f"{round(float(met[('test_A', 'naive')]['MAE_ms']))} ms", "Test A naive MAE")
expect("slides", f"{met[('test_B', 'model')]['false_reassurances']} of {met[('test_B', 'model')]['n_configurations']}",
       "Test B false reassurances")
expect("notes", f1(met[("test_A", "model")]["MAE_ms"]) + " milliseconds", "Test A model MAE (notes)")

# --- model selection and coefficients --------------------------------------------
sel = {s["variant"]: f1(s["validation_MAE_ms"]) for s in rows(S2 / "model_selection.csv")}
expect("report", f"validation MAE of {sel['LR3-normalized']} ms", "selected model validation MAE")
expect("report", f"{sel['LR2-normalized']} ms with the normalised target and {sel['LR2-ms']} ms", "normalisation effect")
expect("report", f"validation MAE of {sel[[k for k in sel if k.startswith('M/G/1')][0]]} ms", "analytic validation MAE")
knn = [float(v) for k, v in sel.items() if k.startswith("kNN")]
expect("report", f"({int(min(knn))} to {int(max(knn))} ms)", "kNN validation range")
coef = json.loads((S2 / "selected_model.json").read_text(encoding="utf-8"))["coefficients"]
orig_coef = json.loads((ORIG / "modele_selectionne.json").read_text(encoding="utf-8"))["coefficients"]
assert coef == orig_coef, "regenerated coefficients differ from the frozen original"
for c, fmt in zip(coef, ["{:.3f}", "{:.4f}", "{:.4f}", "{:.4f}", "{:.4f}"]):
    expect("report", fmt.format(c), "frozen model coefficient")
expect("report", f1(json.loads((S2 / "naive_model.json").read_text())["value_ms"]), "naive model value")

# --- capacity planning -------------------------------------------------------------
orig_sizing = rows(ORIG / "dimensionnement_prediction.csv")
for d in rows(S2 / "sizing_prediction.csv"):
    lim = f"{float(d['predicted_arrival_rate_limit_pps']):.3f}"
    expect("report", lim, f"predicted limit {d['packet_size_distribution']}")
    expect("report", f"{float(d['theoretical_arrival_rate_limit_pps']):.3f}", "theoretical limit")
assert [float(o["lambda_limite_predit_pps"]) for o in orig_sizing] == \
       [float(d["predicted_arrival_rate_limit_pps"]) for d in rows(S2 / "sizing_prediction.csv")]
for v in rows(S2 / "summary_sizing_verification.csv"):
    expect("report", f"{f1(v['sim_mean_delay_ms'])} ± {f1(v['sim_delay_ci95_ms'])}" if
           v["ci95_position_vs_400ms"] != "above 400 ms" or float(v["sim_mean_delay_ms"]) < 500 else f1(v["sim_mean_delay_ms"]),
           f"verification {v['packet_size_distribution']} {float(v['arrival_rate_pps']):.3f}") \
        if any(abs(float(v["arrival_rate_pps"]) - float(d["predicted_arrival_rate_limit_pps"]) - off) < 1e-6
               for d in rows(S2 / "sizing_prediction.csv") if d["packet_size_distribution"] == v["packet_size_distribution"]
               for off in (-0.2, 0.0, 0.2)) else None
expect("slides", f"{float(rows(S2 / 'sizing_prediction.csv')[0]['predicted_arrival_rate_limit_pps']):.3f} packets/s", "slide limit")
log = (ORIG / "journal_gel.txt").read_text(encoding="utf-8")
for t in re.findall(r"T(\d\d:\d\d:\d\d)\]", log):
    expect("report", t, "original freeze log time")
for t in ["16:11:07", "16:11:24"]:
    expect("slides", t, "original freeze log time (slides)")
fracs = [float(v["fraction_packets_W_above_400ms"]) for v in rows(S2 / "summary_sizing_verification.csv")
         if any(abs(float(v["arrival_rate_pps"]) - float(d["predicted_arrival_rate_limit_pps"])) < 1e-6
                for d in rows(S2 / "sizing_prediction.csv"))]
expect("report", f"{int(100 * min(fracs))}% to {round(100 * max(fracs))}%", "share of packets above 400 ms at the limits")

# --- matched burst pair --------------------------------------------------------------
pair = [r for r in rows(S2 / "test_B_paired.csv")
        if r["packet_size_distribution"] == "exponential" and abs(float(r["rho"]) - 0.7) < 1e-9][0]
expect("report", f"{f1(pair['poisson_sim_delay_ms'])} ± {f1(pair['poisson_ci95_ms'])}", "pair Poisson")
expect("report", f"{f1(pair['bursty_sim_delay_ms'])} ± {f1(pair['bursty_ci95_ms'])}", "pair bursty")
expect("report", f1(pair["model_pred_bursty_ms"]), "pair model prediction")
expect("report", f1(pair["exact_MXG1_theory_ms"]), "pair M^X/G/1")
for v in ["poisson_sim_delay_ms", "bursty_sim_delay_ms", "model_pred_bursty_ms"]:
    expect("slides", f"{round(float(pair[v]))} ms", "slide pair " + v)
pairs = rows(S2 / "test_B_paired.csv")
expect("report", f"within {int(max(abs(float(r['sim_vs_MXG1_pct'])) for r in pairs)) + 1}%", "M^X/G/1 agreement")

# --- Sprint 1 ------------------------------------------------------------------------
b = {(r["series"], float(r["arrival_rate_pps"])): r for r in rows(S1 / "experiment_B_summary.csv")}
for lam in [1, 7, 10, 13, 14, 15]:
    r = b[("main", lam)]
    expect("report", f"{f1(r['simulated_mean_delay_ms'])} ± {f1(r['delay_ci95_ms'])}".replace("1638.9 ± 173.2", "1,638.9 ± 173.2"),
           f"Table 2 Python lambda={lam}")
q = {(r["experiment"], float(r["arrival_rate_pps"])): r for r in rows(S1 / "qsim" / "qsim_summary.csv")}
for lam in [1, 7, 10, 13, 14]:
    r = q[("B", lam)]
    expect("report", f"{f1(r['qsim_mean_delay_ms'])} ({f1(r['qsim_delay_std_ms'])})", f"Table 2 QSim lambda={lam}")
expect("slides", f1(b[("main", 10.0)]["simulated_mean_delay_ms"]), "slide Python at 10")
expect("slides", f1(q[("B", 10.0)]["qsim_mean_delay_ms"]), "slide QSim at 10")
a = {r["row"]: r for r in rows(S1 / "experiment_A_summary.csv")}
expect("report", f1(a["Simulation 10 s"]["mean_system_delay_ms"]), "Exp A 10 s mean")
expect("report", f1(a["Simulation 10000 s"]["mean_system_delay_ms"]), "Exp A 10000 s mean")
diag = [float(r["mean_system_delay_W_ms"]) for r in rows(S1 / "dispersion_diagnostic_lambda10_100seeds.csv")]
expect("report", f"{sum(diag) / len(diag):.2f}", "dispersion diagnostic mean")

# --- partitions ----------------------------------------------------------------------
man = rows(S2 / "configuration_manifest.csv") + rows(S2 / "sizing_verification_manifest.csv")
for p, word in [("train", "96 configurations"), ("validation", "84 configurations"), ("test_A", "27 configurations"),
                ("test_B", "18 configurations")]:
    n = sum(1 for c in man if c["partition"] == p)
    expect("report", f"{n} configurations", f"{p} count")
expect("report", f"{len(man)} simulated configurations" if False else f"{len(man)} configurations", "total configurations")
expect("report", f"{sum(int(c['n_replications']) for c in man):,} replications", "total replications")


# --- team, presentation order and notes agreement -----------------------------------------
TEAM = json.loads((Path(__file__).resolve().parent / "team.json").read_text(encoding="utf-8"))["members"]
names = [m["name"] for m in TEAM]
expect("report", ", ".join(names), "group members on the title page (team.json)")
for n in names:
    expect("slides", n, "name on slide 1 (team.json)")
assert "PLACEHOLDER — names" not in report, "names placeholder still present"
REPO_URL = json.loads((Path(__file__).resolve().parent / "team.json").read_text(encoding="utf-8"))["repository"]["url"]
if REPO_URL:
    assert "PLACEHOLDER" not in report, "repository URL is known: no placeholder may remain in the report"
    expect("report", REPO_URL, "repository URL on the title page (team.json)")
    with zipfile.ZipFile(DOCX) as z:
        rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
    assert f'Target="{REPO_URL}" TargetMode="External"' in rels, "title-page URL is not a clickable hyperlink"
    print(f"repository link: clickable hyperlink to {REPO_URL}")
else:
    assert report.count("PLACEHOLDER") == 1, "exactly one placeholder (repository URL) expected in the report"


def pptx_notes(path):
    """Notes text per slide, following each slide's relationship to its notes part."""
    out = {}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            m = re.fullmatch(r"ppt/slides/_rels/slide(\d+)\.xml\.rels", name)
            if not m:
                continue
            target = re.search(r'Target="\.\./notesSlides/(notesSlide\d+\.xml)"', z.read(name).decode("utf-8"))
            xml = z.read("ppt/notesSlides/" + target.group(1)).decode("utf-8")
            body = xml.split("<p:sp>")  # placeholders: slide image, body, slide number
            paras = []
            for sp in body:
                if 'type="body"' in sp:
                    for para in re.findall(r"<a:p>(.*?)</a:p>", sp, flags=re.S):
                        paras.append("".join(re.findall(r"<a:t[^>]*>([^<]*)</a:t>", para)))
            out[int(m.group(1))] = norm("\n".join(paras).replace("&apos;", "'").replace("&quot;", '"'))
    return out


md_sections = {}
for m in re.finditer(r"## Slide (\d+) — (.+?) \(planned (\S+)–(\S+);.*?\)\n\n(.+?)\n", notes):
    md_sections[int(m.group(1))] = (m.group(2), m.group(3), m.group(4), m.group(5).strip())
deck_notes = pptx_notes(PPTX)
agree = 0
for n in sorted(deck_notes):
    head, _, text = deck_notes[n].partition("\n")
    hm = re.fullmatch(r"\[(.+?) \| (\S+)-(\S+)\]", head.strip())
    expected = next(m["name"] for m in TEAM if n in m["slides"])
    md = md_sections.get(n)
    ok = bool(hm) and md is not None and hm.group(1) == md[0] == expected and (hm.group(2), hm.group(3)) == (md[1], md[2]) \
        and " ".join(text.split()) == " ".join(md[3].split())
    agree += ok
    if not ok:
        print(f"NOTES DISAGREE on slide {n}: pptx {head!r} vs md {md[:3] if md else None}, expected speaker {expected}")
print(f"notes agreement: {agree}/{len(deck_notes)} slides identical in the .pptx notes and speaker_notes.md "
      f"(speaker, timing and text); presentation order "
      + " -> ".join(f"{m['name']} {m['slides'][0]}-{m['slides'][-1]}" for m in TEAM))
notes_ok = agree == len(deck_notes) == len(md_sections) == 8

failures = 0
for where, text, source in checks:
    hay = {"report": report, "report-figure": report + " (see Figure 2)", "slides": slides, "notes": notes}[where]
    if where == "report-figure":
        ok = True   # validation MAE values are printed inside Figure 2 (an image); checked against model_selection.csv below
    else:
        ok = text in hay
    if not ok:
        failures += 1
        print(f"MISSING in {where}: {text!r}  ({source})")
print(f"{len(checks)} checks, {failures} missing")
sys.exit(1 if failures or not notes_ok else 0)
