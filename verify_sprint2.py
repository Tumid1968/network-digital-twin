"""Checks the Sprint 2 deliverables in results_sprint2/ without re-running any simulation.

Also checks the provenance chain of the ORIGINAL Sprint 2 run (preserved byte for byte in
provenance/original_outputs/resultats_sprint2/) and its link with the regenerated English
records.

Usage: .\\.venv\\Scripts\\python.exe verify_sprint2.py
"""

import hashlib
import math
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

from migration.mapping import COLUMNS, value
from simulator.aggregation import read_csv
from twin import evaluation as ev
from twin import execution, models, plan
from twin.figures import figure_capacity_planning, figure_model_selection, figure_predicted_vs_simulated

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT / "provenance" / "original_outputs" / "resultats_sprint2"

FILES = ["configuration_manifest.csv", "sizing_verification_manifest.csv",
         "raw_train_validation.csv", "summary_train_validation.csv", "raw_tests.csv",
         "summary_tests.csv", "raw_sizing_verification.csv", "summary_sizing_verification.csv",
         "model_selection.csv", "selected_model.json", "naive_model.json", "freeze_log.txt",
         "test_predictions.csv", "validation_predictions.csv", "metrics.csv", "test_B_paired.csv",
         "sensitivity.csv", "sizing_prediction.csv", "sizing_result.csv",
         "fig_predicted_vs_simulated.png", "fig_capacity_planning_150k.png", "fig_model_selection.png",
         "run_info_sprint2.txt"]


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _equal(a, b):
    if a is None or a == "":
        return b == ""
    if isinstance(a, bool):
        return str(a) == b
    if isinstance(a, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-9)
    return str(a) == b


def _identical(recomputed, on_disk):
    return len(recomputed) == len(on_disk) and all(_equal(v, d[k]) for r, d in zip(recomputed, on_disk)
                                                   for k, v in r.items())


def _same_cell(a, b):
    if a == b:
        return True
    try:
        return float(a) == float(b)
    except ValueError:
        return False


