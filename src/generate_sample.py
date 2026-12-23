"""Generate a reproducible SYNTHETIC sales export for Phase 1.

The output is synthetic test data, not real company data. Every row carries
data_source = SYNTHETIC, and a metadata JSON file labels the dataset as
synthetic. Existing raw files are never modified: the script refuses to
overwrite an output file unless --force is given.

Usage:
    python src/generate_sample.py
    python src/generate_sample.py --force
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config.yaml"

# product_id, product_name, category, sub_category, unit_price, unit_cost
PRODUCTS: list[tuple[str, str, str, str, float, float]] = [
    ("EL-101", "Wireless Noise-Cancelling Headphones", "Electronics", "Audio", 189.00, 118.00),
    ("EL-102", "Bluetooth Speaker", "Electronics", "Audio", 79.00, 46.00),
    ("EL-103", "4K Monitor 27 inch", "Electronics", "Computing", 329.00, 236.00),
    ("EL-104", "USB-C Docking Station", "Electronics", "Computing", 149.00, 101.00),
    ("EL-105", "Smartphone 128GB", "Electronics", "Mobile", 699.00, 540.00),
    ("EL-106", "Tablet 10 inch", "Electronics", "Mobile", 379.00, 282.00),
    ("EL-107", "Portable Power Bank", "Electronics", "Mobile", 49.00, 29.00),
    ("EL-108", "Smart Thermostat", "Electronics", "Smart Home", 129.00, 82.00),
    ("EL-109", "Indoor Security Camera", "Electronics", "Smart Home", 89.00, 53.00),
    ("EL-110", "Wireless Keyboard and Mouse", "Electronics", "Computing", 59.00, 35.00),
    ("FN-201", "Ergonomic Office Chair", "Furniture", "Seating", 349.00, 232.00),
    ("FN-202", "Guest Chair", "Furniture", "Seating", 149.00, 96.00),
    ("FN-203", "Standing Desk", "Furniture", "Desks", 499.00, 332.00),
    ("FN-204", "Executive Desk", "Furniture", "Desks", 899.00, 614.00),
    ("FN-205", "Bookcase", "Furniture", "Storage", 219.00, 140.00),
    ("FN-206", "Filing Cabinet", "Furniture", "Storage", 179.00, 117.00),
    ("FN-207", "Coffee Table", "Furniture", "Tables", 259.00, 168.00),
    ("OS-301", "Copy Paper 5-Ream Case", "Office Supplies", "Paper", 34.00, 20.50),
    ("OS-302", "Grid Notebook Set", "Office Supplies", "Paper", 18.50, 9.80),
    ("OS-303", "Gel Pen Pack", "Office Supplies", "Writing", 12.00, 6.20),
    ("OS-304", "Highlighter Set", "Office Supplies", "Writing", 9.50, 4.80),
    ("OS-305", "Document Folder Pack", "Office Supplies", "Filing", 14.00, 7.60),
    ("OS-306", "Desk Organizer", "Office Supplies", "Filing", 27.50, 15.90),
    ("AP-401", "Fleece Jacket", "Apparel", "Outerwear", 64.00, 36.00),
    ("AP-402", "Rain Shell", "Apparel", "Outerwear", 89.00, 52.00),
    ("AP-403", "Polo Shirt", "Apparel", "Tops", 32.00, 17.00),
    ("AP-404", "Pullover Hoodie", "Apparel", "Tops", 54.00, 30.00),
    ("AP-405", "Running Shoes", "Apparel", "Footwear", 98.00, 58.00),
    ("AP-406", "Logo Cap", "Apparel", "Headwear", 22.00, 11.50),
    ("AC-501", "Laptop Backpack", "Accessories", "Bags", 74.00, 37.00),
    ("AC-502", "Canvas Tote Bag", "Accessories", "Bags", 24.00, 11.80),
    ("AC-503", "USB-C Hub", "Accessories", "Tech Accessories", 45.00, 24.00),
    ("AC-504", "Wireless Mouse", "Accessories", "Tech Accessories", 29.00, 15.50),
    ("AC-505", "Phone Case", "Accessories", "Tech Accessories", 19.00, 8.20),
]

PRODUCT_COST = {p[0]: p[5] for p in PRODUCTS}
PRODUCT_CATEGORY = {p[0]: p[2] for p in PRODUCTS}

REGION_CITIES: dict[str, list[tuple[str, str]]] = {
    "West": [
        ("California", "Los Angeles"),
        ("California", "San Francisco"),
        ("California", "San Diego"),
        ("Washington", "Seattle"),
        ("Oregon", "Portland"),
        ("Nevada", "Las Vegas"),
        ("Arizona", "Phoenix"),
    ],
    "Midwest": [
        ("Illinois", "Chicago"),
        ("Ohio", "Columbus"),
        ("Michigan", "Detroit"),
        ("Minnesota", "Minneapolis"),
        ("Missouri", "Kansas City"),
        ("Indiana", "Indianapolis"),
    ],
    "Northeast": [
        ("New York", "New York"),
        ("Massachusetts", "Boston"),
        ("Pennsylvania", "Philadelphia"),
        ("New Jersey", "Newark"),
        ("Connecticut", "Hartford"),
    ],
    "Southeast": [
        ("Florida", "Miami"),
        ("Florida", "Orlando"),
        ("Florida", "Tampa"),
        ("Georgia", "Atlanta"),
        ("North Carolina", "Charlotte"),
        ("Tennessee", "Nashville"),
        ("South Carolina", "Charleston"),
    ],
    "Southwest": [
        ("Texas", "Houston"),
        ("Texas", "Dallas"),
        ("Texas", "Austin"),
        ("Oklahoma", "Oklahoma City"),
        ("New Mexico", "Albuquerque"),
    ],
}

REGION_WEIGHTS = {
    "West": 0.26,
    "Southeast": 0.22,
    "Northeast": 0.21,
    "Midwest": 0.18,
    "Southwest": 0.13,
}

CATEGORY_WEIGHTS = {
    "Electronics": 0.27,
    "Furniture": 0.17,
    "Office Supplies": 0.23,
    "Apparel": 0.13,
    "Accessories": 0.20,
}

# Small regional preferences so category mix differs by region.
CATEGORY_AFFINITY: dict[str, dict[str, float]] = {
    "West": {"Electronics": 1.30, "Accessories": 1.15, "Office Supplies": 0.90, "Furniture": 0.90, "Apparel": 0.85},
    "Midwest": {"Furniture": 1.20, "Office Supplies": 1.20, "Apparel": 0.90, "Accessories": 0.90, "Electronics": 0.85},
    "Northeast": {"Office Supplies": 1.25, "Electronics": 1.10, "Apparel": 1.05, "Accessories": 1.00, "Furniture": 0.80},
    "Southeast": {"Furniture": 1.35, "Office Supplies": 1.10, "Apparel": 0.95, "Accessories": 0.90, "Electronics": 0.85},
    "Southwest": {"Apparel": 1.25, "Accessories": 1.25, "Furniture": 1.00, "Office Supplies": 0.95, "Electronics": 0.85},
}

SEGMENTS = ["Consumer", "Corporate", "Small Business", "Government"]
SEGMENT_WEIGHTS = [0.45, 0.25, 0.20, 0.10]

REPS: list[tuple[str, str, str]] = [
    ("REP-001", "Maya Chen", "West"),
    ("REP-002", "Daniel Ortiz", "West"),
    ("REP-003", "Priya Nair", "West"),
    ("REP-004", "Lucas Bennett", "Midwest"),
    ("REP-005", "Hannah Brooks", "Midwest"),
    ("REP-006", "Sofia Rossi", "Northeast"),
    ("REP-007", "Ethan Park", "Northeast"),
    ("REP-008", "Grace Kim", "Northeast"),
    ("REP-009", "Marcus Reed", "Southeast"),
    ("REP-010", "Aaliyah Johnson", "Southeast"),
    ("REP-011", "Owen Carter", "Southeast"),
    ("REP-012", "Elena Garcia", "Southwest"),
    ("REP-013", "Noah Davis", "Southwest"),
]
REP_IDS_BY_REGION: dict[str, list[str]] = {
    region: [rep[0] for rep in REPS if rep[2] == region] for region in REGION_CITIES
}

MONTH_WEIGHTS = np.array([0.82, 0.84, 0.94, 0.96, 1.00, 0.98, 1.04, 1.06, 1.00, 1.06, 1.22, 1.38])
# Monday=0 ... Sunday=6
WEEKDAY_WEIGHTS = np.array([1.0, 1.0, 1.0, 1.0, 0.95, 0.65, 0.45])

QTY_DISTRIBUTIONS: dict[str, tuple[list[int], list[float]]] = {
    "Electronics": ([1, 2, 3, 4, 5], [0.50, 0.28, 0.14, 0.06, 0.02]),
    "Furniture": ([1, 2, 3, 4], [0.72, 0.20, 0.06, 0.02]),
    "Office Supplies": ([1, 2, 3, 4, 5, 6, 8, 10], [0.25, 0.22, 0.17, 0.12, 0.08, 0.06, 0.05, 0.05]),
    "Apparel": ([1, 2, 3, 4, 5, 6], [0.35, 0.28, 0.18, 0.10, 0.06, 0.03]),
    "Accessories": ([1, 2, 3, 4, 5, 6], [0.40, 0.27, 0.16, 0.09, 0.05, 0.03]),
}

BAD_ORDER_DATES = ["2024-02-30", "2023-13-01", "31/12/2024", "not-a-date", "2025-00-10", "2025-04-31"]
BAD_SHIP_DATES = ["2024-02-30", "2023-11-31", "unknown", "2025-13-05", "2024-00-15"]

CUSTOMER_COUNT = 500


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _build_customers(rng: np.random.Generator) -> list[dict[str, str]]:
    regions = list(REGION_CITIES.keys())
    region_probs = np.array([REGION_WEIGHTS[r] for r in regions], dtype=float)
    region_probs /= region_probs.sum()
    customers: list[dict[str, str]] = []
    for i in range(CUSTOMER_COUNT):
        segment = str(rng.choice(SEGMENTS, p=SEGMENT_WEIGHTS))
        region = str(rng.choice(regions, p=region_probs))
        state, city = REGION_CITIES[region][int(rng.integers(0, len(REGION_CITIES[region])))]
        customers.append(
            {
                "customer_id": f"CUST-{i + 1:04d}",
                "segment": segment,
                "state": state,
                "city": city,
                "region": region,
            }
        )
    return customers


def _product_probabilities(rng: np.random.Generator) -> dict[str, np.ndarray]:
    popularity = rng.lognormal(mean=0.0, sigma=0.35, size=len(PRODUCTS))
    probs: dict[str, np.ndarray] = {}
    for region in REGION_CITIES:
        affinity = CATEGORY_AFFINITY[region]
        weights = np.array(
            [
                CATEGORY_WEIGHTS[p[2]] * affinity.get(p[2], 1.0) * popularity[i]
                for i, p in enumerate(PRODUCTS)
            ],
            dtype=float,
        )
        probs[region] = weights / weights.sum()
    return probs


def _sample_discount(rng: np.random.Generator, month: int) -> float:
    if rng.random() < 0.32:
        discount = 0.0
    else:
        discount = float(rng.beta(2.0, 4.0) * 0.28)
    if month in (11, 12):
        discount += float(rng.choice([0.0, 0.03, 0.05], p=[0.50, 0.30, 0.20]))
    elif month in (6, 7):
        discount += 0.02
    return round(min(0.35, max(0.0, discount)), 4)


def _sample_quantity(rng: np.random.Generator, category: str) -> int:
    values, probs = QTY_DISTRIBUTIONS[category]
    return int(rng.choice(values, p=probs))


def generate(cfg: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return the synthetic raw DataFrame and its metadata."""
    syn = cfg["synthetic"]
    seed = int(syn["seed"])
    rng = np.random.default_rng(seed)

    expected_fields: list[str] = list(cfg["expected_fields"])
    optional_fields: list[str] = list(cfg.get("optional_fields", []))
    start = pd.Timestamp(syn["start_date"])
    end = pd.Timestamp(syn["end_date"])
    base_target = int(syn["base_order_lines"])
    repeat_count = int(syn["repeat_pair_lines"])
    duplicate_count = int(syn["exact_duplicate_rows"])
    defects: dict[str, int] = {k: int(v) for k, v in syn["defects"].items()}

    days = pd.date_range(start, end, freq="D")
    day_weights = MONTH_WEIGHTS[days.month - 1] * WEEKDAY_WEIGHTS[days.dayofweek]
    day_probs = day_weights / day_weights.sum()

    customers = _build_customers(rng)
    customer_probs = rng.lognormal(mean=0.0, sigma=0.80, size=len(customers))
    customer_probs /= customer_probs.sum()
    product_probs = _product_probabilities(rng)
    n_products = len(PRODUCTS)

    records: list[dict[str, Any]] = []
    order_seq = 0
    lines_made = 0
    line_counts = [1, 2, 3, 4]
    line_probs = [0.36, 0.34, 0.20, 0.10]

    while lines_made < base_target:
        order_seq += 1
        n_lines = min(int(rng.choice(line_counts, p=line_probs)), base_target - lines_made)
        day = days[int(rng.choice(len(days), p=day_probs))]
        order_date = day.strftime("%Y-%m-%d")
        ship_date = (day + pd.Timedelta(days=int(rng.integers(1, 7)))).strftime("%Y-%m-%d")
        month = int(day.month)

        customer = customers[int(rng.choice(len(customers), p=customer_probs))]
        region = customer["region"]
        rep_id = str(rng.choice(REP_IDS_BY_REGION[region]))
        order_id = f"ORD-{day.year}-{order_seq:05d}"

        chosen_products = rng.choice(n_products, size=n_lines, replace=False, p=product_probs[region])
        for product_index in chosen_products:
            product_id, product_name, category, sub_category, unit_price, _ = PRODUCTS[int(product_index)]
            quantity = _sample_quantity(rng, category)
            discount = _sample_discount(rng, month)
            sales = round(quantity * unit_price * (1.0 - discount), 2)
            cost = round(quantity * PRODUCT_COST[product_id], 2)
            profit = round(sales - cost, 2)
            records.append(
                {
                    "order_id": order_id,
                    "order_date": order_date,
                    "ship_date": ship_date,
                    "region": region,
                    "state": customer["state"],
                    "city": customer["city"],
                    "customer_id": customer["customer_id"],
                    "segment": customer["segment"],
                    "product_id": product_id,
                    "category": category,
                    "sub_category": sub_category,
                    "sales_rep": rep_id,
                    "quantity": quantity,
                    "unit_price": float(unit_price),
                    "discount": float(discount),
                    "cost": cost,
                    "sales": sales,
                    "profit": profit,
                    "product_name": product_name,
                    "data_source": "SYNTHETIC",
                }
            )
        lines_made = len(records)

    base_df = pd.DataFrame.from_records(records, columns=expected_fields + optional_fields)
    base_df = base_df.reset_index(drop=True)
    if len(base_df) != base_target:
        raise RuntimeError(f"Expected {base_target} base order lines, got {len(base_df)}")

    # Add repeated order_id + product_id pairs whose line values differ.
    repeat_indices = rng.choice(len(base_df), size=repeat_count, replace=False)
    repeats = base_df.iloc[repeat_indices].copy().reset_index(drop=True)
    repeats["quantity"] = repeats["quantity"].astype(int) + rng.integers(1, 3, size=repeat_count)
    old_discount = repeats["discount"].astype(float)
    repeats["discount"] = np.where(
        old_discount < 0.30, old_discount + 0.05, old_discount - 0.05
    ).round(4)
    repeats["sales"] = (
        repeats["quantity"].astype(float)
        * repeats["unit_price"].astype(float)
        * (1.0 - repeats["discount"].astype(float))
    ).round(2)
    repeats["cost"] = (
        repeats["quantity"].astype(float) * repeats["product_id"].map(PRODUCT_COST).astype(float)
    ).round(2)
    repeats["profit"] = (repeats["sales"] - repeats["cost"]).round(2)

    base_df = pd.concat([base_df, repeats], ignore_index=True)
    clean_before_defects = len(base_df)

    # Inject issues into the clean rows. Groups are disjoint so counts stay exact.
    total_defect_rows = sum(defects.values())
    if total_defect_rows > clean_before_defects:
        raise RuntimeError("Defect count exceeds the number of generated lines")
    permutation = rng.permutation(clean_before_defects)
    cursor = 0

    def take(count: int) -> np.ndarray:
        nonlocal cursor
        indices = permutation[cursor : cursor + count]
        cursor += count
        return indices

    idx = take(defects["missing_order_date"])
    base_df.loc[idx, "order_date"] = np.nan

    idx = take(defects["invalid_order_date"])
    base_df.loc[idx, "order_date"] = rng.choice(BAD_ORDER_DATES, size=len(idx))

    idx = take(defects["missing_region"])
    base_df.loc[idx, "region"] = np.nan

    idx = take(defects["missing_sales"])
    base_df.loc[idx, "sales"] = np.nan

    idx = take(defects["missing_ship_date"])
    base_df.loc[idx, "ship_date"] = np.nan

    idx = take(defects["invalid_ship_date"])
    base_df.loc[idx, "ship_date"] = rng.choice(BAD_SHIP_DATES, size=len(idx))

    idx = take(defects["missing_discount"])
    base_df.loc[idx, "discount"] = np.nan

    idx = take(defects["missing_cost"])
    base_df.loc[idx, "cost"] = np.nan

    idx = take(defects["region_variant"])
    variants = {
        region: [v for v in values if v != region]
        for region, values in cfg["region_variants"].items()
    }
    base_df.loc[idx, "region"] = [
        str(rng.choice(variants[str(region)])) for region in base_df.loc[idx, "region"]
    ]

    idx = take(defects["negative_quantity_return"])
    new_quantity = -rng.integers(1, 4, size=len(idx))
    old_discount = base_df.loc[idx, "discount"].astype(float)
    old_price = base_df.loc[idx, "unit_price"].astype(float)
    unit_cost = base_df.loc[idx, "product_id"].map(PRODUCT_COST).astype(float)
    new_sales = (new_quantity * old_price * (1.0 - old_discount)).round(2)
    new_cost = (new_quantity * unit_cost).round(2)
    base_df.loc[idx, "quantity"] = new_quantity
    base_df.loc[idx, "sales"] = new_sales
    base_df.loc[idx, "cost"] = new_cost
    base_df.loc[idx, "profit"] = (new_sales - new_cost).round(2)

    idx = take(defects["sales_mismatch"])
    factors = rng.choice([0.92, 0.95, 1.05, 1.08], size=len(idx))
    mismatch_sales = (base_df.loc[idx, "sales"].astype(float) * factors).round(2)
    mismatch_cost = base_df.loc[idx, "cost"].astype(float)
    base_df.loc[idx, "sales"] = mismatch_sales
    base_df.loc[idx, "profit"] = (mismatch_sales - mismatch_cost).round(2)

    base_df["data_source"] = "SYNTHETIC"

    # Append exact duplicates, then shuffle so duplicates are not all at the end.
    duplicate_indices = rng.choice(len(base_df), size=duplicate_count, replace=False)
    duplicates = base_df.iloc[duplicate_indices].copy()
    raw_df = pd.concat([base_df, duplicates], ignore_index=True)
    raw_df = raw_df.iloc[rng.permutation(len(raw_df))].reset_index(drop=True)
    raw_df = raw_df[expected_fields + optional_fields]

    # Deterministic sanity checks.
    if len(raw_df) != clean_before_defects + duplicate_count:
        raise RuntimeError("Unexpected raw row count")
    if int(raw_df.duplicated().sum()) != duplicate_count:
        raise RuntimeError("Exact duplicate count does not match the configured count")
    if not (raw_df["data_source"] == "SYNTHETIC").all():
        raise RuntimeError("Every synthetic row must be labelled SYNTHETIC")
    if raw_df["order_id"].isna().any() or raw_df["product_id"].isna().any():
        raise RuntimeError("Order and product keys must never be missing")

    quarantined = (
        defects["missing_order_date"]
        + defects["invalid_order_date"]
        + defects["missing_region"]
        + defects["missing_sales"]
    )
    meta: dict[str, Any] = {
        "label": "SYNTHETIC",
        "warning": "Synthetic data for demonstration and testing only. Not real sales data.",
        "generated_by": "src/generate_sample.py",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": seed,
        "period": {"start_date": str(start.date()), "end_date": str(end.date())},
        "raw_file": cfg["paths"]["raw_file"],
        "currency": cfg["project"]["currency"],
        "raw_rows": int(len(raw_df)),
        "raw_columns": int(len(raw_df.columns)),
        "columns": list(raw_df.columns),
        "expected_fields": expected_fields,
        "optional_fields": optional_fields,
        "counts": {
            "base_order_lines_generated": base_target,
            "repeat_pair_lines_added": repeat_count,
            "clean_lines_before_defects": clean_before_defects,
            "exact_duplicate_rows_appended": duplicate_count,
            "raw_rows": int(len(raw_df)),
            "expected_quarantined_rows": quarantined,
            "expected_clean_fact_rows": clean_before_defects - quarantined,
        },
        "injected_defects": defects,
        "entities": {
            "products": len(PRODUCTS),
            "customers": len(customers),
            "sales_reps": len(REPS),
            "regions": len(REGION_CITIES),
            "cities": sum(len(v) for v in REGION_CITIES.values()),
            "states": len({state for cities in REGION_CITIES.values() for state, _ in cities}),
        },
        "notes": [
            "data_source is SYNTHETIC on every row.",
            "cost is total line cost; sales = quantity * unit_price * (1 - discount); profit = sales - cost.",
            "Negative quantities are possible returns and must not be removed without approval.",
            "Defect groups are disjoint. Exact duplicates must be removed before counting other issues.",
            "Missing cost rows keep their original profit value; they are not checkable for profit = sales - cost.",
        ],
    }
    return raw_df, meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a SYNTHETIC sales raw file.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to config.yaml")
    parser.add_argument("--output", type=Path, default=None, help="Override raw CSV output path")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing output file")
    args = parser.parse_args(argv)

    config_path = args.config.resolve()
    root = config_path.parent
    cfg = load_config(config_path)

    out_path = args.output.resolve() if args.output else root / cfg["paths"]["raw_file"]
    if args.output:
        meta_path = out_path.with_suffix(".metadata.json")
    else:
        meta_path = root / cfg["paths"]["raw_metadata"]

    if out_path.exists() and not args.force:
        print(f"SYNTHETIC raw file already exists: {out_path}")
        print("No file was changed. Use --force to regenerate it.")
        return 0

    raw_df, meta = generate(cfg)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    raw_df.to_csv(out_path, index=False, lineterminator="\n")
    with meta_path.open("w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
        fh.write("\n")

    print("SYNTHETIC DATA generated. Not real sales data.")
    print(f"Raw file: {out_path}")
    print(f"Metadata: {meta_path}")
    print(
        f"Rows: {meta['raw_rows']:,} | base lines: {meta['counts']['base_order_lines_generated']:,} "
        f"| repeat-pair lines: {meta['counts']['repeat_pair_lines_added']:,} "
        f"| exact duplicates: {meta['counts']['exact_duplicate_rows_appended']:,}"
    )
    print(f"Seed: {meta['seed']} | Period: {meta['period']['start_date']} to {meta['period']['end_date']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
