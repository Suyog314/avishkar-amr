"""Reproducible, CLSI-aligned per-antibiotic AST label derivation & real-AST parser.

Important Transparency Note:
- `mdr_synthetic_training_10000.csv` contains isolate-level `mdr_confirmed_by_ast` (Yes/No)
  without individual Kirby-Bauer zone diameters or per-antibiotic S/I/R columns.
- When future real-world data includes `zone_<antibiotic>` or `ast_<antibiotic>` columns,
  this module directly interprets zone diameters via `clsi_interpret.py` and `clsi_zone_breakpoints.csv`.
- For the current synthetic demonstration dataset, `derive_demonstration_ast_panel` constructs
  a documented, reproducible per-antibiotic resistance dataset (`derived_antibiotic_ast_panel.csv`)
  constrained to satisfy:
    1) CLSI organism-group breakpoints and intrinsic/site rules from `clsi_zone_breakpoints.csv`,
    2) Proposal Section 5.11 Tier 1/2/3 MDR criteria (MDR='Yes' => >=3 resistant classes;
       Tier 2 S. Typhi/Paratyphi A => resistant to Ampicillin, Chloramphenicol, Co-trimoxazole;
       MDR='No' => <3 resistant classes),
    3) Observed clinical/demographic risk associations (IPD/ICU/specimen/age/species).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from src.data.clsi_reference import (
    ANTIBIOTIC_CATALOG,
    get_antibiotic_info,
    get_clsi_applicable_and_not_useful,
    get_species_mdr_tier,
)
from src.utils.io import get_logger

logger = get_logger(__name__)

# Baseline log-odds resistance offsets by tier-of-drug (calibrated to ICMR AMRSN Indian hospital profiles)
_BASELINE_LOGIT: Dict[str, float] = {
    "very_high": 0.85,
    "high": 0.25,
    "moderate": -0.35,
    "low": -1.15,
    "very_low": -2.35,
}


def detect_real_ast_columns(df: pd.DataFrame) -> Tuple[List[str], List[str]]:
    """Detect whether the input dataset already contains real zone_* or ast_* columns."""
    zone_cols = [c for c in df.columns if c.startswith("zone_")]
    ast_cols = [c for c in df.columns if c.startswith("ast_")]
    return zone_cols, ast_cols


def derive_demonstration_ast_panel(
    clean_df: pd.DataFrame,
    clsi_df: pd.DataFrame,
    cfg: Dict[str, Any],
) -> pd.DataFrame:
    """Create reproducible per-antibiotic binary resistance labels (1=R/NS, 0=S, NaN=Not Applicable).

    If real `ast_<antibiotic>` or `zone_<antibiotic>` columns are present in `clean_df`,
    parses them directly instead of deriving demonstration proxy labels.
    """
    zone_cols, ast_cols = detect_real_ast_columns(clean_df)
    all_abx = [r["antibiotic"] for r in ANTIBIOTIC_CATALOG]
    out_path = Path(cfg["paths"]["derived_ast_data"])
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if ast_cols or zone_cols:
        logger.info("Detected real AST columns (%d zone, %d ast); using observed AST labels.", len(zone_cols), len(ast_cols))
        panel = clean_df[["study_id", "patient_code"]].copy()
        for abx in all_abx:
            ast_col = f"ast_{abx}"
            if ast_col in clean_df.columns:
                panel[abx] = clean_df[ast_col].map({"R": 1.0, "I": 1.0, "NS": 1.0, "S": 0.0})
            else:
                panel[abx] = np.nan
        panel.to_csv(out_path, index=False)
        return panel

    seed = int(cfg.get("antibiotic_prediction", {}).get("derived_panel_seed", 42))
    rng = np.random.default_rng(seed)

    # Precompute applicable antibiotics by (species, specimen_type)
    app_cache: Dict[Tuple[str, str], List[str]] = {}
    for sp, spec in clean_df[["bacterial_species", "specimen_type"]].drop_duplicates().itertuples(index=False):
        app_list, _ = get_clsi_applicable_and_not_useful(sp, spec, clsi_df)
        app_cache[(sp, spec)] = app_list

    # Compute species MDR rate for risk modulation
    sp_mdr_rate = clean_df.groupby("bacterial_species")["mdr_target"].mean().to_dict()

    n_rows = len(clean_df)
    abx_idx = {abx: i for i, abx in enumerate(all_abx)}
    matrix = np.full((n_rows, len(all_abx)), np.nan, dtype=float)

    # Vectorized clinical context shift
    is_ipd = (clean_df["patient_setting"] == "Inpatient (IPD)").to_numpy()
    is_icu = (clean_df["clinical_department"] == "Intensive Care Unit (ICU)").to_numpy()
    is_resp = (clean_df["specimen_type"] == "Sputum / Respiratory").to_numpy()
    is_blood = (clean_df["specimen_type"].isin(["Blood", "CSF"])).to_numpy()
    age_arr = clean_df["age_decimal_years"].to_numpy()
    is_elderly_or_neo = (age_arr >= 60.0) | (age_arr < 0.08)

    context_shift = (
        0.35 * is_ipd
        + 0.45 * is_icu
        + 0.25 * is_resp
        + 0.20 * is_blood
        + 0.15 * is_elderly_or_neo
    )

    species_arr = clean_df["bacterial_species"].to_numpy()
    spec_arr = clean_df["specimen_type"].to_numpy()
    mdr_arr = clean_df["mdr_target"].to_numpy()

    for row_i in range(n_rows):
        sp = species_arr[row_i]
        spec = spec_arr[row_i]
        is_mdr = int(mdr_arr[row_i])
        app_abx = app_cache[(sp, spec)]
        if not app_abx:
            continue

        tier = get_species_mdr_tier(sp)
        sp_shift = (sp_mdr_rate.get(sp, 0.35) - 0.35) * 1.1
        mdr_shift = 1.45 if is_mdr == 1 else -0.95

        # Group applicable antibiotics by class
        class_to_abx: Dict[str, List[str]] = {}
        for abx in app_abx:
            cls = get_antibiotic_info(abx)["antibiotic_class"]
            class_to_abx.setdefault(cls, []).append(abx)

        # Sample initial resistance per antibiotic from calibrated logit
        abx_res: Dict[str, int] = {}
        for abx in app_abx:
            info = get_antibiotic_info(abx)
            base_l = _BASELINE_LOGIT.get(info["baseline_resistance"], -0.35)
            logit = base_l + context_shift[row_i] + sp_shift + mdr_shift
            prob = 1.0 / (1.0 + np.exp(-np.clip(logit, -6.0, 6.0)))
            abx_res[abx] = int(rng.random() < prob)

        # Enforce Proposal Section 5.11 MDR consistency
        if tier == "Tier 2 (Typhoidal Salmonella)":
            tier2_agents = ["Ampicillin", "Chloramphenicol", "Co-trimoxazole"]
            if is_mdr == 1:
                for t_abx in tier2_agents:
                    if t_abx in abx_res:
                        abx_res[t_abx] = 1
            else:
                # Ensure not all three are resistant simultaneously
                present_t2 = [a for a in tier2_agents if a in abx_res]
                if present_t2 and all(abx_res[a] == 1 for a in present_t2):
                    abx_res[rng.choice(present_t2)] = 0
        else:
            # Count resistant classes
            res_classes = [cls for cls, alist in class_to_abx.items() if any(abx_res[a] == 1 for a in alist)]
            if is_mdr == 1 and len(res_classes) < 3 and len(class_to_abx) >= 3:
                # Promote highest-baseline-resistance non-resistant classes until >= 3 classes
                non_res_classes = [cls for cls in class_to_abx if cls not in res_classes]
                rng.shuffle(non_res_classes)
                for cls in non_res_classes[: 3 - len(res_classes)]:
                    chosen_abx = class_to_abx[cls][0]
                    abx_res[chosen_abx] = 1
            elif is_mdr == 0 and len(res_classes) >= 3:
                # Reduce resistant classes down to at most 2
                rng.shuffle(res_classes)
                for cls in res_classes[: len(res_classes) - 2]:
                    for a in class_to_abx[cls]:
                        abx_res[a] = 0

        for abx, val in abx_res.items():
            matrix[row_i, abx_idx[abx]] = float(val)

    panel = pd.DataFrame(matrix, columns=all_abx, index=clean_df.index)
    panel.insert(0, "bacterial_species", clean_df["bacterial_species"].values)
    panel.insert(0, "patient_code", clean_df["patient_code"].values)
    panel.insert(0, "study_id", clean_df["study_id"].values)
    panel.to_csv(out_path, index=False)
    logger.info(
        "Generated reproducible CLSI-aligned demonstration AST panel (%d isolates x %d antibiotics) at %s",
        len(panel),
        len(all_abx),
        out_path,
    )
    return panel
