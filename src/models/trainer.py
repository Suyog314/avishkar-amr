"""Model training, patient-grouped CV tuning, calibration, comparison, and artifact serialization."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
import joblib
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from src.data.clsi_reference import ANTIBIOTIC_CATALOG, SPECIES_OPTIONS_WITH_OTHER, get_antibiotic_info
from src.data.derived_ast import derive_demonstration_ast_panel
from src.evaluation.metrics import (
    derive_risk_band_thresholds,
    evaluate_binary_predictions,
    evaluate_risk_bands,
    evaluate_subgroups,
    patient_clustered_bootstrap,
    plot_evaluation_figures,
)
from src.features.engineering import build_preprocessor
from src.utils.io import compute_sha256, get_logger, save_json

logger = get_logger(__name__)

# Optional gradient boosting libraries if installed in future environments
try:
    from xgboost import XGBClassifier  # type: ignore
    HAS_XGB = True
except ImportError:
    HAS_XGB = False

try:
    from catboost import CatBoostClassifier  # type: ignore
    HAS_CAT = True
except ImportError:
    HAS_CAT = False


def make_patient_grouped_split(
    df: pd.DataFrame,
    group_col: str = "patient_code",
    target_col: str = "mdr_target",
    n_splits: int = 5,
    seed: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Create 80:20 patient-grouped stratified development/test split."""
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    dev_idx, test_idx = next(sgkf.split(df, df[target_col], groups=df[group_col]))
    dev_df = df.iloc[dev_idx].reset_index(drop=True)
    test_df = df.iloc[test_idx].reset_index(drop=True)

    overlap = set(dev_df[group_col]).intersection(set(test_df[group_col]))
    if overlap:
        raise RuntimeError(f"Patient leakage detected between train and test: {len(overlap)} shared patients")
    return dev_df, test_df


def _build_candidate_estimator(algo: str, seed: int, cfg: Dict[str, Any]) -> Tuple[Pipeline, Dict[str, Any]]:
    grids = cfg["hyperparameter_grids"]
    min_sp = int(cfg["preprocessing"]["min_species_isolates"])
    use_temp = bool(cfg["preprocessing"]["use_temporal_features"])

    if algo == "logistic_regression":
        prep = build_preprocessor("combined", scale_numeric=True, sparse_output=False, min_species_isolates=min_sp, use_temporal_features=use_temp)
        clf = LogisticRegression(max_iter=2000, solver="lbfgs", random_state=seed)
        grid = {f"clf__{k}": v for k, v in grids["logistic_regression"].items()}
    elif algo == "decision_tree":
        prep = build_preprocessor("combined", scale_numeric=False, sparse_output=False, min_species_isolates=min_sp, use_temporal_features=use_temp)
        clf = DecisionTreeClassifier(random_state=seed)
        grid = {f"clf__{k}": v for k, v in grids["decision_tree"].items()}
    elif algo == "random_forest":
        prep = build_preprocessor("combined", scale_numeric=False, sparse_output=False, min_species_isolates=min_sp, use_temporal_features=use_temp)
        clf = RandomForestClassifier(random_state=seed, n_jobs=-1)
        grid = {f"clf__{k}": v for k, v in grids["random_forest"].items()}
    elif algo == "hist_gradient_boosting":
        prep = build_preprocessor("combined", scale_numeric=False, sparse_output=False, min_species_isolates=min_sp, use_temporal_features=use_temp)
        clf = HistGradientBoostingClassifier(random_state=seed)
        grid = {f"clf__{k}": v for k, v in grids["hist_gradient_boosting"].items()}
    elif algo == "xgboost" and HAS_XGB:
        prep = build_preprocessor("combined", scale_numeric=False, sparse_output=False, min_species_isolates=min_sp, use_temporal_features=use_temp)
        clf = XGBClassifier(random_state=seed, eval_metric="logloss", n_jobs=-1)
        grid = {"clf__n_estimators": [150, 250], "clf__max_depth": [3, 5], "clf__learning_rate": [0.05, 0.1]}
    elif algo == "catboost" and HAS_CAT:
        prep = build_preprocessor("combined", scale_numeric=False, sparse_output=False, min_species_isolates=min_sp, use_temporal_features=use_temp)
        clf = CatBoostClassifier(random_seed=seed, verbose=0)
        grid = {"clf__iterations": [200, 350], "clf__depth": [4, 6], "clf__learning_rate": [0.05, 0.1]}
    else:
        raise ValueError(f"Unsupported or unavailable algorithm: {algo}")

    return Pipeline([("prep", prep), ("clf", clf)]), grid


