"""End-to-end smoke tests on a small throw-away catalog.   Run:  pytest -q"""
import os
import subprocess
import sys
import tempfile

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def client():
    tmp = tempfile.mkdtemp()
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp}/test.db"
    subprocess.run([sys.executable, "-m", "app.seed", "--count", "4000", "--users", "60", "--reset"],
                   cwd=BACKEND, check=True, env=os.environ.copy(), capture_output=True)
    sys.path.insert(0, BACKEND)
    from fastapi.testclient import TestClient
    from app.main import app
    return TestClient(app)


def test_taxonomy_is_valid():
    sys.path.insert(0, BACKEND)
    from app.taxonomy import validate
    assert validate() > 100


def test_catalog_has_image_urls(client):
    items = client.get("/api/products?limit=50").json()["items"]
    assert len(items) == 50 and all(p["image"].startswith("http") for p in items)
    assert all(p["mrp"] >= p["price"] > 0 for p in items)


def test_pagination_does_not_repeat(client):
    a = client.get("/api/products?category=fashion&limit=20&offset=0").json()
    b = client.get("/api/products?category=fashion&limit=20&offset=20").json()
    assert a["has_more"] and not ({p["id"] for p in a["items"]} & {p["id"] for p in b["items"]})


def test_fulltext_search_and_filters(client):
    r = client.get("/api/products?q=wireless+mouse&max_price=3000").json()["items"]
    assert r and all("mouse" in (p["name"] + p["tags"]).lower() and p["price"] <= 3000 for p in r)
    assert client.get("/api/products?q=zzzzqqq").json()["items"] == []
    assert client.get("/api/products?q=%22%27;DROP+TABLE+products;--").status_code == 200  # injection-safe


def test_facets_and_suggest(client):
    assert len(client.get("/api/categories").json()) == 12
    assert client.get("/api/subcategories?category=electronics").json()
    assert "Smartwatch" in client.get("/api/suggest?q=smartw").json()


def test_recommendations_all_users(client):
    for u in (1, 2, 3, 10):
        for path in ("", "/cross-sell", "/upsell"):
            r = client.get(f"/api/recommendations/{u}{path}")
            assert r.status_code == 200 and len(r.json()) > 0


def test_realtime_learning(client):
    pid = client.get("/api/products?q=treadmill&limit=1").json()["items"][0]["id"]
    for et in ("view", "cart"):
        assert client.post("/api/events", json={"user_id": 3, "product_id": pid, "event_type": et}).status_code == 200
    subs = [p["subcategory"] for p in client.get("/api/recommendations/3?limit=8").json()]
    assert {"Treadmill", "Running Shoes", "Dumbbell Set", "Yoga Mat", "Gym Bag"} & set(subs)


def test_chatbot(client):
    r = client.post("/api/chat", json={"user_id": 1, "message": "phones under 20000"}).json()
    assert r["products"] and all(p["price"] <= 20000 for p in r["products"])


def test_checkout_and_decline(client):
    p = client.get("/api/products?in_stock=true&limit=1").json()["items"][0]
    body = {"user_id": 1, "items": [{"product_id": p["id"], "qty": 1}], "method": "card",
            "address": "12 Anna Salai, Chennai", "card_number": "4242 4242 4242 4242", "card_expiry": "12/40", "card_cvv": "123"}
    assert client.post("/api/payments/checkout", json=body).status_code == 200
    body["card_number"] = "4000 0000 0000 0002"
    assert client.post("/api/payments/checkout", json=body).status_code == 402
    assert client.get("/api/orders/1").json()


def test_generated_product_image(client):
    r = client.get("/api/products/1/image.svg")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml")
    assert r.text.startswith("<svg") and "</svg>" in r.text
    # unknown id still returns a valid image instead of an error
    assert client.get("/api/products/99999999/image.svg").status_code == 200
    # every product type in the taxonomy has its own icon
    from app.images import TYPE_EMOJI
    from app.taxonomy import ALL_TYPES
    missing = [t[1] for t in ALL_TYPES if t[1] not in TYPE_EMOJI]
    assert not missing, missing


def test_real_photo_endpoint(client, tmp_path, monkeypatch):
    import app.main as m
    monkeypatch.setattr(m, "PHOTO_DIR", tmp_path)
    (tmp_path / "smartwatch.jpg").write_bytes(b"\xff\xd8\xff\xe0fakejpeg")
    r = client.get("/api/photos/smartwatch")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert client.get("/api/photos/laptop").status_code == 404          # no file -> UI falls back
    assert client.get("/api/photos/..%2Fsecret").status_code in (404, 422)  # slug is validated