def verify(folder):
    d = Path(folder)
    failures = []

    def check(ok, message):
        print(("  OK    " if ok else "  FAIL  ") + message)
        if not ok:
            failures.append(message)

    for f in FILES:
        check((d / f).is_file(), f"file present: {f}")
    if failures:
        return False

    man = read_csv(d / "configuration_manifest.csv")
    man_v = read_csv(d / "sizing_verification_manifest.csv")
    every = man + man_v
    check(not plan.check_partitions(every), "disjoint partitions (identifiers, parameters, seeds) over both manifests")
    count = Counter(c["partition"] for c in every)
    reps = Counter()
    for c in every:
        reps[c["partition"]] += int(c["n_replications"])
    print("        configurations per partition:", dict(count))
    print("        replications per partition:  ", dict(reps))

    raw = {}
    for name in ["raw_train_validation.csv", "raw_tests.csv", "raw_sizing_verification.csv"]:
        for row in read_csv(d / name):
            raw.setdefault(row["config_id"], []).append(row)
    ok = set(raw) == {c["config_id"] for c in every}
    for c in every:
        rows = raw.get(c["config_id"], [])
        ok &= [row["seed"] for row in rows] == c["seeds"].split(";") and all(row["partition"] == c["partition"]
                                                                            for row in rows)
    check(ok, "each configuration has exactly its replications, its seeds and a single partition")
    all_rows = [row for g in raw.values() for row in g]
    check(all(float(row["max_abs_W_minus_Wq_plus_S_s"]) < 1e-9 for row in all_rows),
          "mean system delay = waiting time + service time for every packet (W = Wq + S)")
    check(all(0 <= float(row["utilization"]) <= 1 and float(row["min_system_delay_s"]) >= 0 for row in all_rows),
          "utilization in [0, 1] and delays >= 0")

    for summary_name, raw_name, partitions in [
            ("summary_train_validation.csv", "raw_train_validation.csv", ["train", "validation"]),
            ("summary_tests.csv", "raw_tests.csv", ["test_A", "test_B", "sensitivity"]),
            ("summary_sizing_verification.csv", "raw_sizing_verification.csv", ["sizing_verification"])]:
        cfg = [c for c in every if c["partition"] in partitions]
        check(_identical(execution.summary(cfg, read_csv(d / raw_name)), read_csv(d / summary_name)),
              f"{summary_name} identical to the recomputation from {raw_name}")

    model = models.load(d / "selected_model.json")
    naive = models.load(d / "naive_model.json")
    sha_model = _sha(d / "selected_model.json")
    log = (d / "freeze_log.txt").read_text(encoding="utf-8")
    check(sha_model in log, "evaluated model = frozen model of this run (SHA-256 in freeze_log.txt)")
    check("test files present at freeze time: none" in log, "no test file existed when the model was frozen")
    check(set(model["features_used"]) <= models.ALLOWED_FEATURES, f"model features allowed: {model['features_used']}")
    check(all(r["model_sha256"] == sha_model for r in read_csv(d / "sizing_prediction.csv")),
          "arrival-rate limits predicted with the frozen model")

    methods = [("naive", naive), ("analytic", models.ANALYTIC_MODEL), ("model", model)]
    summary_tv = read_csv(d / "summary_train_validation.csv")
    summary_t = read_csv(d / "summary_tests.csv")
    check(_identical(ev.predictions([s for s in summary_t if s["partition"] in ("test_A", "test_B")], methods),
                     read_csv(d / "test_predictions.csv")), "test predictions recomputed from the frozen model")
    check(_identical(ev.predictions([s for s in summary_tv if s["partition"] == "validation"], methods),
                     read_csv(d / "validation_predictions.csv")), "validation predictions recomputed")
    check(_identical(ev.metrics(read_csv(d / "validation_predictions.csv") + read_csv(d / "test_predictions.csv"),
                                ["naive", "analytic", "model"]), read_csv(d / "metrics.csv")),
          "metrics recomputed from the predictions")
    for r in read_csv(d / "sizing_prediction.csv"):
        x = models.find_arrival_rate_limit(model, float(r["capacity_bps"]), r["packet_size_distribution"],
                                           r["arrival_process"])
        check(_equal(x["arrival_rate_limit_pps"], r["predicted_arrival_rate_limit_pps"]),
              f"arrival-rate limit ({r['packet_size_distribution']}) recomputed: "
              f"{r['predicted_arrival_rate_limit_pps']} packets/s")

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        figure_predicted_vs_simulated(d / "test_predictions.csv", t / "a.png")
        figure_capacity_planning(d / "sizing_prediction.csv", d / "summary_sizing_verification.csv",
                                 d / "test_predictions.csv", d / "selected_model.json", t / "b.png")
        figure_model_selection(d / "model_selection.csv", t / "c.png")
        for name, f in [("fig_predicted_vs_simulated.png", "a.png"), ("fig_capacity_planning_150k.png", "b.png"),
                        ("fig_model_selection.png", "c.png")]:
            check(_sha(t / f) == _sha(d / name), f"{name} identical (byte for byte) to a fresh plot from the CSV files")

    # ---- Provenance of the ORIGINAL (pre-migration) Sprint 2 run ---------------------------
    print("  -- original Sprint 2 records (provenance/original_outputs/resultats_sprint2/)")
    names = ["manifeste_configurations.csv", "manifeste_verification_dimensionnement.csv", "modele_selectionne.json",
             "journal_gel.txt", "dimensionnement_prediction.csv"]
    present = all((ORIGINAL / n).is_file() for n in names)
    check(present, "original frozen manifest, model, freeze log and sizing prediction preserved")
    if present:
        original_log = (ORIGINAL / "journal_gel.txt").read_text(encoding="utf-8")
        sha_orig_manifest = _sha(ORIGINAL / "manifeste_configurations.csv")
        sha_orig_model = _sha(ORIGINAL / "modele_selectionne.json")
        check(sha_orig_manifest in original_log,
              f"original freeze log records the SHA-256 of the preserved original manifest ({sha_orig_manifest[:12]}...)")
        check(sha_orig_model in original_log,
              f"original freeze log records the SHA-256 of the preserved original model ({sha_orig_model[:12]}...)")
        # The original log is in French; this phrase means "test files present at freeze time: none".
        check(re.search(r"fichiers de test présents au moment du gel : aucun", original_log) is not None,
              "original freeze log states that no test file existed at freeze time")
        original_sizing = read_csv(ORIGINAL / "dimensionnement_prediction.csv")
        check(all(r["modele_sha256"] == sha_orig_model for r in original_sizing),
              "original arrival-rate limits were predicted with the preserved original model")
        for original_name, new_rows in [("manifeste_configurations.csv", man),
                                        ("manifeste_verification_dimensionnement.csv", man_v)]:
            cols = COLUMNS["manifest"]
            old_rows = read_csv(ORIGINAL / original_name)
            same = len(old_rows) == len(new_rows) and all(
                _same_cell(value(v), n[cols[k]]) for o, n in zip(old_rows, new_rows) for k, v in o.items())
            check(same, f"regenerated {('configuration' if 'config' in original_name else 'sizing verification')} "
                        f"manifest = original {original_name} (same config_id, parameters, seeds, partitions)")
        original_model = models.load(ORIGINAL / "modele_selectionne.json")
        check(original_model["coefficients"] == model["coefficients"] and original_model["bases"] == model["bases"],
              "regenerated model coefficients identical to the original frozen model (bit for bit)")
        new_sizing = read_csv(d / "sizing_prediction.csv")
        check([(value(o["loi_taille"]), o["lambda_limite_predit_pps"]) for o in original_sizing]
              == [(n["packet_size_distribution"], n["predicted_arrival_rate_limit_pps"]) for n in new_sizing],
              "regenerated predicted arrival-rate limits identical to the original ones")

    print("All Sprint 2 checks passed." if not failures else f"{len(failures)} check(s) failed.")
    return not failures


if __name__ == "__main__":
    sys.exit(0 if verify(ROOT / "results_sprint2") else 1)
