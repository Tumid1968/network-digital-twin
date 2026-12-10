"""Explicit French -> English mapping used by the 2026-12-10 language migration.

The original (French) result files are preserved byte for byte in
provenance/original_outputs/. This module states, file by file, how each original CSV
header and each categorical label maps to its English equivalent. It is used by:
  - migration/convert_qsim_records.py  (QSim records cannot be re-run identically),
  - migration/compare_with_original.py (before/after numerical comparison),
  - verify_sprint2.py                  (link between regenerated and frozen records).
Numbers are never transformed: only headers and categorical labels are mapped.
config_id values are stable identifiers and are NOT translated (see twin/plan.py).
"""

ORIGINAL_ROOT = "provenance/original_outputs"

_RAW = {
    "config_id": "config_id", "partition": "partition", "capacite_bps": "capacity_bps", "lambda_pps": "arrival_rate_pps",
    "rho": "rho", "loi_taille": "packet_size_distribution", "cs2": "cs2", "profil_arrivee": "arrival_process",
    "taille_rafale": "burst_size", "experience": "experiment", "serie": "series", "horizon_s": "horizon_s",
    "chauffe_s": "warmup_s", "replication": "replication", "graine": "seed", "n_paquets_fenetre": "packets_in_window",
    "debit_observe_pps": "observed_arrival_rate_pps", "utilisation": "utilization",
    "population_moy_L": "mean_number_in_system_L", "file_moy_Lq": "mean_number_in_queue_Lq",
    "delai_moy_W_s": "mean_system_delay_W_s", "attente_moy_Wq_s": "mean_waiting_time_Wq_s",
    "service_moy_S_s": "mean_service_time_S_s", "ecart_max_W_moins_Wq_S_s": "max_abs_W_minus_Wq_plus_S_s",
    "frac_W_sup_400ms": "fraction_W_above_400ms", "little_lambda_obs_x_W": "little_observed_rate_times_W",
    "occupation_max_avec_service": "max_system_occupancy_incl_service", "delai_min_s": "min_system_delay_s",
    "attente_min_s": "min_waiting_time_s", "n_paquets_total": "packets_total", "taille_moy_bits": "mean_packet_size_bits",
    "delai_moy_W_ms": "mean_system_delay_W_ms",
}
_MANIFEST = {k: _RAW[k] for k in ["config_id", "partition", "capacite_bps", "taille_moy_bits", "lambda_pps", "rho",
                                  "loi_taille", "cs2", "profil_arrivee", "taille_rafale", "horizon_s", "chauffe_s"]}
_MANIFEST.update({"n_replications": "n_replications", "graines": "seeds", "reference": "reference_partition"})
_CONFIG = {k: _RAW[k] for k in ["config_id", "partition", "capacite_bps", "lambda_pps", "rho", "loi_taille", "cs2",
                                "profil_arrivee", "taille_rafale"]}
_SUMMARY2 = dict(_CONFIG, horizon_s="horizon_s", chauffe_s="warmup_s", n_replications="n_replications",
                 W_sim_moy_ms="sim_mean_delay_ms", W_sim_ecart_type_ms="sim_delay_std_ms",
                 W_sim_ic95_ms="sim_delay_ci95_ms", W_sim_min_ms="sim_delay_min_ms", W_sim_max_ms="sim_delay_max_ms",
                 position_ic95_vs_400ms="ci95_position_vs_400ms", debit_observe_moy_pps="observed_arrival_rate_mean_pps",
                 ecart_debit_relatif_pct="arrival_rate_relative_error_pct", population_moy="mean_number_in_system",
                 utilisation_moy="utilization_mean", taille_moy_bits_mesuree="measured_mean_packet_size_bits",
                 service_moy_mesure_ms="measured_mean_service_time_ms",
                 frac_paquets_W_sup_400ms="fraction_packets_W_above_400ms", occupation_max="max_system_occupancy",
                 ecart_max_W_moins_Wq_S_s="max_abs_W_minus_Wq_plus_S_s")
_PRED = dict(_CONFIG, n_replications="n_replications", W_sim_moy_ms="sim_mean_delay_ms",
             W_sim_ic95_ms="sim_delay_ci95_ms", W_sim_ecart_type_ms="sim_delay_std_ms",
             position_ic95_vs_400ms="ci95_position_vs_400ms")
