"""Create English-header copies of the Sprint 1 QSim records.

QSim takes no seed, so its Sprint 1 results cannot be regenerated identically. The
original records stay untouched in provenance/original_outputs/resultats/qsim/; this
script writes copies with English headers and labels to results_sprint1/qsim/ through
the explicit mapping of migration/mapping.py. Cell values other than mapped labels are
copied as text, character for character.

Usage: .\\.venv\\Scripts\\python.exe -m migration.convert_qsim_records
"""

import csv
from pathlib import Path

from migration.mapping import COLUMNS, FILES, ORIGINAL_ROOT, value

ROOT = Path(__file__).resolve().parent.parent


def convert(original_relative):
    new_relative, column_key, _ = FILES[original_relative]
    columns = COLUMNS[column_key]
    with open(ROOT / ORIGINAL_ROOT / original_relative, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in reader.fieldnames if c not in columns]
        if missing:
            raise SystemExit(f"unmapped columns in {original_relative}: {missing}")
        rows = [{columns[k]: value(v) for k, v in row.items()} for row in reader]
        header = [columns[c] for c in reader.fieldnames]
    target = ROOT / new_relative
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{original_relative} -> {new_relative} ({len(rows)} rows)")


if __name__ == "__main__":
    for name in ["resultats/qsim/qsim_brut.csv", "resultats/qsim/qsim_synthese.csv"]:
        convert(name)
