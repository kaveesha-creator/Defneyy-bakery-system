"""Flask API that serves demand predictions to the Node.js backend.

Run from the ai-inventory folder:  python app.py
"""

import math
import os
from datetime import datetime

import pandas as pd
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from src.data_preprocessing import HISTORY_DAYS
from src.predict import DATE_FORMAT, DemandForecaster, UnknownProductError
from src.stock_analysis import analyse_stock
from src.train_model import DATA_PATH, MODEL_PATH

PORT = 5001
MAX_FORECAST_DAYS = 14
DEFAULT_FORECAST_DAYS = 7
MAX_QUANTITY = 100_000
MAX_STOCK_ITEMS = 100


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def read_json_object() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError("Request body must be a JSON object")
    return body


def read_product_name(source) -> str:
    product_name = source.get("product_name")
    if not isinstance(product_name, str) or not product_name.strip():
        raise ApiError("product_name is required and must be a non-empty string")
    return product_name.strip()


def read_quantity(value, field: str):
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not math.isfinite(value) or not 0 <= value <= MAX_QUANTITY:
        raise ApiError(f"{field} must be a number between 0 and {MAX_QUANTITY}")
    return value


def read_date(value) -> pd.Timestamp:
    try:
        return pd.Timestamp(datetime.strptime(value, DATE_FORMAT))
    except (TypeError, ValueError):
        raise ApiError("date must be in YYYY-MM-DD format") from None


def read_recent_sales(value) -> list:
    if not isinstance(value, list) or len(value) < HISTORY_DAYS:
        raise ApiError(
            f"recent_sales must be a list of at least {HISTORY_DAYS} daily "
            "sales figures, oldest first"
        )
    return [read_quantity(item, "recent_sales values") for item in value]


def read_days(value) -> int:
    try:
        days = int(value)
    except (TypeError, ValueError):
        days = 0
    if not 1 <= days <= MAX_FORECAST_DAYS:
        raise ApiError(f"days must be a whole number from 1 to {MAX_FORECAST_DAYS}")
    return days


def create_app(forecaster=None, model_path=MODEL_PATH, data_path=DATA_PATH) -> Flask:
    app = Flask(__name__)

    if forecaster is None:
        try:
            # Loaded once at start-up, not on every request.
            forecaster = DemandForecaster.from_files(model_path, data_path)
        except FileNotFoundError:
            app.logger.warning("No trained model found at %s", model_path)

    def ready_forecaster() -> DemandForecaster:
        if forecaster is None:
            raise ApiError(
                "The demand model is not available. "
                "Run 'python -m src.train_model' and restart the API.",
                status=503,
            )
        return forecaster

    def predict_for_date(model, product_name: str, date: pd.Timestamp) -> int:
        first = model.last_history_date + pd.Timedelta(days=1)
        last = model.last_history_date + pd.Timedelta(days=MAX_FORECAST_DAYS)
        if not first <= date <= last:
            raise ApiError(
                f"date must be between {first.strftime(DATE_FORMAT)} and "
                f"{last.strftime(DATE_FORMAT)} unless recent_sales is sent"
            )
        days_ahead = (date - model.last_history_date).days
        return model.forecast(product_name, days_ahead)[-1]["predicted_demand"]

    @app.get("/")
    def home():
        return jsonify({"message": "AI Inventory Forecasting API is running"})

    @app.get("/products")
    def products():
        return jsonify({"products": ready_forecaster().products})

    @app.post("/predict")
    def predict():
        body = read_json_object()
        product_name = read_product_name(body)
        date = read_date(body["date"]) if "date" in body else None
        recent_sales = (
            read_recent_sales(body["recent_sales"]) if "recent_sales" in body else None
        )
        current_stock = (
            read_quantity(body["current_stock"], "current_stock")
            if "current_stock" in body
            else None
        )
        model = ready_forecaster()

        if recent_sales is not None:
            if date is None:
                raise ApiError("date is required when recent_sales is sent")
            predicted = model.predict_from_recent_sales(
                product_name, date, recent_sales
            )
        else:
            date = date or model.last_history_date + pd.Timedelta(days=1)
            predicted = predict_for_date(model, product_name, date)

        result = {
            "product_name": product_name,
            "forecast_date": date.strftime(DATE_FORMAT),
            "predicted_demand": predicted,
        }
        if current_stock is not None:
            result = {
                **analyse_stock(product_name, current_stock, predicted),
                "forecast_date": result["forecast_date"],
            }
        return jsonify(result)

    @app.get("/forecast")
    def forecast():
        product_name = read_product_name(request.args)
        days = read_days(request.args.get("days", DEFAULT_FORECAST_DAYS))
        return jsonify(
            {
                "product_name": product_name,
                "forecast": ready_forecaster().forecast(product_name, days),
            }
        )

    @app.post("/stock-analysis")
    def stock_analysis():
        items = read_json_object().get("items")
        if not isinstance(items, list) or not 1 <= len(items) <= MAX_STOCK_ITEMS:
            raise ApiError(f"items must be a list of 1 to {MAX_STOCK_ITEMS} products")

        requested = []
        for item in items:
            if not isinstance(item, dict):
                raise ApiError("each item must be a JSON object")
            requested.append(
                (
                    read_product_name(item),
                    read_quantity(item.get("current_stock"), "current_stock"),
                )
            )

        model = ready_forecaster()
        rows = []
        for product_name, current_stock in requested:
            tomorrow = model.forecast(product_name, days=1)[0]
            rows.append(
                analyse_stock(product_name, current_stock, tomorrow["predicted_demand"])
            )

        forecast_date = model.last_history_date + pd.Timedelta(days=1)
        return jsonify(
            {"forecast_date": forecast_date.strftime(DATE_FORMAT), "items": rows}
        )

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify({"error": error.message}), error.status

    @app.errorhandler(UnknownProductError)
    def handle_unknown_product(error):
        return jsonify({"error": str(error)}), 404

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled error")
        return jsonify({"error": "Internal server error"}), 500

    return app


if __name__ == "__main__":
    create_app().run(
        host="127.0.0.1", port=PORT, debug=os.environ.get("FLASK_DEBUG") == "1"
    )
