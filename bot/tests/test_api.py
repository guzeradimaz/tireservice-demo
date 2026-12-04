from fastapi.testclient import TestClient

from tireservice_bot.api import create_app


def test_health_quote_load(cfg, repo):
    api = TestClient(create_app(cfg, repo))
    assert api.get("/api/health").json()["ok"]
    assert api.get("/api/config").json()["business"]["phone"] == cfg.phone
    q = api.post("/api/quote", json={"vehicle": "car", "radius": 17, "job": "swap"}).json()
    assert q["total"] == 62 and q["from"]
    assert api.post("/api/quote", json={"vehicle": "car", "radius": 99, "job": "swap"}).status_code == 422
    ld = api.get("/api/load").json()
    assert ld["points"]["rybalko"]["level"] == "high" and ld["best_time"] == "до 10:00"
    repo.set_load("rybalko", "mid")
    assert api.get("/api/load").json()["points"]["rybalko"]["label"] == "средняя"


def test_no_own_booking_endpoint(cfg, repo):
    api = TestClient(create_app(cfg, repo))
    assert api.post("/api/bookings", json={}).status_code in (404, 405)
