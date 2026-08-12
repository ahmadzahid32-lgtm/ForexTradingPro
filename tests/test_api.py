from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["app"] == "Forex Trading Pro"
    assert data["version"] == "11.0.1"


def test_health():
    response = client.get("/api/health")

    assert response.status_code == 200

    data = response.json()

    assert "api" in data
    assert "mt5_connected" in data


def test_gold():
    response = client.get("/api/gold")

    assert response.status_code == 200

    data = response.json()

    assert "symbol" in data
    assert "bid" in data
    assert "ask" in data