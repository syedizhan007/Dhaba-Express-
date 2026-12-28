"""Staff menu extension without changes to the course test suite."""

from helpers import signup, staff_headers


def test_staff_menu_create_edit_and_availability(client):
    customer = signup(client, "menu_customer")
    payload = {"name": "Demo Samosa", "price": 120, "spicy": True}
    assert client.post("/staff/menu", json=payload).status_code == 401
    assert client.post("/staff/menu", headers=customer, json=payload).status_code == 403
    staff = staff_headers(client)
    created = client.post("/staff/menu", headers=staff, json=payload)
    assert created.status_code == 201
    dish_id = created.json()["id"]
    assert created.json()["available"] is True
    assert client.get("/staff/menu", headers=staff).status_code == 200
    assert any(dish["id"] == dish_id for dish in client.get("/menu").json())

    edited = client.patch(f"/staff/menu/{dish_id}", headers=staff,
                          json={"price": 140, "available": False})
    assert edited.status_code == 200
    assert edited.json()["price"] == 140
    assert edited.json()["available"] is False
    assert all(dish["id"] != dish_id for dish in client.get("/menu").json())
    assert client.get(f"/menu/{dish_id}").status_code == 404


def test_staff_menu_rejects_duplicates_and_bad_patches(client):
    staff = staff_headers(client)
    assert client.post("/staff/menu", headers=staff,
                       json={"name": "Chai", "price": 70}).status_code == 409
    assert client.post("/staff/menu", headers=staff,
                       json={"name": "chai", "price": 70}).status_code == 409
    assert client.post("/staff/menu", headers=staff,
                       json={"name": "X", "price": 0}).status_code == 422
    assert client.patch("/staff/menu/1", headers=staff, json={}).status_code == 422
    assert client.patch("/staff/menu/1", headers=staff,
                        json={"available": None}).status_code == 422
    assert client.patch("/staff/menu/999", headers=staff,
                        json={"available": False}).status_code == 404
