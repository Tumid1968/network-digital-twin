# Language migration record (French → English, 2026-12-10)

English is the required language for all project-authored material from 2026-12-10 onwards,
including future sprints, the final report, the slides and the oral presentation. This file
records how the repository was converted.

The migration changed **no** experimental design element:
- seeds, partitions, parameter values and formulas;
- model coefficients and numerical results.

Seeds, partitions and parameters are recorded in the manifests and in the code (`twin/plan.py`,
`simulator/experiments.py`). No new experiment or model improvement was made.

## 1. Scope

**Converted**: README, Sprint 2 report, the Sprint 1 brief (translated), and every source file.
In the source files this covers file, module, function and variable names, comments, docstrings,
test names, CLI options, help text, messages and warnings. Output directories, CSV file names,
headers and labels, figure text, model metadata, manifests and check messages were converted
as well.

**Not edited**:
- `.venv/` and caches;
- `references/` (course PDFs);
- `provenance/` (original records, see [provenance/README.md](provenance/README.md)).

The repository is not a git repository. Before the migration:
- every file's modification time matched either the original material or the Sprint 1–2 work;
- no other uncommitted user work was found;
- a full copy of the project (without `.venv`) was taken for the comparison.

No report or slide sources existed yet.

## 2. Baseline before migration

- 33 tests passed; both deliverable checks (`verifier_livrables.py`, `verifier_sprint2.py`) passed.
- Configurations / replications per partition:
  - train 96 / 480;
  - validation 84 / 420;
  - test_A 27 / 270;
  - test_B 18 / 180;
  - sensitivity 4 / 40;
  - sizing_verification 21 / 210.
- Selected model `RL3-normalisee` (now `LR3-normalized`), coefficients
  [1.0059568196269792, 0.4947106250798378, 0.4955230681205379, 0.00020636062698436985,
  0.0024099929421037003].
- Predicted 400 ms arrival-rate limits at 150 kbit/s: exponential 20.909, constant 22.120,
  bimodal 21.101 packets/s.

| Partition | Method | MAE (ms) | Bias (ms) | False reassurances (of which clear) |
|---|---|---|---|---|
| test_A | naive | 177.35406407724065 | +41.112706556864005 | 7 (6) |
| test_A | analytic | 3.9125981732854607 | +0.6190572289717656 | 0 (0) |
| test_A | model | 5.545406428266669 | +4.0716230570757395 | 0 (0) |
| test_B | naive | 283.97518821576347 | −230.15464972441467 | 11 (10) |
| test_B | analytic | 355.2712487524896 | −355.2712487524896 | 10 (9) |
| test_B | model | 355.0977904413003 | −355.0977904413003 | 10 (9) |

## 3. Main renamings

| Before | After |
|---|---|
| `lancer_experiences.py` | `run_sprint1.py` |
| `verifier_livrables.py` | `verify_sprint1.py` |
| `diagnostic_dispersion.py` | `diagnose_dispersion.py` |
| `comparer_qsim.py` | `compare_qsim.py` |
| `lancer_sprint2.py` | `run_sprint2.py` |
| `verifier_sprint2.py` | `verify_sprint2.py` |
| `predire_delai.py` | `predict_delay.py` |
| package `simulateur/` (`parametres`, `generation`, `fifo`, `theorie`, `agregation`, `experiences`, `figures`) | `simulator/` (`parameters`, `generation`, `fifo`, `theory`, `aggregation`, `experiments`, `figures`) |
| package `jumeau/` (`profils`, `plan`, `execution`, `modeles`, `evaluation`, `figures`) | `twin/` (`profiles`, `plan`, `execution`, `models`, `evaluation`, `figures`) |
| `tests/test_controles.py` | `tests/test_sprint1.py` |
| `COMPTE_RENDU_SPRINT_2.md` | `SPRINT2_REPORT.md` |
| `resultats/` | `results_sprint1/` |
| `resultats_sprint2/` | `results_sprint2/` |

**`predict_delay.py` options**

| Before | After |
|---|---|
| `--capacite` | `--capacity-bps` |
| `--debit` | `--arrival-rate` |
| `--charge` | `--offered-load` |
| `--loi` | `--packet-size-distribution` |
| `--profil` | `--arrival-process` |
| `--taille-moyenne` | `--mean-packet-size-bits` |
| `--limite` | `--find-limit` |
| `--modele` | `--model` |

**Labels**:
- packet-size distributions: `exponential`, `constant`, `bimodal`;
- arrival processes: `poisson`, `bursty`;
- partitions: `train`, `validation`, `test_A`, `test_B`, `sensitivity`, `sizing_verification`;
- model variants: `LR1/LR2/LR3-normalized`, `kNN…-normalized`.

