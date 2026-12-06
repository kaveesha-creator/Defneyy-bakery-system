import pandas as pd
import pytest

from src.data_preprocessing import (
    FEATURE_COLUMNS,
    build_feature_row,
    build_training_frame,
    clean_sales_data,
)

CODES = {"Product A": 0, "Product B": 1}


def raw_rows(rows):
    return pd.DataFrame(
        rows,
        columns=["date", "product_name", "quantity_sold", "current_stock", "price"],
    )


def test_clean_drops_exact_duplicate_rows():
    raw = raw_rows(
        [
            ["2026-11-01", "Bread", 50, 80, 150],
            ["2026-11-01", "Bread", 50, 80, 150],
            ["2026-11-02", "Bread", 55, 75, 150],
        ]
    )

    assert len(clean_sales_data(raw)) == 2


def test_clean_parses_dates_and_sorts_each_product_by_date():
    raw = raw_rows(
        [
            ["2026-11-02", "Bread", 55, 75, 150],
            ["2026-11-01", "Bread", 50, 80, 150],
        ]
    )

    cleaned = clean_sales_data(raw)

    assert list(cleaned["date"]) == [
        pd.Timestamp("2026-11-01"),
        pd.Timestamp("2026-11-02"),
    ]


def test_clean_reports_which_required_column_is_missing():
    raw = raw_rows([["2026-11-01", "Bread", 50, 80, 150]]).drop(
        columns=["quantity_sold"]
    )

    with pytest.raises(ValueError, match="quantity_sold"):
        clean_sales_data(raw)


def test_clean_rejects_negative_sales():
    raw = raw_rows([["2026-11-01", "Bread", -5, 80, 150]])

    with pytest.raises(ValueError, match="negative"):
        clean_sales_data(raw)


def test_clean_drops_rows_without_a_sales_figure_but_keeps_missing_price():
    raw = raw_rows(
        [
            ["2026-11-01", "Bread", None, 80, 150],
            ["2026-11-02", "Bread", 55, 75, None],
        ]
    )

    cleaned = clean_sales_data(raw)

    assert list(cleaned["quantity_sold"]) == [55]


def test_feature_row_is_built_from_the_previous_seven_days():
    row = build_feature_row(
        product_code=1,
        forecast_date=pd.Timestamp("2026-01-12"),
        recent_sales=[10, 20, 30, 40, 50, 60, 70],
    )

    assert dict(zip(FEATURE_COLUMNS, row)) == {
        "product_code": 1,
        "day_of_week": 0,
        "is_weekend": 0,
        "day_of_month": 12,
        "lag_1": 70,
        "lag_2": 60,
        "lag_3": 50,
        "lag_7": 10,
        "rolling_mean_7": 40,
    }


def test_feature_row_marks_saturday_as_weekend():
    row = build_feature_row(0, pd.Timestamp("2026-01-17"), [1, 1, 1, 1, 1, 1, 1])

    assert dict(zip(FEATURE_COLUMNS, row))["is_weekend"] == 1


def test_feature_row_uses_only_the_latest_seven_values():
    row = build_feature_row(
        0, pd.Timestamp("2026-01-12"), [999, 10, 20, 30, 40, 50, 60, 70]
    )

    assert dict(zip(FEATURE_COLUMNS, row))["lag_7"] == 10


def test_feature_row_needs_seven_days_of_sales():
    with pytest.raises(ValueError, match="7"):
        build_feature_row(0, pd.Timestamp("2026-01-12"), [10, 20, 30])


def test_training_frame_starts_once_a_full_week_of_history_exists(sales_df):
    frame = build_training_frame(clean_sales_data(sales_df), CODES)

    first = frame[frame["product_code"] == 0].iloc[0]

    assert first["date"] == pd.Timestamp("2026-01-12")
    assert first[FEATURE_COLUMNS + ["quantity_sold"]].to_dict() == {
        "product_code": 0,
        "day_of_week": 0,
        "is_weekend": 0,
        "day_of_month": 12,
        "lag_1": 50,
        "lag_2": 45,
        "lag_3": 40,
        "lag_7": 20,
        "rolling_mean_7": 35,
        "quantity_sold": 20,
    }


def test_training_frame_never_borrows_another_products_sales(sales_df):
    frame = build_training_frame(clean_sales_data(sales_df), CODES)

    first_b = frame[frame["product_code"] == 1].iloc[0]

    assert first_b["lag_1"] == 160
    assert first_b["lag_7"] == 100


def test_training_frame_skips_days_whose_history_has_a_gap(sales_df):
    gap = (sales_df["product_name"] == "Product A") & (
        sales_df["date"] == pd.Timestamp("2026-01-08")
    )

    frame = build_training_frame(clean_sales_data(sales_df[~gap]), CODES)
    first = frame[frame["product_code"] == 0].iloc[0]

    assert first["date"] == pd.Timestamp("2026-01-16")
    assert first["lag_7"] == 40
