"""Persistent login lockout regression coverage."""

from datetime import UTC, datetime, timedelta

from helpers import signup
from app import security


def test_five_failures_lock_for_one_minute_then_reset(client, monkeypatch):
    signup(client, "lock_customer")
    current = [datetime(2026, 1, 1, tzinfo=UTC)]
    monkeypatch.setattr(security, "lockout_now", lambda: current[0])
    wrong = {"username": "lock_customer", "password": "wrong-password"}
    valid = {"username": "lock_customer", "password": "chai-lover-99"}
    for _ in range(5):
        response = client.post("/auth/token", data=wrong)
        assert response.status_code == 401
        assert response.json() == {"detail": "Incorrect username or password"}
    assert client.post("/auth/token", data=valid).status_code == 401
    current[0] += timedelta(seconds=61)
    assert client.post("/auth/token", data=valid).status_code == 200
    assert client.post("/auth/token", data=wrong).status_code == 401
    assert client.post("/auth/token", data=valid).status_code == 200


def test_unknown_username_has_same_failure_response(client):
    response = client.post("/auth/token", data={"username": "unknown_user", "password": "wrong-password"})
    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect username or password"}
    assert response.headers["WWW-Authenticate"] == "Bearer"
