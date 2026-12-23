"""Generate a realistic synthetic regional sales dataset.

The raw file intentionally contains common export problems (duplicates, missing
values, inconsistent text, invalid dates, bad quantities, price outliers, and
out-of-range discounts) so the cleaning stage has real work to do. The seed is
fixed, so every run produces the same dataset.
"""

from __future__ import annotations

import calendar
from typing import Any

import numpy as np
import pandas as pd

from paths import RAW_SALES, ensure_dirs

SEED = 42
START_YEAR = 2023
END_YEAR = 2026
BASE_ORDERS_PER_MONTH = 92

MONTH_SEASONALITY: dict[int, float] = {
    1: 0.86,
    2: 0.84,
    3: 0.94,
    4: 0.92,
    5: 0.96,
    6: 0.98,
    7: 0.93,
    8: 0.95,
    9: 1.00,
    10: 1.05,
    11: 1.22,
    12: 1.32,
}

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

REGIONS: dict[str, dict[str, Any]] = {
    "West": {
        "weight": 0.245,
        "trend": 0.035,
        "states": {
            "California": ["Los Angeles", "San Francisco", "San Diego"],
            "Washington": ["Seattle"],
            "Arizona": ["Phoenix"],
        },
        "reps": ["Maya Chen", "Daniel Brooks"],
    },
    "Southeast": {
        "weight": 0.200,
        "trend": 0.060,
        "states": {
            "Florida": ["Miami", "Orlando"],
            "Georgia": ["Atlanta"],
            "North Carolina": ["Charlotte"],
            "Tennessee": ["Nashville"],
        },
        "reps": ["Sofia Alvarez", "Ethan Park"],
    },
    "Northeast": {
        "weight": 0.220,
        "trend": 0.015,
        "states": {
            "New York": ["New York"],
            "Massachusetts": ["Boston"],
            "Pennsylvania": ["Philadelphia"],
            "New Jersey": ["Newark"],
        },
        "reps": ["Priya Nair", "Marcus Reed"],
    },
    "Midwest": {
        "weight": 0.185,
        "trend": 0.010,
        "states": {
            "Illinois": ["Chicago"],
            "Ohio": ["Columbus"],
            "Michigan": ["Detroit"],
            "Minnesota": ["Minneapolis"],
        },
        "reps": ["Hannah Kim", "Lucas Bennett"],
    },
    "Southwest": {
        "weight": 0.150,
        "trend": -0.020,
        "states": {
            "Texas": ["Dallas", "Houston", "Austin"],
            "Colorado": ["Denver"],
            "Nevada": ["Las Vegas"],
        },
        "reps": ["Aisha Rahman", "Owen Carter"],
    },
}

STATE_TO_REGION: dict[str, str] = {
    state: region for region, info in REGIONS.items() for state in info["states"]
}

