"""Train the demand model, measure it on later dates, and save it.

Run from the ai-inventory folder:  python -m src.train_model
"""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

from src.data_preprocessing import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    build_training_frame,
    load_sales_data,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "sales_data.csv"
MODEL_PATH = BASE_DIR / "models" / "demand_model.pkl"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"

TEST_DAYS = 28
DATE_FORMAT = "%Y-%m-%d"


def product_codes_for(data: pd.DataFrame) -> dict:
    names = sorted(data["product_name"].unique())
    return {name: code for code, name in enumerate(names)}


def new_model() -> RandomForestRegressor:
    return RandomForestRegressor(n_estimators=100, random_state=42)


def chronological_split(frame: pd.DataFrame, test_days: int):
    """Earlier dates for training, the most recent test_days for testing."""
    cutoff = frame["date"].max() - pd.Timedelta(days=test_days)
    return frame[frame["date"] <= cutoff], frame[frame["date"] > cutoff]


def evaluate_on_holdout(data: pd.DataFrame, test_days: int = TEST_DAYS) -> dict:
    """Train on the earlier dates and score on the later, unseen ones."""
    frame = build_training_frame(data, product_codes_for(data))
    train, test = chronological_split(frame, test_days)
    if train.empty or test.empty:
        raise ValueError("Not enough sales history to hold out a test period")

    model = new_model()
    model.fit(train[FEATURE_COLUMNS], train[TARGET_COLUMN])
    predictions = pd.Series(model.predict(test[FEATURE_COLUMNS]), index=test.index)
    actual = test[TARGET_COLUMN]

    per_product = {
        name: round(mean_absolute_error(actual[rows.index], predictions[rows.index]), 2)
        for name, rows in test.groupby("product_name")
    }

    return {
        "mae": round(mean_absolute_error(actual, predictions), 2),
        "baseline_mae_same_day_last_week": round(
            mean_absolute_error(actual, test["lag_7"]), 2
        ),
        "baseline_mae_seven_day_average": round(
            mean_absolute_error(actual, test["rolling_mean_7"]), 2
        ),
        "per_product_mae": per_product,
        "mean_daily_sales": round(float(actual.mean()), 2),
        "train_rows": len(train),
        "test_rows": len(test),
        "train_end": train["date"].max().strftime(DATE_FORMAT),
        "test_start": test["date"].min().strftime(DATE_FORMAT),
        "test_end": test["date"].max().strftime(DATE_FORMAT),
    }


def train_final_model(data: pd.DataFrame) -> dict:
    """Fit on the whole history and bundle everything prediction needs."""
    product_codes = product_codes_for(data)
    frame = build_training_frame(data, product_codes)
    if frame.empty:
        raise ValueError("Not enough sales history to train a model")

    model = new_model()
    model.fit(frame[FEATURE_COLUMNS], frame[TARGET_COLUMN])

    return {
        "model": model,
        "feature_columns": FEATURE_COLUMNS,
        "product_codes": product_codes,
        "trained_until": frame["date"].max().strftime(DATE_FORMAT),
    }


def main() -> None:
    data = load_sales_data(DATA_PATH)

    metrics = evaluate_on_holdout(data)
    print(f"Trained on dates up to {metrics['train_end']}")
    print(f"Tested on {metrics['test_start']} to {metrics['test_end']}")
    print(f"Mean Absolute Error: {metrics['mae']}")
    print(
        "Baseline MAE (same day last week): "
        f"{metrics['baseline_mae_same_day_last_week']}"
    )
    print(
        "Baseline MAE (seven-day average): "
        f"{metrics['baseline_mae_seven_day_average']}"
    )
    for product_name, mae in metrics["per_product_mae"].items():
        print(f"  {product_name}: MAE {mae}")

    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(train_final_model(data), MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Saved model to {MODEL_PATH}")


if __name__ == "__main__":
    main()
