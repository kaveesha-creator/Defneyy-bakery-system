"""Clean the sales records and turn them into model features."""

import pandas as pd

REQUIRED_COLUMNS = ["date", "product_name", "quantity_sold"]
TARGET_COLUMN = "quantity_sold"
HISTORY_DAYS = 7

# The model is trained and queried with the features in exactly this order.
FEATURE_COLUMNS = [
    "product_code",
    "day_of_week",
    "is_weekend",
    "day_of_month",
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "rolling_mean_7",
]


def load_sales_data(path) -> pd.DataFrame:
    return clean_sales_data(pd.read_csv(path))


def clean_sales_data(raw: pd.DataFrame) -> pd.DataFrame:
    missing = [column for column in REQUIRED_COLUMNS if column not in raw.columns]
    if missing:
        raise ValueError(
            f"Sales data is missing required column(s): {', '.join(missing)}"
        )

    data = raw.drop_duplicates().copy()
    data["date"] = pd.to_datetime(data["date"])
    # A row without a date, product or sales figure cannot be used for training.
    data = data.dropna(subset=REQUIRED_COLUMNS)

    if (data[TARGET_COLUMN] < 0).any():
        raise ValueError("Sales data contains negative quantity_sold values")

    return data.sort_values(["product_name", "date"]).reset_index(drop=True)


def daily_sales_by_product(data: pd.DataFrame) -> dict[str, pd.Series]:
    """One series per product with a value for every calendar day.

    Days with no record stay empty (NaN) so a gap is never mistaken for
    "yesterday".
    """
    series = {}
    for product_name, group in data.groupby("product_name"):
        daily = group.groupby("date")[TARGET_COLUMN].sum()
        full_range = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
        series[product_name] = daily.reindex(full_range)
    return series


def build_feature_row(product_code: int, forecast_date, recent_sales) -> list:
    """Features for one product on one day, in FEATURE_COLUMNS order.

    recent_sales holds the daily sales before forecast_date, oldest first.
    Only the latest seven values are used.
    """
    if len(recent_sales) < HISTORY_DAYS:
        raise ValueError(
            f"recent_sales needs at least {HISTORY_DAYS} days of sales, "
            f"got {len(recent_sales)}"
        )

    week = [float(value) for value in recent_sales[-HISTORY_DAYS:]]
    date = pd.Timestamp(forecast_date)

    return [
        product_code,
        date.weekday(),
        int(date.weekday() >= 5),
        date.day,
        week[-1],
        week[-2],
        week[-3],
        week[-7],
        sum(week) / HISTORY_DAYS,
    ]


def build_training_frame(data: pd.DataFrame, product_codes: dict) -> pd.DataFrame:
    """One row per product per day: the features and the sales to predict.

    Features only ever look backwards in time, and only at the same product.
    """
    rows = []
    for product_name, daily in daily_sales_by_product(data).items():
        product_code = product_codes[product_name]
        values = daily.to_list()

        for position in range(HISTORY_DAYS, len(values)):
            previous_week = values[position - HISTORY_DAYS : position]
            target = values[position]
            if pd.isna(target) or any(pd.isna(value) for value in previous_week):
                continue

            date = daily.index[position]
            features = build_feature_row(product_code, date, previous_week)
            rows.append([date, product_name, *features, target])

    columns = ["date", "product_name", *FEATURE_COLUMNS, TARGET_COLUMN]
    frame = pd.DataFrame(rows, columns=columns)
    return frame.sort_values(["date", "product_code"]).reset_index(drop=True)