File-by-file and column-by-column correspondences are listed in `migration/mapping.py`.

**Terminology used throughout**:
- arrival rate λ (packets/s);
- service rate μ (packets/s);
- offered load ρ = λ/μ;
- mean service time E[S];
- mean waiting time Wq;
- **mean system delay** W = waiting time + service time;
- mean number in system L;
- (maximum) system occupancy;
- packet size;
- burst size;
- replication;
- 95% confidence interval.

## 4. How the data were migrated

1. **Original records preserved.** The original output folders were **moved unchanged** to
   `provenance/original_outputs/` (37 files, SHA-256 identical to the pre-migration copy).
   The original Sprint 1 brief was copied to `provenance/original_documents/`.
2. **Simulated results regenerated.** All simulated results were regenerated by the English
   entry points from the same seeds (`run_sprint1.py`, `diagnose_dispersion.py`,
   `run_sprint2.py`). The computations were translated statement by statement, without changing
   their order, so the numbers are reproduced exactly.
3. **QSim records converted.** QSim has no seed and cannot be regenerated. Its two CSV files
   were converted to English headers by `migration/convert_qsim_records.py`, through the
   explicit mapping, with numbers copied as text. The raw QSim console output and status file
   remain only in `provenance/`, exactly as received.
4. **Figures regenerated.** Figures were regenerated from the verified CSV files with English
   titles, axis labels, legends and captions, and inspected visually. Their file hashes differ
   from the originals, as expected for translated images.
5. **Stable identifiers.** `config_id` values were **not** translated: they are the join keys of
   the manifests, raw results and the hashed original records. Their tokens are frozen French
   abbreviations:

   | Token | Meaning |
   |---|---|
   | `entrainement` | train |
   | `sensibilite` | sensitivity |
   | `verification_dimensionnement` | sizing verification |
   | `exp` / `cst` / `bim` | exponential / constant / bimodal sizes |
   | `poi` / `raf` | Poisson / bursty arrivals |

## 5. Verification after migration

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -v` | 33 tests passed |
| `run_sprint1.py` (13.7 s) and `verify_sprint1.py` | all checks passed |
| `run_sprint2.py` (51.4 s) and `verify_sprint2.py` | all checks passed, including the provenance checks below |
| `python -m migration.compare_with_original` | **every compared value identical** (24 CSV files, 2 model JSON files; report in `migration/comparison_report.txt`) |

**Provenance checks** (in `verify_sprint2.py`):
- the original freeze log cites the SHA-256 of the preserved original manifest and model;
- it states that no test file existed at freeze time;
- the original limits cite the original model hash;
- the regenerated manifests are identical to the originals (config_id, parameters, seeds,
  partitions);
- the regenerated coefficients are identical bit for bit;
- the regenerated arrival-rate limits are identical.

**Comparison method.**
- Rows are matched on stable keys: config_id, replication and seed.
- Each cell must be identical after label mapping. 68,489 cells were compared, plus the model
  JSON files key by key.
- Columns excluded from equality, and why:
  - `threshold_400ms.csv: comment`: free text rewritten in English. Its numbers (`0.4`, `14.0`)
    were checked by hand.
  - `sizing_prediction.csv: model_sha256` and `timestamp`: these are, by design, the hash of the
    new English model file and the time of the new run.

**Test A / Test B after migration**: identical to section 2.
- MAE, bias and false-reassurance counts are equal to the last digit.
- The three predicted limits are unchanged: 20.909, 22.120 and 21.101 packets/s.

**Language checks.**
- Project-authored files were searched for French terms, including unaccented forms: debit,
  delai, graine, rafale, chauffe, seuil, modele, partition names. Every match was inspected; the
  remaining ones are intentional (section 6).
- Every command, path and link of `README.md` was checked after renaming.

## 6. Original-language material intentionally kept

- `provenance/`: original records and the original brief (French, byte for byte).
- `config_id` values and their frozen tokens (see above), in CSV files and in `twin/plan.py`.
- `migration/mapping.py`, which must quote the original French headers and labels to map them.
- `verify_sprint2.py`: one French phrase, quoted to check the original freeze log
  ("fichiers de test présents au moment du gel : aucun" = "test files present at freeze time:
  none").
- Names of preserved original files, cited in documentation and in `verify_sprint2.py`.
- Raw QSim console output: its `###` header lines, written by the original script, are in French
  (e.g. "code retour" = exit code). It is kept as received.