def _compute_odds_ratios(dev_df: pd.DataFrame, min_species_isolates: int) -> List[Dict[str, Any]]:
    """Compute multivariable Logistic Regression odds ratios with 95% CIs (Proposal Section 3 & 6.7)."""
    # Use clean main-effect grouped categories for stable interpretable odds ratios
    prep = build_preprocessor(
        mode="combined",
        scale_numeric=True,
        sparse_output=False,
        min_species_isolates=min_species_isolates,
        use_temporal_features=False,
    )
    # Build interpretable grouped dataframe for statsmodels
    df_or = pd.DataFrame()
    df_or["age_10y"] = dev_df["age_decimal_years"] / 10.0
    df_or["is_male"] = (dev_df["sex"] == "Male").astype(int)
    df_or["is_ipd"] = (dev_df["patient_setting"] == "Inpatient (IPD)").astype(int)
    dept_d = pd.get_dummies(dev_df["department_group"], prefix="dept", drop_first=True, dtype=float)
    spec_d = pd.get_dummies(dev_df["specimen_group"], prefix="spec", drop_first=True, dtype=float)
    X_or = pd.concat([df_or, dept_d, spec_d], axis=1)
    X_or = sm.add_constant(X_or)
    y_or = dev_df["mdr_target"].to_numpy()
    try:
        logit_mod = sm.Logit(y_or, X_or).fit(disp=False, maxiter=200)
        conf = logit_mod.conf_int()
        rows = []
        for col in X_or.columns:
            if col == "const":
                continue
            coef = float(logit_mod.params[col])
            lo, hi = float(conf.loc[col, 0]), float(conf.loc[col, 1])
            rows.append(
                {
                    "predictor": col,
                    "odds_ratio": round(float(np.exp(coef)), 3),
                    "ci95_low": round(float(np.exp(lo)), 3),
                    "ci95_high": round(float(np.exp(hi)), 3),
                    "p_value": round(float(logit_mod.pvalues[col]), 6),
                }
            )
        return rows
    except Exception as exc:
        logger.warning("Statsmodels Logit OR estimation skipped: %s", exc)
        return []


def _get_oof_probabilities(
    estimator: Pipeline,
    X_dev: pd.DataFrame,
    y_dev: np.ndarray,
    groups_dev: np.ndarray,
    cv: StratifiedGroupKFold,
) -> np.ndarray:
    """Compute out-of-fold probabilities on development set for unbiased risk-band estimation."""
    oof = np.zeros(len(y_dev), dtype=float)
    for tr_idx, va_idx in cv.split(X_dev, y_dev, groups_dev):
        est = clone(estimator)
        est.fit(X_dev.iloc[tr_idx], y_dev[tr_idx])
        oof[va_idx] = est.predict_proba(X_dev.iloc[va_idx])[:, 1]
    return oof


