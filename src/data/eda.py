"""Exploratory Data Analysis (EDA) and statistical association analysis per Proposal Sections 3 & 9."""

from pathlib import Path
from typing import Any, Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from src.data.clsi_reference import get_species_mdr_tier, get_species_taxonomy_group
from src.utils.io import get_logger, save_json

logger = get_logger(__name__)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    """Compute Wilson score 95% confidence interval for a binomial proportion."""
    if n == 0:
        return 0.0, 0.0, 0.0
    p = k / n
    denom = 1.0 + (z ** 2) / n
    center = (p + (z ** 2) / (2.0 * n)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + (z ** 2) / (4.0 * n)) / n)) / denom
    return float(p), float(max(0.0, center - half)), float(min(1.0, center + half))


def compute_subgroup_rates(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Compute MDR count, total isolates, proportion, and 95% Wilson CI by subgroup."""
    rows: List[Dict[str, Any]] = []
    for key, sub in df.groupby(group_col, observed=False):
        n = int(len(sub))
        k = int(sub["mdr_target"].sum())
        p, lo, hi = wilson_ci(k, n)
        rows.append(
            {
                group_col: str(key),
                "total_isolates": n,
                "mdr_count": k,
                "non_mdr_count": n - k,
                "mdr_proportion": round(p, 4),
                "mdr_percentage": round(p * 100.0, 2),
                "ci95_low_pct": round(lo * 100.0, 2),
                "ci95_high_pct": round(hi * 100.0, 2),
            }
        )
    return pd.DataFrame(rows).sort_values(["mdr_proportion", "total_isolates"], ascending=[False, False])


def run_association_tests(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Run Chi-square / Fisher's exact tests for H3 association hypotheses."""
    categorical_vars = [
        "sex",
        "patient_setting",
        "clinical_department",
        "department_group",
        "specimen_type",
        "specimen_group",
        "bacterial_species",
        "species_group_broad",
        "mdr_tier",
        "age_band",
    ]
    results: List[Dict[str, Any]] = []
    for var in categorical_vars:
        if var not in df.columns:
            continue
        ct = pd.crosstab(df[var], df["mdr_target"])
        if ct.shape[0] < 2 or ct.shape[1] < 2:
            continue
        if ct.shape == (2, 2) and (ct.values < 5).any():
            stat, p_val = stats.fisher_exact(ct.values)
            test_name = "Fisher's exact"
            dof = 1
        else:
            chi2, p_val, dof, expected = stats.chi2_contingency(ct.values)
            stat = chi2
            test_name = "Chi-square"
        # Cramér's V effect size
        n = ct.values.sum()
        min_dim = min(ct.shape) - 1
        cramers_v = float(np.sqrt(stat / (n * min_dim))) if (test_name == "Chi-square" and min_dim > 0) else None
        results.append(
            {
                "variable": var,
                "test": test_name,
                "statistic": round(float(stat), 4),
                "dof": int(dof),
                "p_value": float(p_val),
                "significant_p_lt_0_05": bool(p_val < 0.05),
                "cramers_v": round(cramers_v, 4) if cramers_v is not None else None,
            }
        )

    # Mann-Whitney U for continuous age
    mdr_age = df.loc[df["mdr_target"] == 1, "age_decimal_years"]
    non_mdr_age = df.loc[df["mdr_target"] == 0, "age_decimal_years"]
    u_stat, p_age = stats.mannwhitneyu(mdr_age, non_mdr_age, alternative="two-sided")
    results.append(
        {
            "variable": "age_decimal_years",
            "test": "Mann-Whitney U",
            "statistic": round(float(u_stat), 2),
            "dof": None,
            "p_value": float(p_age),
            "significant_p_lt_0_05": bool(p_age < 0.05),
            "cramers_v": None,
            "mdr_median_age": round(float(mdr_age.median()), 2),
            "non_mdr_median_age": round(float(non_mdr_age.median()), 2),
        }
    )
    return results


def generate_eda_report(df: pd.DataFrame, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Generate comprehensive EDA tables, statistical tests, and publication-grade figures."""
    eda_df = df.copy()
    eda_df["species_group_broad"] = eda_df["bacterial_species"].map(get_species_taxonomy_group)
    eda_df["mdr_tier"] = eda_df["bacterial_species"].map(get_species_mdr_tier)
    bins = [-0.1, 0.08, 1.0, 5.0, 18.0, 45.0, 65.0, 125.0]
    labels = ["Neonate (<1m)", "Infant (1m-1y)", "Child (1-5y)", "Adolescent (5-18y)", "Adult (18-45y)", "Middle-aged (45-65y)", "Elderly (65+)"]
    eda_df["age_band"] = pd.cut(eda_df["age_decimal_years"], bins=bins, labels=labels)
    eda_df["year_month"] = pd.to_datetime(eda_df["sample_date"]).dt.to_period("M").astype(str)

    metrics_dir = Path(cfg["paths"]["metrics_dir"])
    figs_dir = Path(cfg["paths"]["figures_dir"])
    metrics_dir.mkdir(parents=True, exist_ok=True)
    figs_dir.mkdir(parents=True, exist_ok=True)

    # Overall Wilson CI
    n_total = int(len(eda_df))
    k_total = int(eda_df["mdr_target"].sum())
    p_all, lo_all, hi_all = wilson_ci(k_total, n_total)

    # Subgroup tables
    by_species = compute_subgroup_rates(eda_df, "bacterial_species")
    by_species["species_group_broad"] = by_species["bacterial_species"].map(get_species_taxonomy_group)
    by_species["mdr_tier"] = by_species["bacterial_species"].map(get_species_mdr_tier)
    by_tier = compute_subgroup_rates(eda_df, "mdr_tier")
    by_group = compute_subgroup_rates(eda_df, "species_group_broad")
    by_dept = compute_subgroup_rates(eda_df, "clinical_department")
    by_spec = compute_subgroup_rates(eda_df, "specimen_type")
    by_setting = compute_subgroup_rates(eda_df, "patient_setting")
    by_age = compute_subgroup_rates(eda_df, "age_band")
    by_sex = compute_subgroup_rates(eda_df, "sex")

    by_species.to_csv(metrics_dir / "eda_mdr_by_species.csv", index=False)
    by_dept.to_csv(metrics_dir / "eda_mdr_by_department.csv", index=False)
    by_spec.to_csv(metrics_dir / "eda_mdr_by_specimen.csv", index=False)
    by_tier.to_csv(metrics_dir / "eda_mdr_by_tier.csv", index=False)

    # Association tests
    assoc_results = run_association_tests(eda_df)
    pd.DataFrame(assoc_results).to_csv(metrics_dir / "eda_association_tests.csv", index=False)

    # Plots
    sns.set_theme(style="whitegrid", context="notebook")

    # 1. Top & all species MDR rate with 95% Wilson CI
    fig, ax = plt.subplots(figsize=(10, 10))
    sp_sorted = by_species.sort_values("mdr_percentage", ascending=True)
    y_pos = np.arange(len(sp_sorted))
    xerr_low = sp_sorted["mdr_percentage"] - sp_sorted["ci95_low_pct"]
    xerr_high = sp_sorted["ci95_high_pct"] - sp_sorted["mdr_percentage"]
    colors = ["#d95f02" if n < 30 else "#1b9e77" for n in sp_sorted["total_isolates"]]
    ax.barh(y_pos, sp_sorted["mdr_percentage"], xerr=[xerr_low, xerr_high], color=colors, alpha=0.85, capsize=2)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([f"{r['bacterial_species']} (n={r['total_isolates']})" for _, r in sp_sorted.iterrows()], fontsize=8)
    ax.set_xlabel("MDR Percentage (%) with 95% Wilson CI")
    ax.set_title("MDR Prevalence by Bacterial Species (Orange: n < 30 fallback threshold)")
    ax.axvline(p_all * 100.0, color="#333333", linestyle="--", linewidth=1, label=f"Overall ({p_all*100:.1f}%)")
    ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(figs_dir / "eda_mdr_by_species.png", dpi=200)
    plt.close(fig)

    # 2. Department, Specimen, Setting, and Age Band 2x2 overview
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    dept_s = by_dept.sort_values("mdr_percentage", ascending=True)
    axes[0, 0].barh(dept_s["clinical_department"], dept_s["mdr_percentage"], color="#2b8cbe")
    axes[0, 0].set_title("MDR % by Clinical Department")
    axes[0, 0].set_xlabel("MDR Percentage (%)")

    spec_s = by_spec.sort_values("mdr_percentage", ascending=True)
    axes[0, 1].barh(spec_s["specimen_type"], spec_s["mdr_percentage"], color="#756bb1")
    axes[0, 1].set_title("MDR % by Specimen Type")
    axes[0, 1].set_xlabel("MDR Percentage (%)")

    age_order = labels
    by_age_ord = by_age.set_index("age_band").loc[age_order].reset_index()
    axes[1, 0].bar(range(len(by_age_ord)), by_age_ord["mdr_percentage"], color="#e6550d")
    axes[1, 0].set_xticks(range(len(by_age_ord)))
    axes[1, 0].set_xticklabels(by_age_ord["age_band"], rotation=25, ha="right", fontsize=8)
    axes[1, 0].set_title("MDR % by Age Group (J/U-shaped neonatal & elderly risk)")
    axes[1, 0].set_ylabel("MDR Percentage (%)")

    axes[1, 1].bar(by_setting["patient_setting"], by_setting["mdr_percentage"], color=["#de2d26", "#3182bd"], width=0.5)
    axes[1, 1].set_title("MDR % by Patient Setting (IPD vs OPD)")
    axes[1, 1].set_ylabel("MDR Percentage (%)")
    for idx, row in enumerate(by_setting.itertuples()):
        axes[1, 1].text(idx, row.mdr_percentage + 1.0, f"{row.mdr_percentage:.1f}%\n(n={row.total_isolates})", ha="center", fontsize=9)

    plt.tight_layout()
    fig.savefig(figs_dir / "eda_clinical_demographics_overview.png", dpi=200)
    plt.close(fig)

    # 3. Monthly MDR trend (2024-2025)
    monthly = (
        eda_df.groupby("year_month")["mdr_target"]
        .agg(["count", "mean"])
        .reset_index()
        .sort_values("year_month")
    )
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.plot(monthly["year_month"], monthly["mean"] * 100.0, marker="o", color="#1f78b4", linewidth=2)
    ax.axhline(p_all * 100.0, color="#555555", linestyle="--", linewidth=1, label=f"Overall Mean ({p_all*100:.1f}%)")
    ax.set_xticks(range(len(monthly)))
    ax.set_xticklabels(monthly["year_month"], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("MDR Percentage (%)")
    ax.set_title("Monthly MDR Prevalence Trend (Jan 2024 – Dec 2025)")
    ax.set_ylim(0, 65)
    ax.legend()
    plt.tight_layout()
    fig.savefig(figs_dir / "eda_monthly_mdr_trend.png", dpi=200)
    plt.close(fig)

    summary = {
        "overall": {
            "total_isolates": n_total,
            "mdr_count": k_total,
            "mdr_percentage": round(p_all * 100.0, 2),
            "ci95_low_pct": round(lo_all * 100.0, 2),
            "ci95_high_pct": round(hi_all * 100.0, 2),
        },
        "age_summary": {
            "mean": round(float(eda_df["age_decimal_years"].mean()), 2),
            "std": round(float(eda_df["age_decimal_years"].std()), 2),
            "median": round(float(eda_df["age_decimal_years"].median()), 2),
            "iqr_q25": round(float(eda_df["age_decimal_years"].quantile(0.25)), 2),
            "iqr_q75": round(float(eda_df["age_decimal_years"].quantile(0.75)), 2),
        },
        "species_below_30_isolates": by_species[by_species["total_isolates"] < 30][
            ["bacterial_species", "total_isolates", "mdr_percentage"]
        ].to_dict(orient="records"),
        "by_tier": by_tier.to_dict(orient="records"),
        "by_broad_group": by_group.to_dict(orient="records"),
        "by_setting": by_setting.to_dict(orient="records"),
        "by_sex": by_sex.to_dict(orient="records"),
        "association_tests": assoc_results,
    }
    save_json(summary, metrics_dir / "eda_summary.json")
    logger.info("Generated EDA summary, CSV tables, and 3 figures in %s", cfg["paths"]["reports_dir"])
    return summary
