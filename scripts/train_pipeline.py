"""End-to-end training, validation, EDA, evaluation, and artifact generation script.

Usage:
    python scripts/train_pipeline.py
    python scripts/train_pipeline.py --data-path path/to/new_hospital_data.csv
"""

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 4))

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from src.data.clsi_reference import export_reference_tables
from src.data.eda import generate_eda_report
from src.data.loader import load_raw_dataset, validate_and_clean_data
from src.models.trainer import run_training_pipeline
from src.utils.config import load_config
from src.utils.io import get_logger

logger = get_logger("train_pipeline")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AVISHKAR 2026 AMR ML Pipeline")
    parser.add_argument("--config", type=str, default=None, help="Path to config YAML")
    parser.add_argument("--data-path", type=str, default=None, help="Override raw dataset CSV path for retraining")
    args = parser.parse_args()

    cfg = load_config(args.config)
    if args.data_path:
        cfg["paths"]["raw_data"] = str(Path(args.data_path).resolve())

    logger.info("Exporting CLSI taxonomy and antibiotic class reference tables...")
    export_reference_tables(cfg)

    logger.info("Step 1/4: Loading raw dataset from %s", cfg["paths"]["raw_data"])
    raw_df = load_raw_dataset(cfg["paths"]["raw_data"])

    logger.info("Step 2/4: Validating and cleaning data...")
    clean_df, val_report = validate_and_clean_data(raw_df, cfg, raw_file_path=cfg["paths"]["raw_data"])

    logger.info("Step 3/4: Running Exploratory Data Analysis (EDA)...")
    generate_eda_report(clean_df, cfg)

    logger.info("Step 4/4: Training, tuning, evaluating, and saving ML artifacts...")
    clsi_df = pd.read_csv(cfg["paths"]["clsi_breakpoints"])
    eval_report = run_training_pipeline(clean_df, clsi_df, cfg)

    logger.info(
        "DONE! Selected model: %s | Test AUROC=%.4f | Test Brier=%.4f",
        eval_report["selected_model"],
        eval_report["selected_model_metrics"]["roc_auc"],
        eval_report["selected_model_metrics"]["brier_score"],
    )


if __name__ == "__main__":
    main()
