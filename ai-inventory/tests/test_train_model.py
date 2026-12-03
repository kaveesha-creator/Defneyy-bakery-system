import pandas as pd

from src.data_preprocessing import build_training_frame, clean_sales_data
from src.train_model import chronological_split, evaluate_on_holdout

CODES = {"Product A": 0, "Product B": 1}


def test_split_holds_out_the_most_recent_days(sales_df):
    frame = build_training_frame(clean_sales_data(sales_df), CODES)

    train, test = chronological_split(frame, test_days=14)

    assert test["date"].min() == pd.Timestamp("2026-03-02")
    assert test["date"].max() == pd.Timestamp("2026-03-15")
    assert train["date"].max() == pd.Timestamp("2026-03-01")


def test_split_puts_every_row_in_exactly_one_side(sales_df):
    frame = build_training_frame(clean_sales_data(sales_df), CODES)

    train, test = chronological_split(frame, test_days=14)

    assert len(test) == 28
    assert len(train) + len(test) == len(frame)


def test_evaluation_learns_a_weekly_pattern_from_earlier_dates(sales_df):
    metrics = evaluate_on_holdout(clean_sales_data(sales_df), test_days=14)

    assert metrics["mae"] < 2
    assert metrics["train_end"] == "2026-03-01"
    assert metrics["test_start"] == "2026-03-02"
    assert metrics["test_end"] == "2026-03-15"


def test_evaluation_reports_error_for_each_product(sales_df):
    metrics = evaluate_on_holdout(clean_sales_data(sales_df), test_days=14)

    assert set(metrics["per_product_mae"]) == {"Product A", "Product B"}


def test_evaluation_compares_against_same_day_last_week(sales_df):
    metrics = evaluate_on_holdout(clean_sales_data(sales_df), test_days=14)

    # The fixture repeats exactly every week, so that baseline is perfect.
    assert metrics["baseline_mae_same_day_last_week"] == 0
