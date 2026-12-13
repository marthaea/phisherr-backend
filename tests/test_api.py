import json
from pathlib import Path

import pytest

from api.index import app
from phisherr.model import MODEL_CARD_PATH


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_health(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["model_loaded"] is True


def test_predict_post(client):
    response = client.post("/api/predict", json={"url": "https://github.com/marthaea"})
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "success"
    assert data["label"] in {"phishing", "legitimate"}
    assert 0 <= data["phishing_probability"] <= 1
    assert set(data["features"]) and data["url"] == "https://github.com/marthaea"


def test_predict_get(client):
    response = client.get("/api/predict?url=example.com")
    assert response.status_code == 200
    assert response.get_json()["status"] == "success"


def test_obvious_phishing_and_legitimate_examples(client):
    phishing = client.post(
        "/api/predict", json={"url": "http://192.168.4.20/banking/signin.php"}
    ).get_json()
    legitimate = client.post(
        "/api/predict", json={"url": "https://www.bbc.com/news/world-africa-12345678"}
    ).get_json()
    assert phishing["label"] == "phishing"
    assert legitimate["label"] == "legitimate"


def test_missing_url_is_a_400(client):
    assert client.post("/api/predict", json={}).status_code == 400
    assert client.post("/api/predict", data="not json").status_code == 400
    assert client.get("/api/predict").status_code == 400


def test_bad_url_is_a_400_without_internal_details(client):
    response = client.post("/api/predict", json={"url": "ftp://example.com"})
    assert response.status_code == 400
    assert "traceback" not in json.dumps(response.get_json()).lower()


def test_cors_headers(client):
    response = client.open("/api/predict", method="OPTIONS")
    assert response.status_code == 204
    assert response.headers["Access-Control-Allow-Origin"] == "*"


def test_model_card_matches_requirements():
    card = json.loads(MODEL_CARD_PATH.read_text())
    pins = dict(
        line.strip().split("==")
        for line in (Path(__file__).resolve().parent.parent / "requirements.txt").read_text().splitlines()
        if "==" in line
    )
    assert card["scikit_learn"] == pins["scikit-learn"]
