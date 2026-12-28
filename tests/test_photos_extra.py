"""Photo validation and storage without a writable serverless filesystem."""

from io import BytesIO

from PIL import Image
from helpers import signup, staff_headers


def sample_png() -> bytes:
    output = BytesIO()
    Image.new("RGB", (8, 8), "red").save(output, format="PNG")
    return output.getvalue()


def test_photo_requires_staff_and_serves_valid_image(client):
    customer = signup(client, "photo_customer")
    data = {"file": ("photo.png", sample_png(), "image/png")}
    assert client.post("/staff/menu/1/photo", files=data).status_code == 401
    assert client.post("/staff/menu/1/photo", headers=customer, files=data).status_code == 403
    staff = staff_headers(client)
    response = client.post("/staff/menu/1/photo", headers=staff, files=data)
    assert response.status_code == 201
    shown = client.get("/menu/1/photo")
    assert shown.status_code == 200
    assert shown.headers["content-type"].startswith("image/")
    assert shown.headers["X-Content-Type-Options"] == "nosniff"
    with Image.open(BytesIO(shown.content)) as image:
        assert image.size == (8, 8)
    assert client.get("/menu/1").json() == {"id": 1, "name": "Chai", "price": 80, "spicy": False}


def test_photo_rejects_mismatch_invalid_and_oversize(client):
    staff = staff_headers(client)
    assert client.post("/staff/menu/1/photo", headers=staff, files={
        "file": ("fake.png", b"not an image", "image/png")}).status_code == 422
    assert client.post("/staff/menu/1/photo", headers=staff, files={
        "file": ("wrong.jpg", sample_png(), "image/jpeg")}).status_code == 422
    assert client.post("/staff/menu/1/photo", headers=staff, files={
        "file": ("large.png", b"x" * 1_000_001, "image/png")}).status_code == 413
    assert client.post("/staff/menu/999/photo", headers=staff, files={
        "file": ("ok.png", sample_png(), "image/png")}).status_code == 404


def test_unavailable_photo_is_hidden_from_public(client):
    staff = staff_headers(client)
    assert client.post("/staff/menu/8/photo", headers=staff, files={
        "file": ("ok.png", sample_png(), "image/png")}).status_code == 201
    assert client.get("/menu/8/photo").status_code == 404
    assert client.get("/staff/menu/8/photo", headers=staff).status_code == 200


def test_client_filename_cannot_select_a_storage_path(client):
    staff = staff_headers(client)
    response = client.post("/staff/menu/1/photo", headers=staff, files={
        "file": ("../../secret.png", sample_png(), "image/png")})
    assert response.status_code == 201
    assert response.json() == {"photo_url": "/menu/1/photo"}
