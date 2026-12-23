"""Create monthly revenue targets by region for the planning comparison.

Targets are top-down annual plans: each region-year gets an attainment factor,
then the annual target is split across months with the seasonal pattern and a
small deterministic planning variance.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from generate_data import END_YEAR, MONTH_SEASONALITY, SEED, START_YEAR
from paths import CLEANED_SALES, TARGETS_FILE, ensure_dirs

# Attainment = actual revenue / target. Values below 1.0 mean the region missed plan.
TARGET_ATTAINMENT: dict[int, dict[str, float]] = {
    2023: {"West": 1.02, "Southeast": 1.03, "Northeast": 0.98, "Midwest": 1.01, "Southwest": 0.96},
    2024: {"West": 1.03, "Southeast": 1.05, "Northeast": 0.99, "Midwest": 1.00, "Southwest": 0.95},
    2025: {"West": 1.05, "Southeast": 1.06, "Northeast": 1.00, "Midwest": 0.98, "Southwest": 0.93},
    2026: {"West": 1.02, "Southeast": 1.08, "Northeast": 1.01, "Midwest": 0.97, "Southwest": 0.90},
}


def build_targets(clean: pd.DataFrame, seed: int = SEED + 303) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    actual = clean.groupby(["region", "year"])["revenue"].sum()
    regions = sorted(clean["region"].unique())
    rows: list[dict[str, object]] = []

    for region in regions:
        for year in range(START_YEAR, END_YEAR + 1):
            region_actual = float(actual.get((region, year), 0.0))
            factor = TARGET_ATTAINMENT[year][region]
            annual_target = round(region_actual / factor, 2)

            seasonal = np.array([MONTH_SEASONALITY[m] for m in range(1, 13)], dtype=float)
            noise = rng.lognormal(mean=0.0, sigma=0.055, size=12)
            weights = seasonal * noise
            weights = weights / weights.sum()
            monthly = np.round(annual_target * weights, 2)

            # Put the rounding remainder on the largest month.
            diff = round(annual_target - monthly.sum(), 2)
            monthly[int(np.argmax(monthly))] += diff

            for month in range(1, 13):
                rows.append(
                    {
                        "month_start": f"{year}-{month:02d}-01",
                        "period": f"{year}-{month:02d}",
                        "year": year,
                        "month": month,
                        "region": region,
                        "target_revenue": float(monthly[month - 1]),
                    }
                )

    targets = pd.DataFrame(rows).sort_values(["year", "month", "region"]).reset_index(drop=True)
    return targets


def main() -> None:
    ensure_dirs()
    clean = pd.read_csv(
        CLEANED_SALES,
        parse_dates=["order_date", "ship_date"],
    )
    targets = build_targets(clean)
    targets.to_csv(TARGETS_FILE, index=False)
    print(f"Targets written: {TARGETS_FILE} ({len(targets):,} region-month rows)")
    print(f"  total target: ${targets['target_revenue'].sum():,.2f}")


if __name__ == "__main__":
    main()
