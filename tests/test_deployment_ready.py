"""Deployment regression tests; the original course files remain unchanged."""
from helpers import place, signup
from app.config import Settings
from app.routers.orders import status_snapshot, committed_events
from app.kitchen import set_status


def test_postgres_connection_string():
    settings = Settings(database_url="postgresql://demo:fake@localhost/demo",
                        secret_key="a" * 32, staff_password="example-password")
    assert settings.database_url.startswith("postgresql+psycopg://")


def test_committed_events_survive_without_local_subscriber(client):
    headers = signup(client, "deploy_test")
    order_id = place(client, headers, {1: 1}).json()["id"]
    snapshot, marker = status_snapshot(order_id)
    assert snapshot.status == "placed"
    for status in ["paying", "paid", "cooking", "delivered"]:
        set_status(order_id, status, 30 if status == "delivered" else None)
    events = committed_events(order_id, marker)
    assert [event.status for _, event in events] == ["paying", "paid", "cooking", "delivered"]
    assert events[-1][1].delivery_minutes == 30
    latest, latest_marker = status_snapshot(order_id)
    assert latest.status == "delivered"
    assert committed_events(order_id, latest_marker) == []
