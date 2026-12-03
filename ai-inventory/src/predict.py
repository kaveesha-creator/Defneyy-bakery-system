"""Predict product demand with the trained model."""

import joblib
import pandas as pd

from src.data_preprocessing import (
    HISTORY_DAYS,
    build_feature_row,
    daily_sales_by_product,
    load_sales_data,
)

DATE_FORMAT = "%Y-%m-%d"


class UnknownProductError(ValueError):
    """The model was not trained on this product."""


def to_quantity(value) -> int:
    """A prediction as a non-negative whole number of units."""
    return max(0, round(float(value)))


class DemandForecaster:
    """Holds the trained model and the sales history it forecasts from."""

    def __init__(self, bundle: dict, history: pd.DataFrame):
        self._model = bundle["model"]
        self._feature_columns = bundle["feature_columns"]
        self._product_codes = bundle["product_codes"]
        self._recent_sales = {
            name: daily.dropna().tail(HISTORY_DAYS).to_list()
            for name, daily in daily_sales_by_product(history).items()
        }
        self.last_history_date = pd.Timestamp(history["date"].max())

    @classmethod
    def from_files(cls, model_path, data_path) -> "DemandForecaster":
        return cls(joblib.load(model_path), load_sales_data(data_path))

    @property
    def products(self) -> list[str]:
        return sorted(self._product_codes)

    def predict_from_recent_sales(
        self, product_name: str, forecast_date, recent_sales
    ) -> int:
        """Demand on forecast_date given the daily sales just before it."""
        product_code = self._product_code(product_name)
        features = build_feature_row(product_code, forecast_date, recent_sales)
        frame = pd.DataFrame([features], columns=self._feature_columns)
        return to_quantity(self._model.predict(frame)[0])

    def forecast(self, product_name: str, days: int) -> list[dict]:
        """Demand for each of the next `days` days after the sales history.

        Each predicted day is fed back in as history for the day after it.
        """
        if days < 1:
            raise ValueError("days must be at least 1")
        self._product_code(product_name)

        window = list(self._recent_sales.get(product_name, []))
        forecast = []
        for step in range(1, days + 1):
            date = self.last_history_date + pd.Timedelta(days=step)
            quantity = self.predict_from_recent_sales(product_name, date, window)
            forecast.append(
                {"date": date.strftime(DATE_FORMAT), "predicted_demand": quantity}
            )
            window.append(quantity)
        return forecast

    def _product_code(self, product_name: str) -> int:
        if product_name not in self._product_codes:
            raise UnknownProductError(
                f"Unknown product '{product_name}'. "
                f"Known products: {', '.join(self.products)}"
            )
        return self._product_codes[product_name]
