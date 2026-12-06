"""Shared fixtures: a small, fully predictable sales history.

Product A sells 20 on Monday and 5 more each following day (50 on Sunday).
Product B sells 100 on Monday and 10 more each following day (160 on Sunday).
The history runs for 70 days from Monday 2026-01-05 to Sunday 2026-03-15.
"""

import pandas as pd
import pytest

from src.predict import DemandForecaster
from src.train_model import train_final_model

HISTORY_START = "2026-01-05"
HISTORY_DAYS = 70


def pattern_sales() -> pd.DataFrame:
    rows = []
    for date in pd.date_range(HISTORY_START, periods=HISTORY_DAYS, freq="D"):
        rows.append(
            {
                "date": date,
                "product_name": "Product A",
                "quantity_sold": 20 + 5 * date.weekday(),
                "current_stock": 60,
                "price": 150,
            }
        )
        rows.append(
            {
                "date": date,
                "product_name": "Product B",
                "quantity_sold": 100 + 10 * date.weekday(),
                "current_stock": 200,
                "price": 80,
            }
        )
    return pd.DataFrame(rows)


@pytest.fixture
def sales_df() -> pd.DataFrame:
    return pattern_sales()


@pytest.fixture(scope="session")
def forecaster() -> DemandForecaster:
    history = pattern_sales()
    return DemandForecaster(train_final_model(history), history)
