"""Run the full regional sales analytics pipeline end to end.

Usage (from the backend folder):
    python run_pipeline.py
"""

from __future__ import annotations

import clean_data
import generate_data
import targets as targets_stage
from build_powerbi import main as build_powerbi_main
from analyze import main as analyze_main


def run_all() -> None:
    print("=" * 64)
    print("Regional Sales Performance - end-to-end pipeline")
    print("=" * 64)
    print("\n[1/5] Generate raw dataset")
    generate_data.main()

    print("\n[2/5] Clean and validate data")
    clean_data.main()

    print("\n[3/5] Build monthly regional targets")
    targets_stage.main()

    print("\n[4/5] Build Power BI star schema and kit")
    build_powerbi_main()

    print("\n[5/5] Run EDA, figures, report, and dashboard payload")
    analyze_main()

    print("\nPipeline complete. Artifacts are in data/ and reports/.")


if __name__ == "__main__":
    run_all()
