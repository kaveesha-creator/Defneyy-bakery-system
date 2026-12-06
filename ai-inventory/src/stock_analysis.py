"""Compare the stock on hand with the predicted demand."""

LOW_STOCK = "Low Stock"
SUFFICIENT_STOCK = "Sufficient Stock"
EXCESS_STOCK = "Excess Stock"

# Stock above this many times the predicted demand counts as excess.
EXCESS_STOCK_FACTOR = 2


def stock_status(
    current_stock, predicted_demand, excess_factor=EXCESS_STOCK_FACTOR
) -> str:
    if current_stock < 0:
        raise ValueError("current_stock cannot be negative")

    if current_stock < predicted_demand:
        return LOW_STOCK
    if current_stock > predicted_demand * excess_factor:
        return EXCESS_STOCK
    return SUFFICIENT_STOCK


def analyse_stock(product_name: str, current_stock, predicted_demand: int) -> dict:
    return {
        "product_name": product_name,
        "current_stock": current_stock,
        "predicted_demand": predicted_demand,
        "status": stock_status(current_stock, predicted_demand),
    }
