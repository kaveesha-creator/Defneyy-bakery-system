import pytest

from src.stock_analysis import analyse_stock, stock_status


@pytest.mark.parametrize(
    "current_stock, predicted_demand, expected",
    [
        (10, 75, "Low Stock"),
        (74, 75, "Low Stock"),
        (75, 75, "Sufficient Stock"),
        (120, 100, "Sufficient Stock"),
        (150, 75, "Sufficient Stock"),
        (151, 75, "Excess Stock"),
        (100, 20, "Excess Stock"),
        (0, 0, "Sufficient Stock"),
        (1, 0, "Excess Stock"),
    ],
)
def test_stock_status_follows_low_sufficient_excess_rules(
    current_stock, predicted_demand, expected
):
    assert stock_status(current_stock, predicted_demand) == expected


def test_stock_status_uses_the_given_excess_factor():
    assert stock_status(90, 30, excess_factor=3) == "Sufficient Stock"
    assert stock_status(100, 30, excess_factor=4) == "Sufficient Stock"
    assert stock_status(91, 30, excess_factor=3) == "Excess Stock"


def test_stock_status_rejects_negative_stock():
    with pytest.raises(ValueError):
        stock_status(-1, 10)


def test_analyse_stock_returns_one_dashboard_row():
    assert analyse_stock("Bread", 10, 75) == {
        "product_name": "Bread",
        "current_stock": 10,
        "predicted_demand": 75,
        "status": "Low Stock",
    }
