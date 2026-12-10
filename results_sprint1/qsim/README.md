# QSim records (Sprint 1)

`qsim_raw.csv` and `qsim_summary.csv` are **English-header copies** of the QSim records of the run
of 2026-12-10 15:51. They were produced by `migration/convert_qsim_records.py` through the
explicit mapping of `migration/mapping.py`. Every number is copied unchanged as text;
`migration/compare_with_original.py` checks this.

The originals, the raw QSim console output (`qsim_sorties_brutes.txt`), the run status
(`statut_qsim.txt`, French) and the `tracefile` written by QSim are kept byte for byte in
`provenance/original_outputs/resultats/qsim/`.

QSim takes no seed, so these values cannot be regenerated. Running `compare_qsim.py` again
**overwrites** the two CSV files in this folder with a new, different run and adds
`qsim_raw_output.txt`, `qsim_status.txt` and `work/tracefile`.
