"""Leak-free feature engineering and preprocessing transformers."""

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data.clsi_reference import get_species_fallback_group
from src.data.loader import DEPARTMENT_GROUP_MAP, SPECIMEN_GROUP_MAP


AGE_BINS = [-0.1, 0.08, 1.0, 5.0, 18.0, 45.0, 65.0, 130.0]
AGE_LABELS = [
    "Neonate (<1m)",
    "Infant (1m-1y)",
    "Child (1-5y)",
    "Adolescent (5-18y)",
    "Adult (18-45y)",
    "Middle-aged (45-65y)",
    "Elderly (65+)",
]


class ClinicalFeatureEngineer(BaseEstimator, TransformerMixin):
    """Engineer domain features and group rare species inside training folds only.

    Guarantees:
    - Fits species frequency counts ONLY on the training fold (`min_species_isolates`).
    - Maps unseen or rare species (< threshold) to Proposal Section 6.5 fallback groups.
    - Explicitly selects only pre-AST predictor columns (zero target/ID leakage).
    """

    def __init__(
        self,
        mode: str = "combined",
        min_species_isolates: int = 30,
        use_temporal_features: bool = True,
    ) -> None:
        self.mode = mode  # "organism_only" (Model A) or "combined" (Model B)
        self.min_species_isolates = min_species_isolates
        self.use_temporal_features = use_temporal_features

    def fit(self, X: pd.DataFrame, y: Optional[Any] = None) -> "ClinicalFeatureEngineer":
        df = X.copy()
        sp_counts = df["bacterial_species"].fillna("Other").value_counts().to_dict()
        self.species_counts_: Dict[str, int] = {str(k): int(v) for k, v in sp_counts.items()}
        self.supported_species_: set = {
            sp for sp, cnt in self.species_counts_.items() if cnt >= self.min_species_isolates
        }
        # Track fallback group sample counts for inference transparency
        mapped = df["bacterial_species"].fillna("Other").map(self._map_species_value)
        self.model_species_counts_: Dict[str, int] = {
            str(k): int(v) for k, v in mapped.value_counts().to_dict().items()
        }
        return self

    def _map_species_value(self, species: str) -> str:
        sp = str(species).strip() if pd.notna(species) else "Other"
        if sp in self.supported_species_:
            return sp
        fb = get_species_fallback_group(sp)
        if fb in self.supported_species_:
            return fb
        return fb

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = X.copy()
        out = pd.DataFrame(index=df.index)

        sp_series = df["bacterial_species"].fillna("Other").astype(str)
        out["species_model_group"] = sp_series.map(self._map_species_value)

        if self.mode == "organism_only":
            return out

        # Age (numeric + clinically meaningful non-monotonic age band)
        if "age_decimal_years" in df.columns and not df["age_decimal_years"].isna().all():
            age = pd.to_numeric(df["age_decimal_years"], errors="coerce")
        else:
            yr = pd.to_numeric(df.get("age_years", 0), errors="coerce").fillna(0)
            mo = pd.to_numeric(df.get("age_months", 0), errors="coerce").fillna(0)
            dy = pd.to_numeric(df.get("age_days", 0), errors="coerce").fillna(0)
            age = yr + mo / 12.0 + dy / 365.25

        out["age_decimal_years"] = age
        out["age_band"] = pd.cut(age, bins=AGE_BINS, labels=AGE_LABELS).astype(object).fillna("Adult (18-45y)")

        # Categorical predictors
        out["sex"] = df["sex"].fillna("Other").astype(str)
        out["patient_setting"] = df["patient_setting"].fillna("Outpatient (OPD)").astype(str)
        out["clinical_department"] = df["clinical_department"].fillna("Medicine").astype(str)
        out["specimen_type"] = df["specimen_type"].fillna("Other").astype(str)
        out["department_group"] = out["clinical_department"].map(DEPARTMENT_GROUP_MAP).fillna("Other")
        out["specimen_group"] = out["specimen_type"].map(SPECIMEN_GROUP_MAP).fillna("Other")

        # Interaction feature helpful for linear models (e.g. ICU + Inpatient or Respiratory + ICU)
        out["setting_dept_group"] = out["patient_setting"] + "__" + out["department_group"]

        if self.use_temporal_features:
            if "sample_date" in df.columns:
                dt = pd.to_datetime(df["sample_date"], errors="coerce")
            elif "date_of_admission" in df.columns:
                dt = pd.to_datetime(df["date_of_admission"], errors="coerce")
            else:
                dt = pd.Series(pd.NaT, index=df.index)
            month = dt.dt.month
            out["month_sin"] = np.where(month.notna(), np.sin(2.0 * np.pi * month / 12.0), 0.0)
            out["month_cos"] = np.where(month.notna(), np.cos(2.0 * np.pi * month / 12.0), 0.0)

        return out


def build_preprocessor(
    mode: str = "combined",
    scale_numeric: bool = True,
    sparse_output: bool = False,
    min_species_isolates: int = 30,
    use_temporal_features: bool = True,
) -> Pipeline:
    """Create full sklearn preprocessing Pipeline (feature engineer + ColumnTransformer)."""
    engineer = ClinicalFeatureEngineer(
        mode=mode,
        min_species_isolates=min_species_isolates,
        use_temporal_features=use_temporal_features,
    )

    if mode == "organism_only":
        cat_cols = ["species_model_group"]
        num_cols: List[str] = []
    else:
        cat_cols = [
            "species_model_group",
            "age_band",
            "sex",
            "patient_setting",
            "clinical_department",
            "specimen_type",
            "department_group",
            "specimen_group",
            "setting_dept_group",
        ]
        num_cols = ["age_decimal_years"]
        if use_temporal_features:
            num_cols.extend(["month_sin", "month_cos"])

    transformers = []
    if num_cols:
        num_steps: List[Any] = [("imputer", SimpleImputer(strategy="median"))]
        if scale_numeric:
            num_steps.append(("scaler", StandardScaler()))
        transformers.append(("num", Pipeline(num_steps), num_cols))

    cat_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "ohe",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=sparse_output,
                ),
            ),
        ]
    )
    transformers.append(("cat", cat_pipe, cat_cols))

    col_tx = ColumnTransformer(transformers=transformers, remainder="drop")
    return Pipeline([("engineer", engineer), ("columns", col_tx)])
