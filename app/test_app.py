import os
import tempfile
import pytest
from app import create_app

@pytest.fixture()
def client():
    with tempfile.TemporaryDirectory() as d:
        db_path = os.path.join(d, "test.db")
        app = create_app({"TESTING": True, "DB_PATH": db_path})
        with app.test_client() as client:
            yield client

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"

def test_movies(client):
    r = client.get("/api/movies")
    assert r.status_code == 200
    movies = r.get_json()
    assert isinstance(movies, list)
    assert len(movies) >= 1
    assert "id" in movies[0]
    assert "seats_left" in movies[0]

def test_booking_flow(client):
    movies = client.get("/api/movies").get_json()
    movie_id = movies[0]["id"]

    r = client.post("/api/bookings", json={"movie_id": movie_id, "name": "Timur", "seats": 2})
    assert r.status_code == 201
    data = r.get_json()
    assert data["movie_id"] == movie_id
    assert data["name"] == "Timur"
    assert data["seats"] == 2

    movies2 = client.get("/api/movies").get_json()
    m2 = [m for m in movies2 if m["id"] == movie_id][0]
    assert m2["seats_left"] == movies[0]["seats_left"] - 2

def test_booking_validation(client):
    r = client.post("/api/bookings", json={"movie_id": "x", "name": "A", "seats": 1})
    assert r.status_code == 400
    r = client.post("/api/bookings", json={"movie_id": 1, "name": "", "seats": 1})
    assert r.status_code == 400
    r = client.post("/api/bookings", json={"movie_id": 1, "name": "A", "seats": 0})
    assert r.status_code == 400
