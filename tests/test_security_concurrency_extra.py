"""Independent coverage for invariants beyond the course suite."""

import asyncio
import json
import threading
import time

from helpers import ADDRESS, place, signup, staff_headers


def test_role_spoofing_and_staff_cannot_place_customer_orders(client):
    response = client.post("/auth/register", json={
        "username": "sara", "password": "chai-lover-99", "role": "staff"})
    assert response.status_code == 201
    assert response.json()["role"] == "customer"
    staff = staff_headers(client)
    response = client.post("/orders", headers=staff, json={
        "items": [{"dish_id": 1}], "address": ADDRESS})
    assert response.status_code == 403


def test_foreign_order_stream_is_denied_before_stream_headers(client):
    sara, ali = signup(client, "sara"), signup(client, "ali")
    order_id = place(client, sara, {1: 1}).json()["id"]
    with client.stream("GET", f"/orders/{order_id}/events", headers=ali) as response:
        assert response.status_code == 404
        assert not response.headers["content-type"].startswith("text/event-stream")


def test_two_overlapping_batches_share_stove_limit(client, monkeypatch):
    from app import kitchen

    active = 0
    peak = 0

    async def paid(_order_id, _total):
        return "PAY-OK"

    async def cook(_order_id):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.2)
        active -= 1

    async def dry(_client):
        return 30

    monkeypatch.setattr(kitchen, "take_payment", paid)
    monkeypatch.setattr(kitchen, "cook_dish", cook)
    monkeypatch.setattr(kitchen, "delivery_minutes", dry)
    sara = signup(client, "sara")
    ids = [place(client, sara, {1: 1}).json()["id"] for _ in range(6)]
    claimed = kitchen.claim_waiting_orders()

    async def run():
        await asyncio.gather(kitchen.process_all(claimed[:3], None),
                             kitchen.process_all(claimed[3:], None))

    asyncio.run(run())
    assert peak == 2
    assert all(client.get(f"/orders/{order_id}", headers=sara).json()["status"] == "delivered"
               for order_id in ids)


def test_complete_customer_staff_journey(client):
    sara = signup(client, "sara")
    order_id = place(client, sara, {1: 2, 7: 1}).json()["id"]
    assert client.get("/orders", headers=sara).json()[0]["id"] == order_id
    staff = staff_headers(client)
    assert client.post("/kitchen/cook", headers=staff).json() == {"waiting": 1}
    with client.stream("GET", f"/orders/{order_id}/events", headers=sara) as response:
        assert response.status_code == 200
        events = [json.loads(line[5:]) for line in response.read().decode().splitlines()
                  if line.startswith("data:")]
    assert events[-1]["status"] == "delivered"
    assert client.get(f"/orders/{order_id}", headers=sara).json()["total"] == 1360
    report = client.get("/reports/sales", headers=staff).json()
    assert report["revenue"] == 1360 and report["best_seller"] == "Chai"


def test_rapid_committed_statuses_are_streamed_in_order(client):
    from app.kitchen import set_status

    sara = signup(client, "sara")
    order_id = place(client, sara, {1: 1}).json()["id"]

    def advance():
        time.sleep(0.1)
        for status in ("paying", "paid", "cooking", "delivered"):
            set_status(order_id, status, 30 if status == "delivered" else None)

    thread = threading.Thread(target=advance)
    thread.start()
    with client.stream("GET", f"/orders/{order_id}/events", headers=sara) as response:
        events = [json.loads(line[5:]) for line in response.read().decode().splitlines()
                  if line.startswith("data:")]
    thread.join()
    assert [event["status"] for event in events] == [
        "placed", "paying", "paid", "cooking", "delivered"]


def test_concurrent_claim_and_cancel_have_one_winner(client):
    from app.kitchen import claim_waiting_orders

    sara = signup(client, "sara")
    order_id = place(client, sara, {1: 1}).json()["id"]
    barrier = threading.Barrier(2)
    outcomes = {}

    def claim():
        barrier.wait()
        outcomes["claimed"] = claim_waiting_orders()

    def cancel():
        barrier.wait()
        outcomes["cancel"] = client.post(f"/orders/{order_id}/cancel", headers=sara).status_code

    first = threading.Thread(target=claim)
    second = threading.Thread(target=cancel)
    first.start(); second.start()
    first.join(); second.join()
    status = client.get(f"/orders/{order_id}", headers=sara).json()["status"]
    assert (outcomes["cancel"], outcomes["claimed"], status) in [
        (200, [], "cancelled"), (409, [(order_id, 80)], "paying")]


def test_rejected_order_does_not_save_partial_items(client):
    from sqlmodel import Session, select
    from app.database import engine
    from app.models import Order, OrderItem

    sara = signup(client, "rollback_customer")
    body = {"items": [{"dish_id": 1}, {"dish_id": 999}],
            "address": "House 12, Demo Karachi"}
    assert client.post("/orders", headers=sara, json=body).status_code == 400
    with Session(engine) as session:
        assert session.exec(select(Order)).all() == []
        assert session.exec(select(OrderItem)).all() == []