CATEGORIES: dict[str, dict[str, Any]] = {
    "Electronics": {
        "weight": 0.27,
        "base_discount": 0.08,
        "quantity_probs": [0.50, 0.32, 0.12, 0.06],
        "quantity_values": [1, 2, 3, 4],
        "products": [
            {"id": "EL-101", "name": "Aurora 4K Monitor", "subcategory": "Displays", "price": 420.0, "cost_ratio": 0.66, "weight": 0.30},
            {"id": "EL-102", "name": "Pulse Wireless Earbuds", "subcategory": "Audio", "price": 129.0, "cost_ratio": 0.58, "weight": 0.34},
            {"id": "EL-103", "name": "Nimbus Smart Projector", "subcategory": "Projectors", "price": 680.0, "cost_ratio": 0.70, "weight": 0.14},
            {"id": "EL-104", "name": "Flux Mechanical Keyboard", "subcategory": "Peripherals", "price": 149.0, "cost_ratio": 0.55, "weight": 0.22},
        ],
    },
    "Furniture": {
        "weight": 0.21,
        "base_discount": 0.11,
        "quantity_probs": [0.62, 0.28, 0.10],
        "quantity_values": [1, 2, 3],
        "products": [
            {"id": "FU-201", "name": "Harbor Modular Sofa", "subcategory": "Living Room", "price": 1450.0, "cost_ratio": 0.73, "weight": 0.22},
            {"id": "FU-202", "name": "Cove Coffee Table", "subcategory": "Tables", "price": 520.0, "cost_ratio": 0.69, "weight": 0.26},
            {"id": "FU-203", "name": "Loft Bookshelf", "subcategory": "Storage", "price": 310.0, "cost_ratio": 0.66, "weight": 0.30},
            {"id": "FU-204", "name": "Terra Dining Set", "subcategory": "Dining", "price": 1180.0, "cost_ratio": 0.72, "weight": 0.22},
        ],
    },
    "Office Supplies": {
        "weight": 0.19,
        "base_discount": 0.07,
        "quantity_probs": [0.40, 0.30, 0.18, 0.08, 0.04],
        "quantity_values": [1, 2, 3, 4, 7],
        "products": [
            {"id": "OS-301", "name": "Everline Standing Desk", "subcategory": "Desks", "price": 560.0, "cost_ratio": 0.68, "weight": 0.24},
            {"id": "OS-302", "name": "Arc Ergonomic Chair", "subcategory": "Seating", "price": 390.0, "cost_ratio": 0.64, "weight": 0.28},
            {"id": "OS-303", "name": "Lumen Desk Lamp", "subcategory": "Lighting", "price": 79.0, "cost_ratio": 0.45, "weight": 0.26},
            {"id": "OS-304", "name": "Grid Notebook Set", "subcategory": "Stationery", "price": 34.0, "cost_ratio": 0.42, "weight": 0.22},
        ],
    },
    "Apparel": {
        "weight": 0.17,
        "base_discount": 0.10,
        "quantity_probs": [0.38, 0.30, 0.18, 0.08, 0.06],
        "quantity_values": [1, 2, 3, 4, 6],
        "products": [
            {"id": "AP-401", "name": "Northwind Parka", "subcategory": "Outerwear", "price": 240.0, "cost_ratio": 0.56, "weight": 0.22},
            {"id": "AP-402", "name": "Everyday Merino Tee", "subcategory": "Tops", "price": 58.0, "cost_ratio": 0.48, "weight": 0.32},
            {"id": "AP-403", "name": "Trail Running Shoes", "subcategory": "Footwear", "price": 135.0, "cost_ratio": 0.52, "weight": 0.28},
            {"id": "AP-404", "name": "Metro Tote Bag", "subcategory": "Bags", "price": 96.0, "cost_ratio": 0.47, "weight": 0.18},
        ],
    },
    "Accessories": {
        "weight": 0.16,
        "base_discount": 0.06,
        "quantity_probs": [0.30, 0.28, 0.22, 0.10, 0.10],
        "quantity_values": [1, 2, 3, 4, 8],
        "products": [
            {"id": "AC-501", "name": "Halo Charging Dock", "subcategory": "Charging", "price": 69.0, "cost_ratio": 0.40, "weight": 0.30},
            {"id": "AC-502", "name": "Orbit Travel Organizer", "subcategory": "Travel", "price": 44.0, "cost_ratio": 0.37, "weight": 0.26},
            {"id": "AC-503", "name": "Vertex Laptop Sleeve", "subcategory": "Sleeves", "price": 54.0, "cost_ratio": 0.39, "weight": 0.26},
            {"id": "AC-504", "name": "Pivot Cable Kit", "subcategory": "Cables", "price": 29.0, "cost_ratio": 0.35, "weight": 0.18},
        ],
    },
}

CHANNELS: dict[str, dict[str, float]] = {
    "Online": {"weight": 0.36, "trend": 0.045, "discount_adj": 0.025},
    "Retail Store": {"weight": 0.28, "trend": 0.000, "discount_adj": 0.000},
    "Partner": {"weight": 0.20, "trend": 0.020, "discount_adj": 0.015},
    "Direct Sales": {"weight": 0.16, "trend": -0.010, "discount_adj": -0.020},
}

SEGMENTS: dict[str, dict[str, float]] = {
    "Consumer": {"weight": 0.38, "discount_adj": 0.025},
    "Corporate": {"weight": 0.27, "discount_adj": 0.000},
    "Small Business": {"weight": 0.23, "discount_adj": 0.010},
    "Government": {"weight": 0.12, "discount_adj": -0.015},
}

ALL_COLUMNS = [
    "line_id",
    "order_id",
    "order_date",
    "ship_date",
    "region",
    "state",
    "city",
    "product_id",
    "product_name",
    "category",
    "subcategory",
    "channel",
    "customer_segment",
    "sales_rep",
    "quantity",
    "unit_price",
    "unit_cost",
    "discount_pct",
]