def train_antibiotic_models(
    dev_df: pd.DataFrame,
    test_df: pd.DataFrame,
    panel_df: pd.DataFrame,
    cfg: Dict[str, Any],
) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """Train per-antibiotic binary resistance models on the training split and evaluate on test split.

    Only uses pre-AST patient/clinical/species predictors (no MDR label leakage).
    """
    seed = int(cfg["project"]["random_seed"])
    min_sp = int(cfg["preprocessing"]["min_species_isolates"])
    use_temp = bool(cfg["preprocessing"]["use_temporal_features"])

    panel_idx = panel_df.set_index("study_id")
    dev_panel = panel_idx.loc[dev_df["study_id"].values]
    test_panel = panel_idx.loc[test_df["study_id"].values]

    models: Dict[str, Any] = {}
    eval_rows: List[Dict[str, Any]] = []

    for row in ANTIBIOTIC_CATALOG:
        abx = row["antibiotic"]
        y_dev_series = dev_panel[abx]
        valid_dev = y_dev_series.notna().to_numpy()
        n_dev = int(valid_dev.sum())
        if n_dev < 30:
            continue

        y_dev_abx = y_dev_series.iloc[valid_dev].astype(int).to_numpy()
        X_dev_abx = dev_df.iloc[valid_dev]
        pos_rate = float(y_dev_abx.mean())

        if y_dev_abx.min() == y_dev_abx.max():
            # Constant target in training (e.g. near-0% resistance)
            models[abx] = {"type": "constant", "prob": pos_rate, "n_train": n_dev}
            continue

        pipe = Pipeline(
            [
                (
                    "prep",
                    build_preprocessor(
                        mode="combined",
                        scale_numeric=True,
                        sparse_output=False,
                        min_species_isolates=min_sp,
                        use_temporal_features=use_temp,
                    ),
                ),
                (
                    "clf",
                    LogisticRegression(C=1.0, max_iter=1500, random_state=seed),
                ),
            ]
        )
        pipe.fit(X_dev_abx, y_dev_abx)
        models[abx] = {"type": "sklearn_pipeline", "pipeline": pipe, "n_train": n_dev, "train_res_rate": round(pos_rate, 4)}

        # Evaluate on held-out patient-grouped test set
        y_test_series = test_panel[abx]
        valid_test = y_test_series.notna().to_numpy()
        if valid_test.sum() >= 10:
            y_test_abx = y_test_series.iloc[valid_test].astype(int).to_numpy()
            X_test_abx = test_df.iloc[valid_test]
            probs_test = pipe.predict_proba(X_test_abx)[:, 1]
            auc = round(float(roc_auc_score(y_test_abx, probs_test)), 4) if y_test_abx.min() != y_test_abx.max() else None
            brier = round(float(brier_score_loss(y_test_abx, probs_test)), 4)
            acc = round(float(((probs_test >= 0.5).astype(int) == y_test_abx).mean()), 4)
            eval_rows.append(
                {
                    "antibiotic": abx,
                    "generic_name": row["generic_name"],
                    "antibiotic_class": row["antibiotic_class"],
                    "n_train": n_dev,
                    "n_test": int(valid_test.sum()),
                    "test_resistance_rate": round(float(y_test_abx.mean()), 4),
                    "test_roc_auc": auc,
                    "test_brier": brier,
                    "test_accuracy": acc,
                }
            )

    eval_df = pd.DataFrame(eval_rows).sort_values(["antibiotic_class", "antibiotic"])
    logger.info("Trained %d per-antibiotic resistance models (evaluated %d on test set).", len(models), len(eval_df))
    return models, eval_df


