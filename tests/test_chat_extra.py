"""Order-room message isolation and validation."""

from helpers import place, signup, staff_headers


def test_order_chat_is_private_and_persistent(client):
    sara = signup(client, "chat_sara")
    ali = signup(client, "chat_ali")
    order_id = place(client, sara, {1: 1}).json()["id"]
    other_id = place(client, ali, {2: 1}).json()["id"]
    path = f"/orders/{order_id}/chat"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=ali).status_code == 404
    assert client.post(path, headers=ali, json={"body": "hi"}).status_code == 404
    first = client.post(path, headers=sara, json={"body": "  Hello kitchen  "})
    assert first.status_code == 201 and first.json()["body"] == "Hello kitchen"
    assert "user_id" not in first.json()
    staff = staff_headers(client)
    second = client.post(path, headers=staff, json={"body": "Cooking soon"})
    assert second.status_code == 201 and second.json()["sender_role"] == "staff"
    assert [row["body"] for row in client.get(path, headers=sara).json()] == [
        "Hello kitchen", "Cooking soon"]
    assert [row["body"] for row in client.get(path, headers=sara,
                                               params={"after": first.json()["id"]}).json()] == ["Cooking soon"]
    assert client.get(f"/orders/{other_id}/chat", headers=sara).status_code == 404


def test_order_chat_rejects_bad_content(client):
    sara = signup(client, "chat_content")
    order_id = place(client, sara, {1: 1}).json()["id"]
    path = f"/orders/{order_id}/chat"
    for body in ["", "  ", "x" * 501]:
        assert client.post(path, headers=sara, json={"body": body}).status_code == 422
    assert client.get(path, headers=sara, params={"after": -1}).status_code == 422
