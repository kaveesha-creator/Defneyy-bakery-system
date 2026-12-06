"""Build data/sales_data.csv: six months of daily sales for the catalogue cakes.

Run from the ai-inventory folder:  python scripts/generate_sales_data.py
The fixed seed makes every run produce the same file.
"""

from pathlib import Path

import numpy as np
import pandas as pd

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "sales_data.csv"
START_DATE = "2026-06-01"
END_DATE = "2026-11-30"
SEED = 4189

# Catalogue price (Rs.) and typical cakes sold on an average day.
PRODUCTS = {
    "Chocolate Cake": {"price": 3500, "daily_sales": 14},
    "Vanilla Cake": {"price": 3000, "daily_sales": 10},
    "Red Velvet Cake": {"price": 4000, "daily_sales": 8},
    "Fruit Cake": {"price": 3800, "daily_sales": 5},
}

# Monday to Sunday: quiet start of the week, busy weekend.
WEEKDAY_FACTOR = [0.80, 0.85, 0.90, 1.00, 1.25, 1.60, 1.40]
PAYDAY_FACTOR = 1.15
BUSY_DAY_FACTOR = 1.5
BUSY_DAY_COUNT = 8
GROWTH_OVER_PERIOD = 0.12
STOCK_MARGIN = 1.15


def expected_sales(product_name: str, dates: pd.DatetimeIndex, busy_days) -> np.ndarray:
    base = PRODUCTS[product_name]["daily_sales"]
    progress = np.linspace(0, 1, len(dates))

    expected = base * np.array([WEEKDAY_FACTOR[date.weekday()] for date in dates])
    expected = expected * (1 + GROWTH_OVER_PERIOD * progress)
    expected = np.where(dates.day >= 25, expected * PAYDAY_FACTOR, expected)
    expected = np.where(dates.isin(busy_days), expected * BUSY_DAY_FACTOR, expected)

    if product_name == "Fruit Cake":
        # Orders build through November ahead of the Christmas season.
        november_progress = np.clip((dates.day - 1) / 29, 0, 1)
        expected = np.where(
            dates.month == 11, expected * (1 + 0.4 * november_progress), expected
        )
    return expected


def build_sales_records() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    dates = pd.date_range(START_DATE, END_DATE, freq="D")
    busy_days = pd.DatetimeIndex(rng.choice(dates, size=BUSY_DAY_COUNT, replace=False))

    records = []
    for product_name, details in PRODUCTS.items():
        expected = expected_sales(product_name, dates, busy_days)
        demand = rng.poisson(expected)
        # Stock is prepared from the usual weekday level, not the day's surprise.
        usual = expected / np.where(dates.isin(busy_days), BUSY_DAY_FACTOR, 1)
        stock = np.ceil(usual * STOCK_MARGIN + rng.integers(0, 3, len(dates)))
        sold = np.minimum(demand, stock)

        for date, day_stock, day_sold in zip(dates, stock, sold):
            records.append(
                {
                    "date": date.strftime("%Y-%m-%d"),
                    "product_name": product_name,
                    "quantity_sold": int(day_sold),
                    "current_stock": int(day_stock),
                    "price": details["price"],
                }
            )

    return pd.DataFrame(records).sort_values(["date", "product_name"])


if __name__ == "__main__":
    sales = build_sales_records()
    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    sales.to_csv(OUTPUT_PATH, index=False)
    print(f"Wrote {len(sales)} rows to {OUTPUT_PATH}")