for _fr, _en in [("naif", "naive"), ("analytique", "analytic"), ("modele", "model")]:
    _PRED.update({f"pred_{_fr}_ms": f"pred_{_en}_ms", f"erreur_{_fr}_ms": f"error_{_en}_ms",
                  f"decision_{_fr}": f"decision_{_en}"})

COLUMNS = {
    "raw": _RAW,
    "manifest": _MANIFEST,
    "summary_A": {"ligne": "row", "duree_s": "duration_s", "n_replications": "n_replications",
                  "utilisation_moy": "utilization_mean", "utilisation_ecart_type": "utilization_std",
                  "population_moy": "mean_number_in_system_mean", "population_ecart_type": "mean_number_in_system_std",
                  "delai_moy_ms": "mean_system_delay_ms", "delai_ecart_type_ms": "mean_system_delay_std_ms",
                  "delai_ic95_ms": "mean_system_delay_ci95_ms", "delai_min_rep_ms": "delay_min_replication_ms",
                  "delai_max_rep_ms": "delay_max_replication_ms", "ecart_relatif_delai_pct": "relative_delay_error_pct",
                  "occupation_max_avec_service": "max_system_occupancy_incl_service"},
    "summary_B": {"serie": "series", "lambda_pps": "arrival_rate_pps", "charge_theorique_rho": "offered_load_rho",
                  "n_replications": "n_replications", "delai_theorique_ms": "theoretical_delay_ms",
                  "delai_simule_moy_ms": "simulated_mean_delay_ms", "delai_ecart_type_ms": "delay_std_ms",
                  "delai_ic95_ms": "delay_ci95_ms", "delai_min_rep_ms": "delay_min_replication_ms",
                  "delai_max_rep_ms": "delay_max_replication_ms", "ecart_relatif_pct": "relative_error_pct",
                  "theorie_vs_400ms": "theory_vs_400ms", "simulation_moy_vs_400ms": "simulated_mean_vs_400ms",
                  "simulation_ic95_vs_400ms": "simulated_ci95_vs_400ms",
                  "population_theorique": "theoretical_mean_number_in_system",
                  "population_simulee_moy": "simulated_mean_number_in_system",
                  "population_ecart_type": "mean_number_in_system_std",
                  "utilisation_simulee_moy": "simulated_utilization_mean",
                  "occupation_max_avec_service": "max_system_occupancy_incl_service",
                  "limite_file_TP_atteinte": "tp_queue_limit_reached"},
    "threshold": {"resultat": "result", "provenance": "source", "valeur": "value", "commentaire": "comment"},
    "diagnostic": {"graine": "seed", "lambda_pps": "arrival_rate_pps", "horizon_s": "horizon_s",
                   "chauffe_s": "warmup_s", "delai_moy_W_ms": "mean_system_delay_W_ms"},
    "qsim_raw": {"experience": "experiment", "lambda_pps": "arrival_rate_pps",
                 "distribution_taille": "packet_size_distribution", "duree_s": "duration_s",
                 "replication": "replication", "horodatage": "timestamp", "commande": "command", "paquets": "packets",
                 "pertes": "dropped_packets", "utilisation": "utilization", "delai_moy_s": "mean_system_delay_s",
                 "population_moy": "mean_number_in_system", "taux_perte": "drop_rate",
                 "delai_moy_ms": "mean_system_delay_ms",
                 "sortie_identique_a_un_run_precedent": "output_identical_to_previous_run"},
    "qsim_summary": {"experience": "experiment", "lambda_pps": "arrival_rate_pps",
                     "distribution_taille": "packet_size_distribution", "duree_s": "duration_s", "n_runs": "n_runs",
                     "modele_theorique": "theoretical_model", "delai_theorique_ms": "theoretical_delay_ms",
                     "delai_qsim_moy_ms": "qsim_mean_delay_ms", "delai_qsim_ecart_type_ms": "qsim_delay_std_ms",
                     "delai_qsim_ic95_ms": "qsim_delay_ci95_ms", "ecart_relatif_pct": "relative_error_pct",
                     "utilisation_theorique": "theoretical_utilization", "utilisation_qsim_moy": "qsim_utilization_mean",
                     "population_theorique": "theoretical_mean_number_in_system",
                     "population_qsim_moy": "qsim_mean_number_in_system",
                     "population_qsim_ecart_type": "qsim_mean_number_in_system_std",
                     "pertes_totales": "total_dropped_packets", "runs_dupliques": "duplicate_runs"},
    "summary2": _SUMMARY2,
    "predictions": _PRED,
    "metrics": {"partition": "partition", "plage_charge": "load_band", "methode": "method",
                "n_configurations": "n_configurations", "MAE_ms": "MAE_ms", "biais_moyen_ms": "mean_bias_ms",
                "erreur_relative_abs_moy_pct": "mean_abs_relative_error_pct", "erreur_abs_max_ms": "max_abs_error_ms",
                "faux_rassurants": "false_reassurances",
                "dont_IC95_entierement_au_dessus": "of_which_ci95_entirely_above", "fausses_alertes": "false_alarms",
                "dont_IC95_entierement_sous": "of_which_ci95_entirely_below",
                "configs_IC95_recouvrant_400ms": "configs_ci95_overlapping_400ms"},
    "selection": {"famille": "family", "variante": "variant", "cible": "target", "MAE_entrainement_ms": "train_MAE_ms",
                  "MAE_validation_ms": "validation_MAE_ms", "selectionne": "selected"},
    "paired": {"config_id_rafales": "bursty_config_id", "config_id_jumelle_poisson": "poisson_twin_config_id",
               "partition_jumelle": "twin_partition", "loi_taille": "packet_size_distribution", "rho": "rho",
               "W_rafales_sim_ms": "bursty_sim_delay_ms", "W_rafales_ic95_ms": "bursty_ci95_ms",
               "W_poisson_sim_ms": "poisson_sim_delay_ms", "W_poisson_ic95_ms": "poisson_ci95_ms",
               "effet_rafales_ms": "burst_effect_ms", "rapport_rafales_sur_poisson": "bursty_to_poisson_ratio",
               "pred_modele_rafales_ms": "model_pred_bursty_ms", "pred_modele_jumelle_ms": "model_pred_twin_ms",
               "prediction_identique_a_la_jumelle": "prediction_identical_to_twin",
               "theorie_MXG1_exacte_ms": "exact_MXG1_theory_ms", "ecart_sim_vs_MXG1_pct": "sim_vs_MXG1_pct",
               "theorie_MG1_sans_rafale_ms": "MG1_theory_ignoring_bursts_ms"},
    "sensitivity": {"config_id_long": "long_config_id", "config_id_standard": "standard_config_id",
                    "capacite_bps": "capacity_bps", "loi_taille": "packet_size_distribution",
                    "profil_arrivee": "arrival_process", "rho": "rho", "W_standard_ms": "standard_delay_ms",
                    "ic95_standard_ms": "standard_ci95_ms", "n_standard": "standard_n",
                    "W_long_x4_ms": "long_x4_delay_ms", "ic95_long_ms": "long_ci95_ms", "n_long": "long_n",
                    "difference_ms": "difference_ms", "difference_relative_pct": "relative_difference_pct",
                    "IC95_se_recouvrent": "ci95_overlap", "position_400_standard": "standard_position_vs_400",
                    "position_400_long": "long_position_vs_400", "conclusion_400ms_change": "400ms_conclusion_changes"},
    "sizing_prediction": {"capacite_bps": "capacity_bps", "loi_taille": "packet_size_distribution",
                          "profil_arrivee": "arrival_process", "lambda_limite_predit_pps": "predicted_arrival_rate_limit_pps",
                          "rho_limite_predit": "predicted_rho_limit", "pas_recherche_pps": "search_step_pps",
                          "franchissements_seuil": "threshold_crossings",
                          "courbe_predite_croissante": "predicted_curve_increasing",
                          "franchit_avant_saturation": "crosses_before_saturation",
                          "lambda_limite_theorique_pps": "theoretical_arrival_rate_limit_pps",
                          "modele_sha256": "model_sha256", "horodatage": "timestamp"},
    "sizing_result": {"loi_taille": "packet_size_distribution", "lambda_limite_predit_pps": "predicted_arrival_rate_limit_pps",
                      "lambda_limite_theorique_pps": "theoretical_arrival_rate_limit_pps",
                      "pas_verification_pps": "verification_step_pps",
                      "plus_grand_lambda_IC95_sous_400": "largest_rate_ci95_below_400",
                      "plus_petit_lambda_IC95_au_dessus_400": "smallest_rate_ci95_above_400",
                      "lambdas_indetermines": "undetermined_rates",
                      "intervalle_franchissement_mesure_pps": "measured_crossing_interval_pps",
                      "prediction_dans_intervalle_mesure": "prediction_inside_measured_interval",
                      "classement_coherent_avec_prediction": "classification_consistent_with_prediction",
                      "moyennes_simulees_croissantes": "simulated_means_increasing"},
}