def _weighted_choice(rng: np.random.Generator, options: list[str], probs: list[float]) -> str:
    return options[int(rng.choice(len(options), p=probs))]


def _category_weights(month: int) -> tuple[list[str], list[float]]:
    factors: dict[str, float] = {}
    for name, info in CATEGORIES.items():
        factor = 1.0
        if name == "Electronics" and month in (11, 12):
            factor = 1.15
        elif name == "Apparel" and month in (11, 12):
            factor = 1.20
        elif name == "Apparel" and month in (3, 4):
            factor = 1.05
        elif name == "Furniture" and month in (3, 4, 5, 9):
            factor = 1.10
        elif name == "Office Supplies" and month in (7, 8):
            factor = 1.15
        elif name == "Accessories" and month in (11, 12):
            factor = 1.10
        factors[name] = float(info["weight"]) * factor
    names = list(CATEGORIES.keys())
    total = sum(factors.values())
    return names, [factors[n] / total for n in names]


def generate_clean_rows(seed: int = SEED) -> pd.DataFrame:
    """Create the clean order-line universe before defects are injected."""
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    line_counter = 0

    for year in range(START_YEAR, END_YEAR + 1):
        year_idx = year - START_YEAR
        order_seq = 0

        region_names = list(REGIONS.keys())
        region_raw = [REGIONS[r]["weight"] * (1 + REGIONS[r]["trend"] * year_idx) for r in region_names]
        region_probs = (np.array(region_raw) / sum(region_raw)).tolist()

        channel_names = list(CHANNELS.keys())
        channel_raw = [CHANNELS[c]["weight"] * (1 + CHANNELS[c]["trend"] * year_idx) for c in channel_names]
        channel_probs = (np.array(channel_raw) / sum(channel_raw)).tolist()

        segment_names = list(SEGMENTS.keys())
        segment_probs = [SEGMENTS[s]["weight"] for s in segment_names]

        price_inflation = 1 + 0.02 * year_idx

        for month in range(1, 13):
            season = MONTH_SEASONALITY[month]
            expected = BASE_ORDERS_PER_MONTH * season * (1 + 0.05 * year_idx)
            n_orders = max(8, int(rng.poisson(expected)))
            cat_names, cat_probs = _category_weights(month)
            days_in_month = calendar.monthrange(year, month)[1]

            for _ in range(n_orders):
                order_seq += 1
                order_day = int(rng.integers(1, days_in_month + 1))
                order_date = pd.Timestamp(year=year, month=month, day=order_day)
                ship_date = order_date + pd.Timedelta(days=int(rng.integers(1, 8)))
                region = _weighted_choice(rng, region_names, region_probs)
                region_info = REGIONS[region]
                state = _weighted_choice(rng, list(region_info["states"].keys()), [1 / len(region_info["states"])] * len(region_info["states"]))
                city = _weighted_choice(rng, region_info["states"][state], [1 / len(region_info["states"][state])] * len(region_info["states"][state]))
                channel = _weighted_choice(rng, channel_names, channel_probs)
                segment = _weighted_choice(rng, segment_names, segment_probs)
                rep = _weighted_choice(rng, region_info["reps"], [0.5, 0.5])
                order_id = f"ORD-{year}-{order_seq:05d}"

                n_lines = int(rng.choice([1, 2, 3], p=[0.42, 0.36, 0.22]))
                for _ in range(n_lines):
                    line_counter += 1
                    category = _weighted_choice(rng, cat_names, cat_probs)
                    cat_info = CATEGORIES[category]
                    products = cat_info["products"]
                    product = products[
                        int(rng.choice(len(products), p=[p["weight"] for p in products]))
                    ]
                    quantity = int(
                        rng.choice(cat_info["quantity_values"], p=cat_info["quantity_probs"])
                    )
                    if category in ("Apparel", "Accessories", "Office Supplies") and rng.random() < 0.02:
                        quantity = int(rng.integers(10, 26))

                    unit_price = round(float(product["price"]) * price_inflation * rng.uniform(0.95, 1.05), 2)
                    unit_cost = round(float(product["price"]) * float(product["cost_ratio"]) * rng.uniform(0.97, 1.03), 2)
                    discount = (
                        float(cat_info["base_discount"])
                        + CHANNELS[channel]["discount_adj"]
                        + SEGMENTS[segment]["discount_adj"]
                        + float(rng.normal(0.0, 0.022))
                    )
                    if rng.random() < 0.12:
                        discount += 0.05
                    discount = float(np.clip(discount, 0.0, 0.42))

                    rows.append(
                        {
                            "line_id": f"LIN-{line_counter:07d}",
                            "order_id": order_id,
                            "order_date": order_date.strftime("%Y-%m-%d"),
                            "ship_date": ship_date.strftime("%Y-%m-%d"),
                            "region": region,
                            "state": state,
                            "city": city,
                            "product_id": product["id"],
                            "product_name": product["name"],
                            "category": category,
                            "subcategory": product["subcategory"],
                            "channel": channel,
                            "customer_segment": segment,
                            "sales_rep": rep,
                            "quantity": quantity,
                            "unit_price": unit_price,
                            "unit_cost": unit_cost,
                            "discount_pct": round(discount, 4),
                        }
                    )

    return pd.DataFrame(rows, columns=ALL_COLUMNS)


