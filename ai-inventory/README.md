# AI Inventory Forecasting

Part of the Defneyy Bakery Management System. This Python service learns from past daily sales, predicts how many of each cake will be needed, and flags products with low or excess stock. The Node.js backend calls it over HTTP.

```
Sales data -> preprocessing -> Random Forest model -> demand prediction
           -> stock analysis -> Flask API (port 5001) -> Node.js backend -> dashboard
```

## Setup

From the `ai-inventory` folder (Windows PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Tested with Python 3.11.

## Run it

```powershell
python -m src.train_model     # trains, evaluates and saves models/demand_model.pkl
python app.py                 # starts the API on http://127.0.0.1:5001
python -m pytest              # runs the tests
```

The trained model file is not committed, so run `python -m src.train_model` once after cloning. Set `FLASK_DEBUG=1` before `python app.py` if you want Flask's debug mode while developing.

## Folder structure

| Path | Purpose |
|---|---|
| `data/sales_data.csv` | Daily sales history used for analysis and training. |
| `scripts/generate_sales_data.py` | Builds `data/sales_data.csv`. |
| `notebooks/analysis.ipynb` | Exploratory analysis and charts. |
| `src/data_preprocessing.py` | Cleans the data and builds the model features. |
| `src/train_model.py` | Trains, evaluates and saves the model. |
| `src/predict.py` | Loads the model and predicts demand. |
| `src/stock_analysis.py` | Low / sufficient / excess stock rules. |
| `app.py` | Flask API. |
| `models/` | Trained model and its evaluation metrics (created by training). |
| `tests/` | Automated tests. |

## Data

`data/sales_data.csv` has one row per product per day:

| Column | Meaning |
|---|---|
| `date` | Day of the sales, `YYYY-MM-DD`. |
| `product_name` | Product, matching the catalogue name. |
| `quantity_sold` | Units sold that day. |
| `current_stock` | Units available at the start of that day. |
| `price` | Selling price in Rs. |

The current file covers 1 June to 30 November 2026 for the four catalogue cakes (732 rows) and is built by `scripts/generate_sales_data.py`. To train on records exported from the bakery database, replace the file with one that has the same columns and run `python -m src.train_model` again. Only `date`, `product_name` and `quantity_sold` are required for training.

Cleaning removes exact duplicate rows, drops rows with no date, product or sales figure, and stops with an error if a sales figure is negative. Days with no record are left as gaps and are never treated as "the previous day".

## Model

A single `RandomForestRegressor` (100 trees, `random_state=42`) is trained for all products. For each product and day it uses:

| Feature | Meaning |
|---|---|
| `product_code` | Which product the row is for. |
| `day_of_week` | 0 = Monday ... 6 = Sunday. |
| `is_weekend` | 1 on Saturday and Sunday. |
| `day_of_month` | 1-31, to pick up month-end patterns. |
| `lag_1`, `lag_2`, `lag_3` | Sales 1, 2 and 3 days earlier. |
| `lag_7` | Sales on the same weekday last week. |
| `rolling_mean_7` | Average of the previous 7 days. |

Features only look backwards in time and only at the same product. Training and prediction build them with the same function (`build_feature_row`), so their order cannot drift apart.

### Evaluation

The model is trained on the earlier dates and tested on the final 28 days, which it has not seen. Result on the current data file:

| | MAE (cakes per day) |
|---|---|
| Random Forest model | 2.92 |
| Baseline: same day last week | 3.38 |
| Baseline: average of previous 7 days | 3.55 |

Trained on dates up to 2 November 2026, tested on 3-30 November 2026. Average daily sales in the test period were 11.63 per product, so the typical error is about a quarter of a day's sales. Per product: Chocolate Cake 3.74, Vanilla Cake 3.01, Fruit Cake 2.61, Red Velvet Cake 2.33.

After evaluation the model is retrained on the full history and saved; that is the model the API uses. Running training again rewrites `models/metrics.json` with the current figures.

## Stock analysis

| Condition | Status |
|---|---|
| `current_stock < predicted_demand` | Low Stock |
| `current_stock > predicted_demand * 2` | Excess Stock |
| otherwise | Sufficient Stock |

Stock exactly equal to the predicted demand, or exactly double it, is Sufficient Stock. The factor of 2 is `EXCESS_STOCK_FACTOR` in `src/stock_analysis.py`; agree the final value with the team.

## API

Base URL: `http://127.0.0.1:5001`. All responses are JSON. Errors have the form `{"error": "message"}`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Health check. |
| GET | `/products` | Products the model can forecast. |
| POST | `/predict` | Predicted demand for one product on one day. |
| GET | `/forecast` | Predicted demand for the next 1-14 days. |
| POST | `/stock-analysis` | Stock status for several products at once. |

### POST /predict

| Field | Required | Meaning |
|---|---|---|
| `product_name` | yes | Product to forecast. |
| `date` | no | Day to forecast, `YYYY-MM-DD`. Defaults to the day after the sales history ends. Without `recent_sales` it must be within 14 days of the end of the history. |
| `recent_sales` | no | At least 7 daily sales figures for the days before `date`, oldest first. When sent, the service uses these instead of its own history, and `date` becomes required. |
| `current_stock` | no | Units on hand. When sent, the response also includes `status`. |

```json
{ "product_name": "Chocolate Cake", "current_stock": 10 }
```

```json
{
  "product_name": "Chocolate Cake",
  "forecast_date": "2026-12-01",
  "predicted_demand": 13,
  "current_stock": 10,
  "status": "Low Stock"
}
```

### GET /forecast?product_name=Red%20Velvet%20Cake&days=7

`days` is 1-14 and defaults to 7.

```json
{
  "product_name": "Red Velvet Cake",
  "forecast": [
    { "date": "2026-12-01", "predicted_demand": 8 },
    { "date": "2026-12-02", "predicted_demand": 7 }
  ]
}
```

### POST /stock-analysis

```json
{
  "items": [
    { "product_name": "Chocolate Cake", "current_stock": 6 },
    { "product_name": "Fruit Cake", "current_stock": 40 }
  ]
}
```

```json
{
  "forecast_date": "2026-12-01",
  "items": [
    { "product_name": "Chocolate Cake", "current_stock": 6, "predicted_demand": 13, "status": "Low Stock" },
    { "product_name": "Fruit Cake", "current_stock": 40, "predicted_demand": 7, "status": "Excess Stock" }
  ]
}
```

### Status codes

| Code | When |
|---|---|
| 200 | Success. |
| 400 | Missing, invalid or out-of-range input (quantities must be 0-100000). |
| 404 | Unknown product or route. |
| 503 | The model has not been trained yet. |
| 500 | Unexpected server error. |

## Calling it from Node.js

```js
const response = await fetch("http://127.0.0.1:5001/predict", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ product_name: "Chocolate Cake", current_stock: 10 }),
});

if (!response.ok) {
  const { error } = await response.json();
  throw new Error(error);
}

const result = await response.json();
```

Both services must be running during local integration testing. The backend should send `Product.stock` as `current_stock`. Once orders are stored in MongoDB, it can also send the last 7 days of sales as `recent_sales` so predictions follow live data.

## Limitations

- A prediction is an estimate, not a guaranteed sales figure. Its quality depends on the amount and quality of the history.
- Recorded sales are not the same as demand: on days a product sold out, customers may have wanted more than was sold.
- The model has no knowledge of holidays, promotions or weather.
- A forecast several days ahead feeds each predicted day back in as history, so errors can build up towards day 14.
- The stock rule is deliberately simple. A real reorder decision would also allow for safety stock, lead time and expected waste.

## Not done yet

- The Node.js backend does not call this API yet. The Express routes are still to be written by the backend team.
- The dashboard does not show predictions yet.
- Sales history is read from the CSV file, not from MongoDB.
