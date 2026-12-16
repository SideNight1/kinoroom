"""Flask backend for the KADR educational movie-catalog project."""
from __future__ import annotations

import os
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
POSTER_THEME_BY_GENRE = {
    "Драма": "poster-amber",
    "Фантастика": "poster-blue",
    "Мелодрама": "poster-rose",
    "Приключения": "poster-green",
    "Комедия": "poster-orange",
}


def get_db() -> sqlite3.Connection:
    """Return one SQLite connection per request, with named row access."""
    if "db" not in g:
        database_path = Path(current_app.config["DATABASE"])
        database_path.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(database_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error: BaseException | None = None) -> None:
    database = g.pop("db", None)
    if database is not None:
        database.close()


def initialize_database(app: Flask) -> None:
    """Create tables and insert the example catalog once, on first launch."""
    database_path = Path(app.config["DATABASE"])
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.executescript((DATABASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        movie_count = connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0]
        if movie_count == 0:
            connection.executescript((DATABASE_DIR / "seed.sql").read_text(encoding="utf-8"))
        connection.commit()
    finally:
        connection.close()


def get_movie_or_404(movie_id: int) -> sqlite3.Row:
    """Look up a movie by its GET path id or return a proper 404 response."""
    movie = get_db().execute(
        """SELECT m.*, g.name AS genre_name
           FROM movies AS m JOIN genres AS g ON g.id = m.genre_id
           WHERE m.id = ?""",
        (movie_id,),
    ).fetchone()
    if movie is None:
        abort(404)
    return movie


def get_genres() -> list[sqlite3.Row]:
    return get_db().execute("SELECT id, name FROM genres ORDER BY name").fetchall()


def validate_movie_form(form: Any) -> tuple[dict[str, str], dict[str, str]]:
    """Validate untrusted POST values on the server and return errors + normalized values."""
    values = {
        "title": form.get("title", "").strip(),
        "synopsis": form.get("synopsis", "").strip(),
        "release_year": form.get("release_year", "").strip(),
        "duration_minutes": form.get("duration_minutes", "").strip(),
        "rating": form.get("rating", "").strip().replace(",", "."),
        "genre_id": form.get("genre_id", "").strip(),
    }
    errors: dict[str, str] = {}

    if not values["title"]:
        errors["title"] = "Укажи название фильма."
    elif len(values["title"]) < 2 or len(values["title"]) > 100:
        errors["title"] = "Название должно быть длиной от 2 до 100 символов."

    if not values["synopsis"]:
        errors["synopsis"] = "Добавь краткое описание фильма."
    elif len(values["synopsis"]) < 10 or len(values["synopsis"]) > 700:
        errors["synopsis"] = "Описание должно быть длиной от 10 до 700 символов."

    try:
        year = int(values["release_year"])
        if not 1888 <= year <= date.today().year + 5:
            errors["release_year"] = f"Укажи год от 1888 до {date.today().year + 5}."
    except ValueError:
        errors["release_year"] = "Введи год целым числом."

    try:
        duration = int(values["duration_minutes"])
        if not 1 <= duration <= 600:
            errors["duration_minutes"] = "Продолжительность должна быть от 1 до 600 минут."
    except ValueError:
        errors["duration_minutes"] = "Введи продолжительность целым числом."

    try:
        rating = float(values["rating"])
        if not 0 <= rating <= 10:
            errors["rating"] = "Оценка должна быть от 0 до 10."
    except ValueError:
        errors["rating"] = "Введи оценку числом от 0 до 10."

    try:
        genre_id = int(values["genre_id"])
        genre_exists = get_db().execute("SELECT 1 FROM genres WHERE id = ?", (genre_id,)).fetchone()
        if genre_exists is None:
            errors["genre_id"] = "Выбери жанр из списка."
    except ValueError:
        errors["genre_id"] = "Выбери жанр из списка."

    return values, errors


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("KADR_SECRET_KEY", "local-development-key-change-before-deployment"),
        DATABASE=os.environ.get("KADR_DATABASE", str(Path(app.instance_path) / "kadr.sqlite3")),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)
    initialize_database(app)

    @app.get("/")
    def home():
        featured = get_db().execute(
            """SELECT m.*, g.name AS genre_name
               FROM movies AS m JOIN genres AS g ON g.id = m.genre_id
               ORDER BY m.rating DESC, m.id LIMIT 4"""
        ).fetchall()
        return render_template("index.html", featured=featured)

    @app.get("/catalog")
    def catalog():
        query = request.args.get("q", "").strip()
        genre_id = request.args.get("genre", type=int)
        sql = """SELECT m.*, g.name AS genre_name
                 FROM movies AS m JOIN genres AS g ON g.id = m.genre_id"""
        conditions: list[str] = []
        parameters: list[Any] = []
        if query:
            conditions.append("(m.title LIKE ? OR m.synopsis LIKE ? OR g.name LIKE ?)")
            like = f"%{query}%"
            parameters.extend([like, like, like])
        if genre_id:
            conditions.append("m.genre_id = ?")
            parameters.append(genre_id)
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY m.rating DESC, m.title COLLATE NOCASE"
        movies = get_db().execute(sql, parameters).fetchall()
        return render_template(
            "catalog.html", movies=movies, genres=get_genres(), query=query, selected_genre=genre_id
        )

    @app.get("/movies/new")
    def new_movie():
        return render_template("movie_form.html", movie=None, genres=get_genres(), values={}, errors={}, current_year=date.today().year + 5)

    @app.post("/movies")
    def create_movie():
        values, errors = validate_movie_form(request.form)
        if errors:
            return render_template("movie_form.html", movie=None, genres=get_genres(), values=values, errors=errors), 400
        genre_id = int(values["genre_id"])
        genre_name = get_db().execute("SELECT name FROM genres WHERE id = ?", (genre_id,)).fetchone()["name"]
        cursor = get_db().execute(
            """INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                values["title"], values["synopsis"], int(values["release_year"]),
                int(values["duration_minutes"]), float(values["rating"]),
                POSTER_THEME_BY_GENRE.get(genre_name, "poster-amber"), genre_id,
            ),
        )
        get_db().commit()
        flash("Фильм добавлен в каталог.", "success")
        return redirect(url_for("movie_detail", movie_id=cursor.lastrowid))

    @app.get("/movies/<int:movie_id>")
    def movie_detail(movie_id: int):
        return render_template("movie_detail.html", movie=get_movie_or_404(movie_id))

    @app.get("/movies/<int:movie_id>/edit")
    def edit_movie(movie_id: int):
        movie = get_movie_or_404(movie_id)
        return render_template("movie_form.html", movie=movie, genres=get_genres(), values=dict(movie), errors={})

    @app.post("/movies/<int:movie_id>/edit")
    def update_movie(movie_id: int):
        movie = get_movie_or_404(movie_id)
        values, errors = validate_movie_form(request.form)
        if errors:
            return render_template("movie_form.html", movie=movie, genres=get_genres(), values=values, errors=errors), 400
        genre_id = int(values["genre_id"])
        genre_name = get_db().execute("SELECT name FROM genres WHERE id = ?", (genre_id,)).fetchone()["name"]
        get_db().execute(
            """UPDATE movies SET title = ?, synopsis = ?, release_year = ?, duration_minutes = ?,
               rating = ?, poster_theme = ?, genre_id = ? WHERE id = ?""",
            (
                values["title"], values["synopsis"], int(values["release_year"]),
                int(values["duration_minutes"]), float(values["rating"]),
                POSTER_THEME_BY_GENRE.get(genre_name, "poster-amber"), genre_id, movie_id,
            ),
        )
        get_db().commit()
        flash("Изменения сохранены.", "success")
        return redirect(url_for("movie_detail", movie_id=movie_id))

    @app.post("/movies/<int:movie_id>/delete")
    def delete_movie(movie_id: int):
        get_movie_or_404(movie_id)
        get_db().execute("DELETE FROM movies WHERE id = ?", (movie_id,))
        get_db().commit()
        flash("Фильм удалён из каталога.", "success")
        return redirect(url_for("catalog"))

    @app.get("/register")
    def register():
        return render_template("register.html")

    @app.get("/login")
    def login():
        return render_template("login.html")

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
