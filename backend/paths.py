"""Shared project paths for the regional sales analytics pipeline."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
POWERBI_DIR = DATA_DIR / "powerbi"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

RAW_SALES = RAW_DIR / "regional_sales_raw.csv"
CLEANED_SALES = PROCESSED_DIR / "regional_sales_cleaned.csv"
TARGETS_FILE = PROCESSED_DIR / "sales_targets.csv"
QUALITY_FILE = REPORTS_DIR / "data_quality_report.json"
OVERVIEW_FILE = REPORTS_DIR / "dashboard_data.json"
REPORT_FILE = REPORTS_DIR / "eda_report.md"
POWERBI_ZIP = REPORTS_DIR / "regional_sales_powerbi_kit.zip"


def ensure_dirs() -> None:
    for folder in (RAW_DIR, PROCESSED_DIR, POWERBI_DIR, REPORTS_DIR, FIGURES_DIR):
        folder.mkdir(parents=True, exist_ok=True)
