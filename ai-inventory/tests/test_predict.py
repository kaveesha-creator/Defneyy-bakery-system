import pandas as pd
import pytest

from src.predict import UnknownProductError, to_quantity


@pytest.mark.parametrize(
    "raw, expected",
    [(74.6, 75), (74.4, 74), (-3.2, 0), (0.0, 0)],
)
def test_to_quantity_gives_a_non_negative_whole_number(raw, expected):
    quantity = to_quantity(raw)

    assert quantity == expected
    assert isinstance(quantity, int)


def test_forecaster_lists_the_products_it_was_trained_on(forecaster):
    assert forecaster.products == ["Product A", "Product B"]


def test_forecaster_knows_where_the_sales_history_ends(forecaster):
    assert forecaster.last_history_date == pd.Timestamp("2026-03-15")


def test_prediction_from_supplied_sales_follows_the_weekday_pattern(forecaster):
    monday = forecaster.predict_from_recent_sales(
        "Product A", pd.Timestamp("2026-03-16"), [20, 25, 30, 35, 40, 45, 50]
    )

    assert abs(monday - 20) <= 2


def test_prediction_is_specific_to_the_product(forecaster):
    monday_b = forecaster.predict_from_recent_sales(
        "Product B", pd.Timestamp("2026-03-16"), [100, 110, 120, 130, 140, 150, 160]
    )

    assert abs(monday_b - 100) <= 4


def test_unknown_product_is_reported_by_name(forecaster):
    with pytest.raises(UnknownProductError, match="Croissant"):
        forecaster.forecast("Croissant", days=1)


def test_forecast_covers_consecutive_days_after_the_history(forecaster):
    forecast = forecaster.forecast("Product A", days=7)

    assert [day["date"] for day in forecast] == [
        "2026-03-16",
        "2026-03-17",
        "2026-03-18",
        "2026-03-19",
        "2026-03-20",
        "2026-03-21",
        "2026-03-22",
    ]


def test_forecast_keeps_following_the_pattern_days_ahead(forecaster):
    forecast = forecaster.forecast("Product A", days=7)

    expected = [20, 25, 30, 35, 40, 45, 50]
    for day, want in zip(forecast, expected):
        assert abs(day["predicted_demand"] - want) <= 3


def test_forecast_rejects_a_non_positive_horizon(forecaster):
    with pytest.raises(ValueError):
        forecaster.forecast("Product A", days=0)