def inject_quality_issues(clean_rows: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Add realistic defects to the raw export without changing the clean truth."""
    raw = clean_rows.copy()
    n = len(raw)
    rng = np.random.default_rng(seed + 101)
    order = rng.permutation(n)

    cursor = 0

    def take(count: int) -> np.ndarray:
        nonlocal cursor
        picked = order[cursor : cursor + count]
        cursor += count
        return picked

    # Rows that will be dropped during cleaning (invalid order date, bad quantity).
    bad_date_idx = take(20)
    bad_qty_idx = take(24)

    # Rows that remain after the drops and receive one other defect.
    missing_region_idx = take(28)
    text_idx = take(48)
    bad_ship_idx = take(12)
    missing_cost_idx = take(22)
    missing_price_idx = take(12)
    outlier_price_idx = take(10)
    bad_discount_idx = take(18)
    missing_discount_idx = take(25)

    for idx in bad_date_idx:
        raw.loc[idx, "order_date"] = str(rng.choice(["", "not-a-date", "2024-13-45", "31/31/2024"]))

    for idx in bad_qty_idx:
        raw.loc[idx, "quantity"] = rng.choice([0, -1, -2, np.nan])

    for idx in missing_region_idx:
        raw.loc[idx, "region"] = ""

    for idx in text_idx:
        column = str(rng.choice(["region", "category", "channel", "product_name"]))
        value = str(raw.loc[idx, column])
        variant = int(rng.integers(0, 4))
        if variant == 0:
            value = f"  {value} "
        elif variant == 1:
            value = value.upper()
        elif variant == 2:
            value = value.lower()
        else:
            value = f"{value}  "
        raw.loc[idx, column] = value

    for idx in bad_ship_idx:
        raw.loc[idx, "ship_date"] = str(rng.choice(["", "invalid", "2025-02-30"]))

    for idx in missing_cost_idx:
        raw.loc[idx, "unit_cost"] = np.nan

    for idx in missing_price_idx:
        raw.loc[idx, "unit_price"] = np.nan

    for idx in outlier_price_idx:
        raw.loc[idx, "unit_price"] = round(float(raw.loc[idx, "unit_price"]) * 100, 2)

    for idx in bad_discount_idx:
        raw.loc[idx, "discount_pct"] = float(rng.choice([1.4, -0.2, 0.85, -0.05]))

    for idx in missing_discount_idx:
        raw.loc[idx, "discount_pct"] = np.nan

    # Exact duplicate records.
    dup_idx = rng.choice(n, size=40, replace=False)
    raw = pd.concat([raw, raw.iloc[dup_idx].copy()], ignore_index=True)
    raw = raw.sample(frac=1, random_state=seed + 7).reset_index(drop=True)
    return raw


def main() -> None:
    ensure_dirs()
    clean_rows = generate_clean_rows()
    raw = inject_quality_issues(clean_rows)
    raw.to_csv(RAW_SALES, index=False)
    print(f"Raw dataset written: {RAW_SALES}")
    print(f"  clean source rows : {len(clean_rows):,}")
    print(f"  raw export rows   : {len(raw):,} (includes 40 duplicates)")
    print(f"  orders            : {clean_rows['order_id'].nunique():,}")
    print(f"  columns           : {len(raw.columns)}")


if __name__ == "__main__":
    main()
