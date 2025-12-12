import os
import sqlite3
from datetime import datetime
from flask import Flask, jsonify, render_template, request

def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)

    if test_config:
        app.config.update(test_config)

    db_path = app.config.get("DB_PATH") or os.getenv("DB_PATH") or "/data/cinema.db"
    app.config["DB_PATH"] = db_path

    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    def get_conn():
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def init_db():
        conn = get_conn()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                hall TEXT NOT NULL,
                seats_total INTEGER NOT NULL,
                seats_left INTEGER NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                seats INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(movie_id) REFERENCES movies(id) ON DELETE CASCADE
            );
            """
        )

        cur = conn.execute("SELECT COUNT(*) AS c FROM movies;")
        if cur.fetchone()["c"] == 0:
            seed = [
                ("Interstellar", "2026-01-10 18:30", "Hall A", 40, 40),
                ("Dune",         "2026-01-10 20:45", "Hall B", 30, 30),
                ("Inception",    "2026-01-11 17:00", "Hall A", 40, 40),
            ]
            conn.executemany(
                "INSERT INTO movies (title, starts_at, hall, seats_total, seats_left) VALUES (?, ?, ?, ?, ?);",
                seed,
            )
        conn.commit()
        conn.close()

    init_db()

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/")
    def index():
        conn = get_conn()
        movies = conn.execute(
            "SELECT id, title, starts_at, hall, seats_total, seats_left FROM movies ORDER BY starts_at ASC;"
        ).fetchall()
        conn.close()
        return render_template("index.html", movies=movies)

    @app.get("/api/movies")
    def api_movies():
        conn = get_conn()
        movies = conn.execute(
            "SELECT id, title, starts_at, hall, seats_total, seats_left FROM movies ORDER BY starts_at ASC;"
        ).fetchall()
        conn.close()
        return jsonify([dict(m) for m in movies])

    @app.post("/api/bookings")
    def api_bookings():
        payload = request.get_json(silent=True) or {}
        movie_id = payload.get("movie_id")
        name = (payload.get("name") or "").strip()
        seats = payload.get("seats")

        if not isinstance(movie_id, int):
            return jsonify(error="movie_id must be int"), 400
        if not name or len(name) > 60:
            return jsonify(error="name is required (max 60 chars)"), 400
        if not isinstance(seats, int) or seats < 1 or seats > 10:
            return jsonify(error="seats must be int in [1..10]"), 400

        conn = get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute(
                "SELECT id, seats_left FROM movies WHERE id = ?;", (movie_id,)
            ).fetchone()
            if row is None:
                conn.execute("ROLLBACK;")
                return jsonify(error="movie not found"), 404

            if row["seats_left"] < seats:
                conn.execute("ROLLBACK;")
                return jsonify(error="not enough seats"), 409

            conn.execute(
                "UPDATE movies SET seats_left = seats_left - ? WHERE id = ?;",
                (seats, movie_id),
            )
            created_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
            cur = conn.execute(
                "INSERT INTO bookings (movie_id, name, seats, created_at) VALUES (?, ?, ?, ?);",
                (movie_id, name, seats, created_at),
            )
            booking_id = cur.lastrowid
            conn.commit()
        except sqlite3.Error:
            try:
                conn.execute("ROLLBACK;")
            except Exception:
                pass
            return jsonify(error="db error"), 500
        finally:
            conn.close()

        return jsonify(id=booking_id, movie_id=movie_id, name=name, seats=seats, created_at=created_at), 201

    return app



if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
