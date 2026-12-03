import pytest

from app import create_app


@pytest.fixture
def client(forecaster):
    return create_app(forecaster=forecaster).test_client()


def test_home_reports_the_service_is_running(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.get_json() == {
        "message": "AI Inventory Forecasting API is running"
    }


def test_products_lists_what_can_be_forecast(client):
    response = client.get("/products")

    assert response.get_json() == {"products": ["Product A", "Product B"]}


def test_predict_defaults_to_the_day_after_the_sales_history(client):
    response = client.post("/predict", json={"product_name": "Product A"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["product_name"] == "Product A"
    assert body["forecast_date"] == "2026-03-16"
    assert abs(body["predicted_demand"] - 20) <= 2
    assert "status" not in body


def test_predict_can_look_a_few_days_ahead(client):
    response = client.post(
        "/predict", json={"product_name": "Product A", "date": "2026-03-18"}
    )
    body = response.get_json()

    assert body["forecast_date"] == "2026-03-18"
    assert abs(body["predicted_demand"] - 30) <= 3


def test_predict_uses_recent_sales_sent_by_the_backend(client):
    response = client.post(
        "/predict",
        json={
            "product_name": "Product B",
            "date": "2026-06-01",
            "recent_sales": [100, 110, 120, 130, 140, 150, 160],
        },
    )
    body = response.get_json()

    assert response.status_code == 200
    assert body["forecast_date"] == "2026-06-01"
    assert abs(body["predicted_demand"] - 100) <= 4


def test_predict_adds_stock_status_when_stock_is_given(client):
    response = client.post(
        "/predict", json={"product_name": "Product A", "current_stock": 5}
    )
    body = response.get_json()

    assert body["current_stock"] == 5
    assert body["status"] == "Low Stock"


@pytest.mark.parametrize(
    "payload, mentions",
    [
        ({}, "product_name"),
        ({"product_name": ""}, "product_name"),
        ({"product_name": 42}, "product_name"),
        ({"product_name": "Product A", "date": "16/03/2026"}, "date"),
        ({"product_name": "Product A", "date": "2026-03-15"}, "date"),
        ({"product_name": "Product A", "date": "2027-01-01"}, "date"),
        ({"product_name": "Product A", "current_stock": -1}, "current_stock"),
        ({"product_name": "Product A", "current_stock": "ten"}, "current_stock"),
        ({"product_name": "Product A", "current_stock": True}, "current_stock"),
        (
            {"product_name": "Product A", "recent_sales": [1, 2, 3, 4, 5, 6, 7]},
            "date",
        ),
        (
            {
                "product_name": "Product A",
                "date": "2026-06-01",
                "recent_sales": [1, 2, 3],
            },
            "recent_sales",
        ),
        (
            {
                "product_name": "Product A",
                "date": "2026-06-01",
                "recent_sales": [1, 2, 3, 4, 5, 6, -7],
            },
            "recent_sales",
        ),
        (
            {
                "product_name": "Product A",
                "date": "2026-06-01",
                "recent_sales": [1, 2, 3, 4, 5, 6, "x"],
            },
            "recent_sales",
        ),
        (
            {
                "product_name": "Product A",
                "date": "2026-06-01",
                "recent_sales": "1,2,3,4,5,6,7",
            },
            "recent_sales",
        ),
    ],
)
def test_predict_rejects_invalid_input_with_a_clear_error(client, payload, mentions):
    response = client.post("/predict", json=payload)

    assert response.status_code == 400
    assert mentions in response.get_json()["error"]


def test_predict_rejects_a_body_that_is_not_json(client):
    response = client.post("/predict", data="product_name=Bread")

    assert response.status_code == 400
    assert "JSON" in response.get_json()["error"]


def test_predict_rejects_a_json_list(client):
    response = client.post("/predict", json=["Product A"])

    assert response.status_code == 400


def test_predict_returns_404_for_a_product_the_model_has_never_seen(client):
    response = client.post("/predict", json={"product_name": "Croissant"})

    assert response.status_code == 404
    assert "Croissant" in response.get_json()["error"]


def test_forecast_returns_one_entry_per_requested_day(client):
    response = client.get("/forecast?product_name=Product A&days=3")
    body = response.get_json()

    assert response.status_code == 200
    assert body["product_name"] == "Product A"
    assert [day["date"] for day in body["forecast"]] == [
        "2026-03-16",
        "2026-03-17",
        "2026-03-18",
    ]


@pytest.mark.parametrize("days", ["0", "15", "abc", "-2", "1.5"])
def test_forecast_rejects_days_outside_one_to_fourteen(client, days):
    response = client.get(f"/forecast?product_name=Product A&days={days}")

    assert response.status_code == 400
    assert "days" in response.get_json()["error"]


def test_forecast_requires_a_product_name(client):
    response = client.get("/forecast?days=3")

    assert response.status_code == 400


def test_stock_analysis_labels_each_product(client):
    response = client.post(
        "/stock-analysis",
        json={
            "items": [
                {"product_name": "Product A", "current_stock": 5},
                {"product_name": "Product B", "current_stock": 1000},
            ]
        },
    )
    body = response.get_json()

    assert response.status_code == 200
    assert body["forecast_date"] == "2026-03-16"
    assert [(row["product_name"], row["status"]) for row in body["items"]] == [
        ("Product A", "Low Stock"),
        ("Product B", "Excess Stock"),
    ]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"items": []},
        {"items": "Product A"},
        {"items": [{"product_name": "Product A"}]},
        {"items": [{"product_name": "Product A", "current_stock": -3}]},
    ],
)
def test_stock_analysis_rejects_invalid_items(client, payload):
    response = client.post("/stock-analysis", json=payload)

    assert response.status_code == 400


def test_unknown_route_answers_in_json(client):
    response = client.get("/nope")

    assert response.status_code == 404
    assert "error" in response.get_json()


def test_api_explains_when_the_model_has_not_been_trained(tmp_path):
    app = create_app(
        model_path=tmp_path / "missing.pkl", data_path=tmp_path / "missing.csv"
    )

    response = app.test_client().post("/predict", json={"product_name": "Product A"})

    assert response.status_code == 503
    assert "train" in response.get_json()["error"]


def test_home_still_answers_when_the_model_has_not_been_trained(tmp_path):
    app = create_app(
        model_path=tmp_path / "missing.pkl", data_path=tmp_path / "missing.csv"
    )

    assert app.test_client().get("/").status_code == 200
