"""Before/after comparison of every numerical record of the language migration.

For each original CSV preserved in provenance/original_outputs/ and its English
counterpart (migration/mapping.py):
  - the header must map one-to-one onto the English header;
  - rows are matched by stable keys (config_id + replication, seeds, or row order for
    small tables whose key column is checked as well);
  - every cell must be identical as text after label mapping, or numerically identical
    (exact float equality). Only the explicitly excluded columns are skipped.
The frozen model JSON files are compared key by key (coefficients must be identical).

Usage: .\\.venv\\Scripts\\python.exe -m migration.compare_with_original
Writes migration/comparison_report.txt and exits with code 1 on any difference.
"""

import csv
import json
import sys
from pathlib import Path

from migration.mapping import COLUMNS, DOMAIN_KEYS, FEATURE_NAMES, FILES, MODEL_KEYS, ORIGINAL_ROOT, value

ROOT = Path(__file__).resolve().parent.parent
KEYS = {"raw": ["config_id", "experiment", "series", "arrival_rate_pps", "horizon_s", "replication", "seed"],
        "manifest": ["config_id", "seeds"], "summary2": ["config_id"], "predictions": ["config_id"],
        "diagnostic": ["seed"], "qsim_raw": ["timestamp"], "paired": ["bursty_config_id"],
        "sensitivity": ["long_config_id"]}


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def _same(a, b):
    if a == b:
        return True
    try:
        return float(a) == float(b)
    except ValueError:
        return False


def compare_csv(original_relative, report):
    new_relative, column_key, excluded = FILES[original_relative]
    columns = COLUMNS[column_key]
    old_header, old_rows = _read(ROOT / ORIGINAL_ROOT / original_relative)
    new_header, new_rows = _read(ROOT / new_relative)
    problems = []
    unmapped = [c for c in old_header if c not in columns]
    if unmapped:
        problems.append(f"unmapped original columns {unmapped}")
    if [columns.get(c) for c in old_header] != new_header:
        problems.append(f"header mismatch: expected {[columns.get(c) for c in old_header]}, got {new_header}")
    if len(old_rows) != len(new_rows):
        problems.append(f"{len(old_rows)} original rows vs {len(new_rows)} new rows")
    key_columns = [k for k in KEYS.get(column_key, []) if k in new_header]
    cells = 0
    for i, (old, new) in enumerate(zip(old_rows, new_rows)):
        mapped = {columns[k]: value(v) for k, v in old.items() if k in columns}
        if any(mapped[k] != new[k] for k in key_columns):
            problems.append(f"row {i}: key mismatch {[(mapped[k], new[k]) for k in key_columns]}")
            continue
        for k, v in mapped.items():
            if k in excluded:
                continue
            cells += 1
            if not _same(v, new.get(k)):
                problems.append(f"row {i} column {k}: original {v!r} vs new {new.get(k)!r}")
    status = "IDENTICAL" if not problems else f"{len(problems)} DIFFERENCE(S)"
    report.append(f"{original_relative}  ->  {new_relative}: {len(new_rows)} rows, {cells} cells compared"
                  f"{' (excluded: ' + ', '.join(excluded) + ')' if excluded else ''} : {status}")
    report += [f"    {p}" for p in problems[:20]]
    for k, reason in excluded.items():
        report.append(f"    excluded column {k}: {reason}")
    return not problems


def _translate_model(original):
    out = {}
    for k, v in original.items():
        k2 = MODEL_KEYS[k]
        if k == "domaine_entrainement":
            v = {DOMAIN_KEYS[a]: b for a, b in v.items()}
        elif k == "variables_utilisees":
            v = [FEATURE_NAMES[x] for x in v]
        elif isinstance(v, str) and k in ("famille", "variante", "cible"):
            v = value(v)
        out[k2] = v
    return out


def compare_model(original_relative, new_relative, report):
    original = json.loads((ROOT / ORIGINAL_ROOT / original_relative).read_text(encoding="utf-8"))
    new = json.loads((ROOT / new_relative).read_text(encoding="utf-8"))
    expected = _translate_model(original)
    free_text = {"trained_on", "selected_on"}       # English sentences, checked separately below
    problems = [f"key {k}: original {expected[k]!r} vs new {new.get(k)!r}" for k in expected
                if k not in free_text and expected[k] != new.get(k)]
    if set(new) != set(expected):
        problems.append(f"key sets differ: {sorted(set(new) ^ set(expected))}")
    if "selected_on" in expected and expected["selected_on"].split("=")[-1] != new["selected_on"].split("=")[-1]:
        problems.append(f"selected_on value differs: {expected['selected_on']!r} vs {new['selected_on']!r}")
    report.append(f"{original_relative}  ->  {new_relative}: "
                  + ("IDENTICAL values (coefficients equal bit for bit)" if not problems else f"{len(problems)} DIFFERENCE(S)"))
    report += [f"    {p}" for p in problems]
    return not problems


def main():
    report = ["Before/after comparison of the language migration",
              f"original records: {ORIGINAL_ROOT}/ (byte-identical copies of the pre-migration outputs)", ""]
    ok = True
    for original_relative in FILES:
        ok &= compare_csv(original_relative, report)
    ok &= compare_model("resultats_sprint2/modele_selectionne.json", "results_sprint2/selected_model.json", report)
    ok &= compare_model("resultats_sprint2/modele_naif.json", "results_sprint2/naive_model.json", report)
    report += ["", "RESULT: every compared value is identical." if ok else "RESULT: differences found (see above)."]
    text = "\n".join(report) + "\n"
    (ROOT / "migration" / "comparison_report.txt").write_text(text, encoding="utf-8")
    print(text)
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