# original path (under ORIGINAL_ROOT) -> (new path, column-map key, columns excluded from comparison, reason)
FILES = {
    "resultats/experience_A_brut.csv": ("results_sprint1/experiment_A_raw.csv", "raw", {}),
    "resultats/experience_A_synthese.csv": ("results_sprint1/experiment_A_summary.csv", "summary_A", {}),
    "resultats/experience_B_brut.csv": ("results_sprint1/experiment_B_raw.csv", "raw", {}),
    "resultats/experience_B_synthese.csv": ("results_sprint1/experiment_B_summary.csv", "summary_B", {}),
    "resultats/seuil_400ms.csv": ("results_sprint1/threshold_400ms.csv", "threshold",
                                  {"comment": "free-text comment, rewritten in English (numbers checked by hand)"}),
    "resultats/diagnostic_lambda10_100graines.csv": ("results_sprint1/dispersion_diagnostic_lambda10_100seeds.csv",
                                                     "diagnostic", {}),
    "resultats/qsim/qsim_brut.csv": ("results_sprint1/qsim/qsim_raw.csv", "qsim_raw", {}),
    "resultats/qsim/qsim_synthese.csv": ("results_sprint1/qsim/qsim_summary.csv", "qsim_summary", {}),
    "resultats_sprint2/manifeste_configurations.csv": ("results_sprint2/configuration_manifest.csv", "manifest", {}),
    "resultats_sprint2/manifeste_verification_dimensionnement.csv":
        ("results_sprint2/sizing_verification_manifest.csv", "manifest", {}),
    "resultats_sprint2/brut_entrainement_validation.csv": ("results_sprint2/raw_train_validation.csv", "raw", {}),
    "resultats_sprint2/brut_tests.csv": ("results_sprint2/raw_tests.csv", "raw", {}),
    "resultats_sprint2/brut_verification_dimensionnement.csv": ("results_sprint2/raw_sizing_verification.csv", "raw", {}),
    "resultats_sprint2/synthese_entrainement_validation.csv": ("results_sprint2/summary_train_validation.csv", "summary2", {}),
    "resultats_sprint2/synthese_tests.csv": ("results_sprint2/summary_tests.csv", "summary2", {}),
    "resultats_sprint2/synthese_verification_dimensionnement.csv":
        ("results_sprint2/summary_sizing_verification.csv", "summary2", {}),
    "resultats_sprint2/selection_modeles.csv": ("results_sprint2/model_selection.csv", "selection", {}),
    "resultats_sprint2/predictions_tests.csv": ("results_sprint2/test_predictions.csv", "predictions", {}),
    "resultats_sprint2/predictions_validation.csv": ("results_sprint2/validation_predictions.csv", "predictions", {}),
    "resultats_sprint2/metriques.csv": ("results_sprint2/metrics.csv", "metrics", {}),
    "resultats_sprint2/test_B_apparie.csv": ("results_sprint2/test_B_paired.csv", "paired", {}),
    "resultats_sprint2/sensibilite.csv": ("results_sprint2/sensitivity.csv", "sensitivity", {}),
    "resultats_sprint2/dimensionnement_prediction.csv": (
        "results_sprint2/sizing_prediction.csv", "sizing_prediction",
        {"model_sha256": "hash of the regenerated English model JSON (different keys, same coefficients)",
         "timestamp": "time of the regeneration run, not historical"}),
    "resultats_sprint2/dimensionnement_resultat.csv": ("results_sprint2/sizing_result.csv", "sizing_result", {}),
}

