"""Model evaluation metrics, calibration, paired bootstrap tests, risk bands, and plots."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.special import logit as scipy_logit
from sklearn.calibration import calibration_curve
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    precision_recall_curve,
)

from src.data.clsi_reference import get_species_mdr_tier, get_species_taxonomy_group
from src.data.eda import wilson_ci


def compute_calibration_slope_intercept(y_true: np.ndarray, y_prob: np.ndarray) -> Tuple[float, float]:
    """Compute logistic calibration intercept and slope (Van Calster et al.)."""
    p_clip = np.clip(y_prob, 1e-6, 1.0 - 1e-6)
    lp = scipy_logit(p_clip).reshape(-1, 1)
    lr = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000)
    lr.fit(lp, y_true)
    return float(lr.intercept_[0]), float(lr.coef_[0][0])


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error (ECE) over uniform probability bins."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for lo, hi in zip(bins[:-1], bins[1:]):
        mask = (y_prob >= lo) & (y_prob <= hi if hi == 1.0 else y_prob < hi)
        if mask.sum() > 0:
            ece += (mask.sum() / n) * abs(float(y_true[mask].mean()) - float(y_prob[mask].mean()))
    return float(ece)


def evaluate_binary_predictions(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50,
) -> Dict[str, Any]:
    """Compute full suite of discrimination, classification, and calibration metrics."""
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    npv = float(tn / (tn + fn)) if (tn + fn) > 0 else 0.0
    cal_int, cal_slope = compute_calibration_slope_intercept(y_true, y_prob)

    return {
        "n_samples": int(len(y_true)),
        "n_positive": int(y_true.sum()),
        "prevalence": round(float(y_true.mean()), 4),
        "threshold": float(threshold),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_ppv": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall_sensitivity": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(specificity, 4),
        "npv": round(npv, 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "calibration_intercept": round(cal_int, 4),
        "calibration_slope": round(cal_slope, 4),
        "ece_10_bins": round(compute_ece(y_true, y_prob, n_bins=10), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def patient_clustered_bootstrap(
    y_true: np.ndarray,
    prob_b: np.ndarray,
    groups: np.ndarray,
    prob_a: Optional[np.ndarray] = None,
    n_boot: int = 1000,
    seed: int = 42,
) -> Dict[str, Any]:
    """Compute patient-clustered 95% bootstrap CIs for AUROC, Brier, and Delta-AUROC (H1)."""
    rng = np.random.default_rng(seed)
    df_boot = pd.DataFrame({"y": y_true, "pb": prob_b, "group": groups})
    if prob_a is not None:
        df_boot["pa"] = prob_a

    # Index rows by patient group for fast cluster resampling
    grouped_indices = [idx.to_numpy() for _, idx in df_boot.groupby("group").groups.items()]
    n_groups = len(grouped_indices)

    aucs_b, briers_b, deltas = [], [], []
    for _ in range(n_boot):
        chosen = rng.integers(0, n_groups, size=n_groups)
        idx = np.concatenate([grouped_indices[c] for c in chosen])
        yb = y_true[idx]
        if yb.min() == yb.max():
            continue
        p_b_samp = prob_b[idx]
        auc_b = roc_auc_score(yb, p_b_samp)
        aucs_b.append(auc_b)
        briers_b.append(brier_score_loss(yb, p_b_samp))
        if prob_a is not None:
            auc_a = roc_auc_score(yb, prob_a[idx])
            deltas.append(auc_b - auc_a)

    res: Dict[str, Any] = {
        "bootstrap_iterations_valid": len(aucs_b),
        "roc_auc_ci95": [round(float(np.percentile(aucs_b, 2.5)), 4), round(float(np.percentile(aucs_b, 97.5)), 4)],
        "brier_ci95": [round(float(np.percentile(briers_b, 2.5)), 4), round(float(np.percentile(briers_b, 97.5)), 4)],
    }
    if prob_a is not None and deltas:
        lo, hi = float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5))
        res["delta_auroc_mean"] = round(float(np.mean(deltas)), 4)
        res["delta_auroc_ci95"] = [round(lo, 4), round(hi, 4)]
        res["h1_accepted_lower_ci_gt_zero"] = bool(lo > 0.0)
    return res


def derive_risk_band_thresholds(
    y_dev: np.ndarray,
    prob_dev: np.ndarray,
    target_npv: float = 0.90,
    target_ppv: float = 0.70,
) -> Dict[str, float]:
    """Derive exploratory low/intermediate/high risk cutoffs on development predictions only (Proposal 6.8)."""
    grid = np.linspace(0.05, 0.95, 181)

    low_cut = 0.25
    for t in grid:
        mask = prob_dev < t
        if mask.sum() >= 50:
            npv = float((y_dev[mask] == 0).mean())
            if npv >= target_npv:
                low_cut = float(t)

    high_cut = 0.60
    for t in reversed(grid):
        mask = prob_dev >= t
        if mask.sum() >= 50:
            ppv = float((y_dev[mask] == 1).mean())
            if ppv >= target_ppv:
                high_cut = float(t)

    if low_cut >= high_cut:
        low_cut = round(float(np.quantile(prob_dev, 0.33)), 3)
        high_cut = round(float(np.quantile(prob_dev, 0.67)), 3)

    return {
        "low_risk_max_prob": round(low_cut, 3),
        "high_risk_min_prob": round(high_cut, 3),
        "target_npv": target_npv,
        "target_ppv": target_ppv,
    }


def evaluate_risk_bands(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    thresholds: Dict[str, float],
) -> List[Dict[str, Any]]:
    """Evaluate observed MDR rate and 95% Wilson CI across exploratory risk bands."""
    low_c = thresholds["low_risk_max_prob"]
    high_c = thresholds["high_risk_min_prob"]
    bands = np.where(
        y_prob < low_c,
        "Lower estimated risk",
        np.where(y_prob >= high_c, "Higher estimated risk", "Intermediate"),
    )
    out: List[Dict[str, Any]] = []
    for label in ["Lower estimated risk", "Intermediate", "Higher estimated risk"]:
        mask = bands == label
        n = int(mask.sum())
        k = int(y_true[mask].sum()) if n > 0 else 0
        p, lo, hi = wilson_ci(k, n)
        out.append(
            {
                "risk_band": label,
                "n_isolates": n,
                "mdr_count": k,
                "observed_mdr_pct": round(p * 100.0, 2),
                "ci95_low_pct": round(lo * 100.0, 2),
                "ci95_high_pct": round(hi * 100.0, 2),
            }
        )
    return out


def evaluate_subgroups(
    test_df: pd.DataFrame,
    y_true: np.ndarray,
    y_prob: np.ndarray,
) -> Dict[str, List[Dict[str, Any]]]:
    """Proposal Section 6.5 sensitivity analyses by MDR Tier and broad organism group."""
    sub_df = pd.DataFrame(
        {
            "y": y_true,
            "p": y_prob,
            "mdr_tier": test_df["bacterial_species"].map(get_species_mdr_tier).values,
            "broad_group": test_df["bacterial_species"].map(get_species_taxonomy_group).values,
        }
    )

    def _summarize(frame: pd.DataFrame, name: str) -> Dict[str, Any]:
        n = int(len(frame))
        k = int(frame["y"].sum())
        auc = round(float(roc_auc_score(frame["y"], frame["p"])), 4) if (k > 0 and k < n) else None
        brier = round(float(brier_score_loss(frame["y"], frame["p"])), 4)
        return {"subgroup": name, "n_isolates": n, "mdr_count": k, "non_mdr_count": n - k, "roc_auc": auc, "brier_score": brier}

    tier_rows = [
        _summarize(sub_df[sub_df["mdr_tier"] == "Tier 1 (Magiorakos)"], "Tier 1 only"),
        _summarize(sub_df[sub_df["mdr_tier"].isin(["Tier 1 (Magiorakos)", "Tier 2 (Typhoidal Salmonella)"])], "Tiers 1 + 2"),
        _summarize(sub_df[sub_df["mdr_tier"] == "Tier 3 (Operational MDR)"], "Tier 3 only (Operational MDR)"),
    ]

    group_rows = [
        _summarize(grp_df, grp_name)
        for grp_name, grp_df in sub_df.groupby("broad_group")
    ]
    return {"by_tier": tier_rows, "by_broad_group": group_rows}


def plot_evaluation_figures(
    y_test: np.ndarray,
    model_probs: Dict[str, np.ndarray],
    best_model_name: str,
    best_metrics: Dict[str, Any],
    risk_band_rows: List[Dict[str, Any]],
    subgroup_rows: Dict[str, List[Dict[str, Any]]],
    feature_importance_df: pd.DataFrame,
    figures_dir: Path,
) -> None:
    """Generate and save all model comparison, calibration, CM, risk-band, and importance plots."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")

    # 1. ROC & PR Curves
    fig, (ax_roc, ax_pr) = plt.subplots(1, 2, figsize=(13, 5.5))
    for name, probs in model_probs.items():
        fpr, tpr, _ = roc_curve(y_test, probs)
        auc = roc_auc_score(y_test, probs)
        ls = "--" if "Organism-Only" in name else "-"
        lw = 2.5 if name == best_model_name else 1.6
        ax_roc.plot(fpr, tpr, linestyle=ls, linewidth=lw, label=f"{name} (AUROC={auc:.3f})")

        prec, rec, _ = precision_recall_curve(y_test, probs)
        ap = average_precision_score(y_test, probs)
        ax_pr.plot(rec, prec, linestyle=ls, linewidth=lw, label=f"{name} (PR-AUC={ap:.3f})")

    ax_roc.plot([0, 1], [0, 1], "k:", linewidth=1)
    ax_roc.set_xlabel("False Positive Rate (1 - Specificity)")
    ax_roc.set_ylabel("True Positive Rate (Sensitivity)")
    ax_roc.set_title("ROC Curves — Held-Out Patient-Grouped Test Set")
    ax_roc.legend(loc="lower right", fontsize=8)

    ax_pr.axhline(y_test.mean(), color="gray", linestyle=":", label=f"Baseline ({y_test.mean():.3f})")
    ax_pr.set_xlabel("Recall (Sensitivity)")
    ax_pr.set_ylabel("Precision (PPV)")
    ax_pr.set_title("Precision-Recall Curves — Held-Out Test Set")
    ax_pr.legend(loc="lower left", fontsize=8)
    plt.tight_layout()
    fig.savefig(figures_dir / "model_comparison_roc_pr.png", dpi=200)
    plt.close(fig)

    # 2. Calibration Curves
    fig, ax = plt.subplots(figsize=(7, 6))
    for name, probs in model_probs.items():
        frac_pos, mean_pred = calibration_curve(y_test, probs, n_bins=10, strategy="quantile")
        brier = brier_score_loss(y_test, probs)
        ls = "--" if "Organism-Only" in name else "-"
        lw = 2.5 if name == best_model_name else 1.5
        ax.plot(mean_pred, frac_pos, marker="o", linestyle=ls, linewidth=lw, label=f"{name} (Brier={brier:.3f})")
    ax.plot([0, 1], [0, 1], "k:", label="Perfect calibration")
    ax.set_xlabel("Predicted MDR Probability")
    ax.set_ylabel("Observed MDR Proportion")
    ax.set_title("Calibration Curves (10 Quantile Bins)")
    ax.legend(loc="upper left", fontsize=8)
    plt.tight_layout()
    fig.savefig(figures_dir / "calibration_curves.png", dpi=200)
    plt.close(fig)

    # 3. Confusion Matrix for Best Model
    cm = best_metrics["confusion_matrix"]
    cm_arr = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    sns.heatmap(
        cm_arr,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=["Predicted Non-MDR", "Predicted MDR"],
        yticklabels=["Actual Non-MDR", "Actual MDR"],
        ax=ax,
    )
    ax.set_title(f"Confusion Matrix — {best_model_name} (threshold=0.50)")
    plt.tight_layout()
    fig.savefig(figures_dir / "confusion_matrix_best_model.png", dpi=200)
    plt.close(fig)

    # 4. Top Feature Importances
    if not feature_importance_df.empty:
        top_imp = feature_importance_df.head(18).sort_values("importance", ascending=True)
        fig, ax = plt.subplots(figsize=(9, 6))
        ax.barh(top_imp["feature"], top_imp["importance"], color="#2b8cbe")
        ax.set_xlabel("Permutation Importance (Drop in AUROC)")
        ax.set_title(f"Top Predictor Importances — {best_model_name}")
        plt.tight_layout()
        fig.savefig(figures_dir / "feature_importance_best_model.png", dpi=200)
        plt.close(fig)

    # 5. Risk Bands & Tier Sensitivity
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    rb_df = pd.DataFrame(risk_band_rows)
    yerr_lo = rb_df["observed_mdr_pct"] - rb_df["ci95_low_pct"]
    yerr_hi = rb_df["ci95_high_pct"] - rb_df["observed_mdr_pct"]
    ax1.bar(rb_df["risk_band"], rb_df["observed_mdr_pct"], yerr=[yerr_lo, yerr_hi], color=["#2ca25f", "#feb24c", "#de2d26"], capsize=4)
    ax1.set_ylabel("Observed MDR % (95% Wilson CI)")
    ax1.set_title("Exploratory Risk Bands on Test Set")
    for idx, r in rb_df.iterrows():
        ax1.text(idx, r["observed_mdr_pct"] + yerr_hi.iloc[idx] + 1.5, f"{r['observed_mdr_pct']:.1f}%\n(n={r['n_isolates']})", ha="center", fontsize=8)
    ax1.set_ylim(0, 100)

    tier_df = pd.DataFrame(subgroup_rows["by_tier"])
    ax2.bar(tier_df["subgroup"], tier_df["roc_auc"], color="#3182bd", width=0.5)
    ax2.set_ylabel("AUROC")
    ax2.set_title("Sensitivity Analysis by MDR Tier (Proposal 6.5)")
    ax2.set_ylim(0.5, 0.9)
    for idx, r in tier_df.iterrows():
        ax2.text(idx, r["roc_auc"] + 0.01, f"{r['roc_auc']:.3f}\n(n={r['n_isolates']})", ha="center", fontsize=8)
    plt.tight_layout()
    fig.savefig(figures_dir / "risk_bands_and_tier_sensitivity.png", dpi=200)
    plt.close(fig)