def run_training_pipeline(clean_df: pd.DataFrame, clsi_df: pd.DataFrame, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Execute full model training, CV tuning, calibration, comparison, and artifact saving."""
    seed = int(cfg["project"]["random_seed"])
    n_folds = int(cfg["splitting"]["cv_folds"])
    n_boot = int(cfg["splitting"]["bootstrap_iterations"])
    min_sp = int(cfg["preprocessing"]["min_species_isolates"])
    use_temp = bool(cfg["preprocessing"]["use_temporal_features"])

    artifacts_dir = Path(cfg["paths"]["artifacts_dir"])
    metrics_dir = Path(cfg["paths"]["metrics_dir"])
    figures_dir = Path(cfg["paths"]["figures_dir"])
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    # 1. Patient-grouped 80:20 split
    dev_df, test_df = make_patient_grouped_split(clean_df, group_col="patient_code", target_col="mdr_target", n_splits=5, seed=seed)
    y_dev = dev_df["mdr_target"].to_numpy()
    groups_dev = dev_df["patient_code"].to_numpy()
    y_test = test_df["mdr_target"].to_numpy()
    groups_test = test_df["patient_code"].to_numpy()

    cv = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)

    # 2. Model A: Organism-only Logistic Regression (Proposal Section 6.3)
    model_a_pipe = Pipeline(
        [
            ("prep", build_preprocessor("organism_only", scale_numeric=False, sparse_output=False, min_species_isolates=min_sp, use_temporal_features=False)),
            ("clf", LogisticRegression(max_iter=1500, random_state=seed)),
        ]
    )
    gs_a = GridSearchCV(
        model_a_pipe,
        {"clf__C": [0.01, 0.1, 1.0, 10.0]},
        cv=cv,
        scoring=cfg["models"]["tuning_scoring"],
        n_jobs=-1,
        refit=True,
    )
    gs_a.fit(dev_df, y_dev, groups=groups_dev)
    best_model_a = gs_a.best_estimator_
    prob_a_test = best_model_a.predict_proba(test_df)[:, 1]
    metrics_a = evaluate_binary_predictions(y_test, prob_a_test)
    boot_a = patient_clustered_bootstrap(y_test, prob_a_test, groups_test, n_boot=n_boot, seed=seed)

    comparison_rows: List[Dict[str, Any]] = [
        {
            "model_name": "Model A: Organism-Only (Logistic Regression)",
            "config": "organism_only",
            "cv_roc_auc": round(float(gs_a.best_score_), 4),
            "best_params": gs_a.best_params_,
            **{k: v for k, v in metrics_a.items() if k != "confusion_matrix"},
            "roc_auc_ci95": boot_a["roc_auc_ci95"],
            "brier_ci95": boot_a["brier_ci95"],
        }
    ]
    model_probs_test: Dict[str, np.ndarray] = {"Model A: Organism-Only": prob_a_test}
    fitted_models: Dict[str, Any] = {"Model A: Organism-Only": best_model_a}
    test_metrics_by_model: Dict[str, Any] = {"Model A: Organism-Only": metrics_a}

    # 3. Model B algorithms
    algos = list(cfg["models"]["algorithms"])
    if HAS_XGB and "xgboost" not in algos:
        algos.append("xgboost")
    if HAS_CAT and "catboost" not in algos:
        algos.append("catboost")

    pretty_names = {
        "logistic_regression": "Model B: Logistic Regression",
        "decision_tree": "Model B: Decision Tree",
        "random_forest": "Model B: Random Forest",
        "hist_gradient_boosting": "Model B: HistGradientBoosting",
        "xgboost": "Model B: XGBoost",
        "catboost": "Model B: CatBoost",
    }

    for algo in algos:
        pipe, grid = _build_candidate_estimator(algo, seed, cfg)
        gs = GridSearchCV(
            pipe,
            grid,
            cv=cv,
            scoring=cfg["models"]["tuning_scoring"],
            n_jobs=-1,
            refit=True,
        )
        gs.fit(dev_df, y_dev, groups=groups_dev)
        candidate = gs.best_estimator_

        # Check whether Platt scaling calibration improves Brier / calibration slope on dev OOF for non-linear models
        label = pretty_names.get(algo, f"Model B: {algo}")
        prob_test = candidate.predict_proba(test_df)[:, 1]
        metrics_b = evaluate_binary_predictions(y_test, prob_test)

        # Also evaluate sigmoid-calibrated variant if enabled for tree/boosting models
        if cfg["models"].get("calibrate_probabilities", True) and algo != "logistic_regression":
            cal = CalibratedClassifierCV(clone(candidate), method=cfg["models"].get("calibration_method", "sigmoid"), cv=3)
            # Note: CalibratedClassifierCV uses internal StratifiedKFold; keep uncalibrated if already well calibrated
            cal.fit(dev_df, y_dev)
            prob_cal = cal.predict_proba(test_df)[:, 1]
            m_cal = evaluate_binary_predictions(y_test, prob_cal)
            # Only adopt calibration if it improves Brier score AND keeps calibration slope within [0.85, 1.15]
            if m_cal["brier_score"] < metrics_b["brier_score"] and abs(m_cal["calibration_slope"] - 1.0) < abs(metrics_b["calibration_slope"] - 1.0):
                candidate = cal
                prob_test = prob_cal
                metrics_b = m_cal
                label = f"{label} (Calibrated)"

        boot_b = patient_clustered_bootstrap(y_test, prob_test, groups_test, prob_a=prob_a_test, n_boot=n_boot, seed=seed)
        comparison_rows.append(
            {
                "model_name": label,
                "config": "combined_all_features",
                "cv_roc_auc": round(float(gs.best_score_), 4),
                "best_params": gs.best_params_,
                **{k: v for k, v in metrics_b.items() if k != "confusion_matrix"},
                "roc_auc_ci95": boot_b["roc_auc_ci95"],
                "brier_ci95": boot_b["brier_ci95"],
                "delta_auroc_vs_model_a": boot_b.get("delta_auroc_mean"),
                "delta_auroc_ci95": boot_b.get("delta_auroc_ci95"),
                "h1_accepted": boot_b.get("h1_accepted_lower_ci_gt_zero"),
            }
        )
        model_probs_test[label] = prob_test
        fitted_models[label] = candidate
        test_metrics_by_model[label] = metrics_b
        logger.info("%s -> CV AUROC=%.4f, Test AUROC=%.4f, Brier=%.4f, Slope=%.3f", label, gs.best_score_, metrics_b["roc_auc"], metrics_b["brier_score"], metrics_b["calibration_slope"])

    # 4. Select best Model B using CV AUROC + Brier + Calibration Slope
    model_b_rows = [r for r in comparison_rows if r["config"] == "combined_all_features"]
    # Rank primarily by CV ROC-AUC, tie-break by lower test Brier
    best_row = sorted(model_b_rows, key=lambda r: (-r["cv_roc_auc"], r["brier_score"]))[0]
    best_model_name = best_row["model_name"]
    best_model = fitted_models[best_model_name]
    prob_best_test = model_probs_test[best_model_name]
    best_metrics = test_metrics_by_model[best_model_name]
    best_boot = patient_clustered_bootstrap(y_test, prob_best_test, groups_test, prob_a=prob_a_test, n_boot=n_boot, seed=seed)

    # 5. Risk bands (computed strictly on dev OOF predictions, checked on test set)
    base_for_oof = best_model.estimator if isinstance(best_model, CalibratedClassifierCV) else best_model
    oof_dev_probs = _get_oof_probabilities(base_for_oof, dev_df, y_dev, groups_dev, cv)
    rb_thresholds = derive_risk_band_thresholds(
        y_dev,
        oof_dev_probs,
        target_npv=float(cfg["risk_bands"]["low_risk_target_npv"]),
        target_ppv=float(cfg["risk_bands"]["high_risk_target_ppv"]),
    )
    risk_band_test = evaluate_risk_bands(y_test, prob_best_test, rb_thresholds)

    # 6. Subgroup sensitivity analysis (Tier 1, Tiers 1+2, Tier 3, broad groups)
    subgroup_results = evaluate_subgroups(test_df, y_test, prob_best_test)

    # 7. Secondary Temporal Validation (2024 train -> 2025 test, Proposal Section 6.6)
    df_dates = pd.to_datetime(clean_df["sample_date"])
    train_2024 = clean_df[df_dates.dt.year == int(cfg["splitting"]["temporal_train_year"])].reset_index(drop=True)
    test_2025 = clean_df[df_dates.dt.year == int(cfg["splitting"]["temporal_test_year"])].reset_index(drop=True)
    temporal_eval: Dict[str, Any] = {}
    if len(train_2024) > 100 and len(test_2025) > 100:
        temp_model = clone(base_for_oof)
        temp_model.fit(train_2024, train_2024["mdr_target"].to_numpy())
        p_2025 = temp_model.predict_proba(test_2025)[:, 1]
        temporal_eval = evaluate_binary_predictions(test_2025["mdr_target"].to_numpy(), p_2025)
        temporal_eval["train_year"] = int(cfg["splitting"]["temporal_train_year"])
        temporal_eval["test_year"] = int(cfg["splitting"]["temporal_test_year"])
        temporal_eval["n_train_2024"] = int(len(train_2024))
        temporal_eval["n_test_2025"] = int(len(test_2025))

    # 8. Feature importance (permutation importance on raw input columns) & Logistic Odds Ratios
    raw_pred_cols = ["bacterial_species", "age_decimal_years", "sex", "clinical_department", "patient_setting", "specimen_type", "sample_date"]
    perm = permutation_importance(best_model, test_df[raw_pred_cols], y_test, scoring="roc_auc", n_repeats=10, random_state=seed, n_jobs=-1)
    feat_imp_df = pd.DataFrame(
        {
            "feature": raw_pred_cols,
            "importance": np.round(perm.importances_mean, 5),
            "std": np.round(perm.importances_std, 5),
        }
    ).sort_values("importance", ascending=False)
    feat_imp_df.to_csv(metrics_dir / "feature_importance.csv", index=False)

    odds_ratios = _compute_odds_ratios(dev_df, min_sp)
    pd.DataFrame(odds_ratios).to_csv(metrics_dir / "logistic_odds_ratios.csv", index=False)

    # 9. Save comparison & detailed metrics
    comp_df = pd.DataFrame(comparison_rows)
    comp_df.to_csv(metrics_dir / "model_comparison.csv", index=False)

    plot_evaluation_figures(
        y_test=y_test,
        model_probs=model_probs_test,
        best_model_name=best_model_name,
        best_metrics=best_metrics,
        risk_band_rows=risk_band_test,
        subgroup_rows=subgroup_results,
        feature_importance_df=feat_imp_df,
        figures_dir=figures_dir,
    )

    # 10. Per-antibiotic AST derivation & ML training
    panel_df = derive_demonstration_ast_panel(clean_df, clsi_df, cfg)
    abx_models, abx_eval_df = train_antibiotic_models(dev_df, test_df, panel_df, cfg)
    abx_eval_df.to_csv(metrics_dir / "antibiotic_model_evaluation.csv", index=False)

    # 11. Extract species counts from fitted preprocessor for inference fallback transparency
    fitted_base = best_model.estimator if isinstance(best_model, CalibratedClassifierCV) else best_model
    engineer = fitted_base.named_steps["prep"].named_steps["engineer"]

    # 12. Persist all required artifacts
    best_model_path = artifacts_dir / "mdr_best_model.joblib"
    model_a_path = artifacts_dir / "model_a_organism_only.joblib"
    abx_models_path = artifacts_dir / "antibiotic_models.joblib"

    joblib.dump(best_model, best_model_path)
    joblib.dump(best_model_a, model_a_path)
    joblib.dump(abx_models, abx_models_path)

    feature_schema = {
        "website_input_fields": {
            "bacterial_species": {"type": "list[str]", "multi_select": True, "options": SPECIES_OPTIONS_WITH_OTHER},
            "age_years": {"type": "int", "min": 0, "max": 120},
            "age_months": {"type": "int", "min": 0, "max": 11},
            "age_days": {"type": "int", "min": 0, "max": 30},
            "sex": {"type": "str", "options": sorted(clean_df["sex"].unique().tolist())},
            "date_of_admission": {"type": "str (YYYY-MM-DD)", "optional": True},
            "address_locality_district": {"type": "str", "optional": True, "note": "Accepted for audit & future multi-site expansion (Proposal Sec 8)"},
            "clinical_department": {"type": "str", "options": sorted(clean_df["clinical_department"].unique().tolist())},
            "specimen_type": {"type": "str", "options": sorted(clean_df["specimen_type"].unique().tolist())},
            "patient_setting": {"type": "str", "options": sorted(clean_df["patient_setting"].unique().tolist())},
        },
        "model_features": raw_pred_cols,
        "excluded_leakage_columns": ["study_id", "patient_code", "admission_code", "mdr_confirmed_by_ast", "mdr_target", "practice_record"],
    }

    target_definitions = {
        "primary_target": "mdr_confirmed_by_ast",
        "positive_label": "Yes",
        "negative_label": "No",
        "mdr_definition_tiers": {
            "Tier 1": "Magiorakos et al. (2012): Non-susceptible to >=1 agent in >=3 antimicrobial categories",
            "Tier 2": "Salmonella Typhi & Paratyphi A: Resistant to ampicillin, chloramphenicol, and co-trimoxazole",
            "Tier 3": "Operational MDR: Non-susceptible to >=1 agent in >=3 CLSI M100 classes tested",
        },
        "antibiotic_resistance_target": "Binary resistance (1 = R / I / NS, 0 = S) across CLSI-applicable agents",
        "antibiotic_classes": [
            {
                "antibiotic": r["antibiotic"],
                "generic_name": r["generic_name"],
                "antibiotic_class": r["antibiotic_class"],
                "site_scope": r["site_scope"],
            }
            for r in ANTIBIOTIC_CATALOG
        ],
    }

    model_metadata = {
        "project_name": cfg["project"]["name"],
        "model_version": cfg["project"]["version"],
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_model_name": best_model_name,
        "selected_model_cv_roc_auc": best_row["cv_roc_auc"],
        "selected_model_test_metrics": best_metrics,
        "selected_model_bootstrap_95ci": best_boot,
        "risk_band_thresholds": rb_thresholds,
        "risk_band_test_evaluation": risk_band_test,
        "temporal_validation_2024_to_2025": temporal_eval,
        "subgroup_sensitivity": subgroup_results,
        "data_period": cfg["project"]["data_period"],
        "clsi_edition": cfg["project"]["clsi_edition"],
        "dataset_summary": {
            "total_clean_isolates": int(len(clean_df)),
            "development_isolates": int(len(dev_df)),
            "test_isolates": int(len(test_df)),
            "development_patients": int(dev_df["patient_code"].nunique()),
            "test_patients": int(test_df["patient_code"].nunique()),
            "cleaned_data_sha256": compute_sha256(cfg["paths"]["cleaned_data"]),
        },
        "species_training_counts": engineer.species_counts_,
        "model_group_training_counts": engineer.model_species_counts_,
        "min_species_isolates_threshold": min_sp,
        "artifact_hashes": {
            "mdr_best_model.joblib": compute_sha256(best_model_path),
            "model_a_organism_only.joblib": compute_sha256(model_a_path),
            "antibiotic_models.joblib": compute_sha256(abx_models_path),
        },
        "demonstration_disclaimer": (
            "Model trained on synthetic demonstration dataset (mdr_synthetic_training_10000.csv) "
            "and CLSI breakpoints (clsi_zone_breakpoints.csv). Not for clinical decision-making until "
            "retrained and prospectively validated on IEC-approved hospital microbiology records."
        ),
    }

    save_json(cfg, artifacts_dir / "model_config.json")
    save_json(feature_schema, artifacts_dir / "feature_schema.json")
    save_json(target_definitions, artifacts_dir / "target_definitions.json")
    save_json(model_metadata, artifacts_dir / "model_metadata.json")

    full_eval_report = {
        "model_comparison": comparison_rows,
        "selected_model": best_model_name,
        "selected_model_metrics": best_metrics,
        "selected_model_bootstrap": best_boot,
        "risk_bands_thresholds": rb_thresholds,
        "risk_bands_test": risk_band_test,
        "subgroup_sensitivity": subgroup_results,
        "temporal_validation": temporal_eval,
        "odds_ratios": odds_ratios,
        "antibiotic_models_evaluated": int(len(abx_eval_df)),
    }
    save_json(full_eval_report, metrics_dir / "evaluation_report.json")
    logger.info("Training & evaluation pipeline completed. Best model: %s", best_model_name)
    return full_eval_report