# Categorical labels (exact cell values). Values absent from this table are unchanged.
VALUES = {
    # partitions
    "entrainement": "train", "sensibilite": "sensitivity", "verification_dimensionnement": "sizing_verification",
    # packet-size distributions / arrival processes
    "exponentielle": "exponential", "constante": "constant", "bimodale": "bimodal", "rafales": "bursty",
    # Sprint 1 series and rows
    "principale": "main", "complementaire": "complementary",
    "Theorie M/M/1 stationnaire": "M/M/1 steady-state theory",
    # positions relative to 400 ms
    "sous 400 ms (IC95 entier)": "below 400 ms (entire 95% CI)",
    "au-dessus de 400 ms (IC95 entier)": "above 400 ms (entire 95% CI)",
    "indetermine (IC95 contient 400 ms)": "undetermined (95% CI contains 400 ms)",
    "sous 400 ms": "below 400 ms", "au-dessus de 400 ms": "above 400 ms",
    "sous": "below", "au-dessus": "above", "instable": "unstable",
    "accepte (<400)": "accept (<400)", "refuse (>=400)": "reject (>=400)",
    # load bands and methods
    "toutes": "all", "faible (rho < 0,6)": "low (rho < 0.6)",
    "intermediaire (0,6 <= rho < 0,85)": "intermediate (0.6 <= rho < 0.85)", "elevee (rho >= 0,85)": "high (rho >= 0.85)",
    "naif": "naive", "analytique": "analytic", "modele": "model", "regression_lineaire": "linear_regression",
    # model variants and targets
    "moyenne_entrainement": "train_mean", "normalisee": "normalized",
    "M/G/1 Pollaczek-Khinchine (M/M/1 si cs2=1, M/D/1 si cs2=0)":
        "M/G/1 Pollaczek-Khinchine (M/M/1 if cs2=1, M/D/1 if cs2=0)",
    "RL1-normalisee": "LR1-normalized", "RL2-normalisee": "LR2-normalized", "RL3-normalisee": "LR3-normalized",
    "RL2-ms": "LR2-ms", "kNN1-normalisee": "kNN1-normalized", "kNN3-normalisee": "kNN3-normalized",
    "kNN5-normalisee": "kNN5-normalized",
    "non encadré": "not bracketed",
    # Sprint 1 threshold table
    "theorie": "theory", "simulation Python": "Python simulation",
    "1. Seuil theorique M/M/1 (W = 400 ms)": "1. Theoretical M/M/1 threshold (W = 400 ms)",
    "2. Plus grand lambda de la grille principale avec delai simule moyen < 400 ms":
        "2. Largest main-grid lambda with simulated mean delay < 400 ms",
    "3a. Plus grand lambda (toutes series) dont l'IC95 est entierement sous 400 ms":
        "3a. Largest lambda (all series) whose 95% CI lies entirely below 400 ms",
    "3b. Plus petit lambda (toutes series) dont l'IC95 est entierement au-dessus de 400 ms":
        "3b. Smallest lambda (all series) whose 95% CI lies entirely above 400 ms",
    "3c. Lambdas dont l'IC95 contient 400 ms (zone d'incertitude)":
        "3c. Lambdas whose 95% CI contains 400 ms (uncertainty zone)",
    # QSim experiment label
    "taille constante": "constant size",
}

# Keys of the original model JSON files -> English keys.
MODEL_KEYS = {"famille": "family", "variante": "variant", "cible": "target", "bases": "bases",
              "coefficients": "coefficients", "variables_utilisees": "features_used", "entraine_sur": "trained_on",
              "selectionne_sur": "selected_on", "domaine_entrainement": "training_domain", "valeur_ms": "value_ms"}
DOMAIN_KEYS = {"rho_min": "rho_min", "rho_max": "rho_max", "capacites_bps": "capacities_bps", "cs2": "cs2",
               "taille_rafale": "burst_size", "taille_moy_bits": "mean_packet_size_bits"}
FEATURE_NAMES = {"rho": "rho", "cs2": "cs2", "temps_service_moy_s": "mean_service_time_s"}


def value(v):
    return VALUES.get(v, v)
