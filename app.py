"""Flask backend for the KADR educational online-cinema project (Labs 1–3)."""
from __future__ import annotations

import hmac
import os
import re
import secrets
import sqlite3
from datetime import date
from functools import wraps
from pathlib import Path
from typing import Any, Callable

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
POSTER_THEME_BY_GENRE = {
    "Драма": "poster-amber",
    "Фантастика": "poster-blue",
    "Мелодрама": "poster-rose",
    "Приключения": "poster-green",
    "Комедия": "poster-orange",
}
WATCH_STATUSES = {"PLANNED", "WATCHING", "WATCHED"}
STATUS_LABELS = {
    "PLANNED": "В планах",
    "WATCHING": "Смотрю",
    "WATCHED": "Просмотрен",
}


def get_db() -> sqlite3.Connection:
    """Return one SQLite connection per request/application context."""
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
    """Create the schema, seed movies and ensure local demonstration accounts exist."""
    database_path = Path(app.config["DATABASE"])
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.executescript((DATABASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        if connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 0:
            connection.executescript((DATABASE_DIR / "seed.sql").read_text(encoding="utf-8"))

        # Demo passwords are hashed before insertion. Override them with environment
        # variables for a local class demo; never use these defaults on a real service.
        demo_accounts = [
            ("Демо Администратор", "admin", "admin@kadr.local", "ADMIN", app.config["DEMO_ADMIN_PASSWORD"]),
            ("Демо Пользователь", "demo", "demo@kadr.local", "USER", app.config["DEMO_USER_PASSWORD"]),
        ]
        for full_name, username, email, role, password in demo_accounts:
            existing = connection.execute(
                "SELECT id FROM users WHERE username = ? COLLATE NOCASE", (username,)
            ).fetchone()
            if existing is None:
                connection.execute(
                    """INSERT INTO users (full_name, username, email, password_hash, role)
                       VALUES (?, ?, ?, ?, ?)""",
                    (full_name, username, email, generate_password_hash(password), role),
                )
        connection.commit()
    finally:
        connection.close()


def get_movie_or_404(movie_id: int) -> sqlite3.Row:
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
    """Server-side validation for catalog CRUD."""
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
        if get_db().execute("SELECT 1 FROM genres WHERE id = ?", (genre_id,)).fetchone() is None:
            errors["genre_id"] = "Выбери жанр из списка."
    except ValueError:
        errors["genre_id"] = "Выбери жанр из списка."
    return values, errors


def safe_next_url(target: str | None) -> bool:
    return bool(target and target.startswith("/") and not target.startswith("//") and "\\" not in target)


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if g.user is None:
            flash("Сначала войди в аккаунт.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if g.user is None:
            flash("Для этого раздела нужно войти.", "error")
            return redirect(url_for("login", next=request.path))
        if g.user["role"] != "ADMIN":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def validate_registration(form: Any) -> tuple[dict[str, str], dict[str, str]]:
    values = {
        "full_name": form.get("full_name", "").strip(),
        "username": form.get("username", "").strip(),
        "email": form.get("email", "").strip().lower(),
    }
    password = form.get("password", "")
    password_confirm = form.get("password_confirm", "")
    errors: dict[str, str] = {}
    if not 2 <= len(values["full_name"]) <= 120:
        errors["full_name"] = "Укажи ФИО длиной от 2 до 120 символов."
    if not re.fullmatch(r"[A-Za-zА-Яа-яЁё0-9_-]{3,30}", values["username"]):
        errors["username"] = "Логин: 3–30 букв, цифр, дефисов или подчёркиваний."
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]{2,}", values["email"]):
        errors["email"] = "Проверь формат электронной почты."
    elif len(values["email"]) > 254:
        errors["email"] = "Email не должен быть длиннее 254 символов."
    if len(password) < 8:
        errors["password"] = "Пароль должен содержать не менее 8 символов."
    elif len(password) > 128:
        errors["password"] = "Пароль не должен быть длиннее 128 символов."
    if password != password_confirm:
        errors["password_confirm"] = "Пароли не совпадают."
    if not errors:
        duplicate = get_db().execute(
            "SELECT username, email FROM users WHERE username = ? COLLATE NOCASE OR email = ? COLLATE NOCASE",
            (values["username"], values["email"]),
        ).fetchone()
        if duplicate:
            if duplicate["username"].casefold() == values["username"].casefold():
                errors["username"] = "Этот логин уже занят."
            if duplicate["email"].casefold() == values["email"].casefold():
                errors["email"] = "Аккаунт с этой почтой уже существует."
    return values, errors


def get_watchlist_entry_or_404(entry_id: int) -> sqlite3.Row:
    return get_db().execute(
        """SELECT w.*, m.title, m.poster_theme, m.release_year, m.rating,
                  u.username, u.full_name, u.id AS owner_id
           FROM watchlist AS w
           JOIN movies AS m ON m.id = w.movie_id
           JOIN users AS u ON u.id = w.user_id
           WHERE w.id = ?""",
        (entry_id,),
    ).fetchone() or abort(404)


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("KADR_SECRET_KEY", "local-development-key-change-before-deployment"),
        DATABASE=os.environ.get("KADR_DATABASE", str(Path(app.instance_path) / "kadr.sqlite3")),
        DEMO_ADMIN_PASSWORD=os.environ.get("KADR_ADMIN_PASSWORD", "KadrAdmin123!"),
        DEMO_USER_PASSWORD=os.environ.get("KADR_DEMO_PASSWORD", "KadrUser123!"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)
    initialize_database(app)

    @app.before_request
    def load_current_user() -> None:
        user_id = session.get("user_id")
        g.user = None
        if user_id is not None:
            g.user = get_db().execute(
                "SELECT id, full_name, username, email, role FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if g.user is None:
                session.clear()

    @app.before_request
    def protect_post_requests() -> None:
        if request.method == "POST":
            submitted = request.form.get("_csrf_token", "")
            saved = session.get("_csrf_token", "")
            if not submitted or not saved or not hmac.compare_digest(submitted, saved):
                abort(400)

    @app.context_processor
    def inject_template_helpers() -> dict[str, Any]:
        def csrf_token() -> str:
            if "_csrf_token" not in session:
                session["_csrf_token"] = secrets.token_urlsafe(32)
            return session["_csrf_token"]
        return {"csrf_token": csrf_token, "current_user": g.get("user"), "status_labels": STATUS_LABELS}

    @app.get("/")
    def home():
        featured = get_db().execute(
            """SELECT m.*, g.name AS genre_name FROM movies AS m
               JOIN genres AS g ON g.id = m.genre_id
               ORDER BY m.rating DESC, m.id LIMIT 4"""
        ).fetchall()
        return render_template("index.html", featured=featured)

    @app.get("/catalog")
    def catalog():
        query = request.args.get("q", "").strip()
        genre_id = request.args.get("genre", type=int)
        sql = """SELECT m.*, g.name AS genre_name FROM movies AS m
                 JOIN genres AS g ON g.id = m.genre_id"""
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
        return render_template("catalog.html", movies=movies, genres=get_genres(), query=query, selected_genre=genre_id)

    @app.get("/movies/<int:movie_id>")
    def movie_detail(movie_id: int):
        movie = get_movie_or_404(movie_id)
        watch_entry_id = None
        if g.user:
            row = get_db().execute(
                "SELECT id FROM watchlist WHERE user_id = ? AND movie_id = ?",
                (g.user["id"], movie_id),
            ).fetchone()
            watch_entry_id = row["id"] if row else None
        return render_template("movie_detail.html", movie=movie, watch_entry_id=watch_entry_id)

    @app.get("/movies/new")
    @admin_required
    def new_movie():
        return render_template("movie_form.html", movie=None, genres=get_genres(), values={}, errors={}, current_year=date.today().year + 5)

    @app.post("/movies")
    @admin_required
    def create_movie():
        values, errors = validate_movie_form(request.form)
        if errors:
            return render_template("movie_form.html", movie=None, genres=get_genres(), values=values, errors=errors, current_year=date.today().year + 5), 400
        genre_id = int(values["genre_id"])
        genre_name = get_db().execute("SELECT name FROM genres WHERE id = ?", (genre_id,)).fetchone()["name"]
        cursor = get_db().execute(
            """INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (values["title"], values["synopsis"], int(values["release_year"]), int(values["duration_minutes"]),
             float(values["rating"]), POSTER_THEME_BY_GENRE.get(genre_name, "poster-amber"), genre_id),
        )
        get_db().commit()
        flash("Фильм добавлен в каталог.", "success")
        return redirect(url_for("movie_detail", movie_id=cursor.lastrowid))

    @app.get("/movies/<int:movie_id>/edit")
    @admin_required
    def edit_movie(movie_id: int):
        movie = get_movie_or_404(movie_id)
        return render_template("movie_form.html", movie=movie, genres=get_genres(), values=dict(movie), errors={}, current_year=date.today().year + 5)

    @app.post("/movies/<int:movie_id>/edit")
    @admin_required
    def update_movie(movie_id: int):
        movie = get_movie_or_404(movie_id)
        values, errors = validate_movie_form(request.form)
        if errors:
            return render_template("movie_form.html", movie=movie, genres=get_genres(), values=values, errors=errors, current_year=date.today().year + 5), 400
        genre_id = int(values["genre_id"])
        genre_name = get_db().execute("SELECT name FROM genres WHERE id = ?", (genre_id,)).fetchone()["name"]
        get_db().execute(
            """UPDATE movies SET title=?, synopsis=?, release_year=?, duration_minutes=?, rating=?, poster_theme=?, genre_id=?
               WHERE id=?""",
            (values["title"], values["synopsis"], int(values["release_year"]), int(values["duration_minutes"]),
             float(values["rating"]), POSTER_THEME_BY_GENRE.get(genre_name, "poster-amber"), genre_id, movie["id"]),
        )
        get_db().commit()
        flash("Изменения сохранены.", "success")
        return redirect(url_for("movie_detail", movie_id=movie_id))

    @app.post("/movies/<int:movie_id>/delete")
    @admin_required
    def delete_movie(movie_id: int):
        get_movie_or_404(movie_id)
        get_db().execute("DELETE FROM movies WHERE id = ?", (movie_id,))
        get_db().commit()
        flash("Фильм удалён из каталога.", "success")
        return redirect(url_for("catalog"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("home"))
        values = {"full_name": "", "username": "", "email": ""}
        errors: dict[str, str] = {}
        if request.method == "POST":
            values, errors = validate_registration(request.form)
            password = request.form.get("password", "")
            if not errors:
                try:
                    get_db().execute(
                        "INSERT INTO users (full_name, username, email, password_hash, role) VALUES (?, ?, ?, ?, 'USER')",
                        (values["full_name"], values["username"], values["email"], generate_password_hash(password)),
                    )
                    get_db().commit()
                except sqlite3.IntegrityError:
                    errors["username"] = "Логин или email уже используются. Попробуй другие данные."
                else:
                    flash("Аккаунт создан. Теперь войди в систему.", "success")
                    return redirect(url_for("login"))
        return render_template("register.html", values=values, errors=errors)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("home"))
        identity = ""
        error = ""
        if request.method == "POST":
            identity = request.form.get("identity", "").strip()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE OR email = ? COLLATE NOCASE",
                (identity, identity),
            ).fetchone()
            if user is None or not check_password_hash(user["password_hash"], password):
                error = "Логин/email или пароль неверны."
            else:
                session.clear()
                session["user_id"] = user["id"]
                destination = request.args.get("next")
                flash(f"С возвращением, {user['username']}!", "success")
                return redirect(destination if safe_next_url(destination) else url_for("home"))
        return render_template("login.html", identity=identity, error=error)

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        flash("Ты вышел из аккаунта.", "success")
        return redirect(url_for("home"))

    @app.get("/watchlist")
    @login_required
    def my_watchlist():
        entries = get_db().execute(
            """SELECT w.*, m.title, m.poster_theme, m.release_year, m.rating, g.name AS genre_name
               FROM watchlist AS w JOIN movies AS m ON m.id = w.movie_id
               JOIN genres AS g ON g.id = m.genre_id
               WHERE w.user_id = ? ORDER BY w.created_at DESC, w.id DESC""",
            (g.user["id"],),
        ).fetchall()
        return render_template("watchlist.html", entries=entries, heading="Мой список")

    @app.post("/watchlist")
    @login_required
    def add_to_watchlist():
        movie_id = request.form.get("movie_id", type=int)
        if movie_id is None or get_db().execute("SELECT id FROM movies WHERE id = ?", (movie_id,)).fetchone() is None:
            abort(404)
        try:
            get_db().execute("INSERT INTO watchlist (user_id, movie_id) VALUES (?, ?)", (g.user["id"], movie_id))
            get_db().commit()
        except sqlite3.IntegrityError:
            flash("Этот фильм уже есть в твоём списке.", "error")
        else:
            flash("Фильм добавлен в твой список.", "success")
        return redirect(url_for("my_watchlist"))

    @app.get("/watchlist/<int:entry_id>/edit")
    @login_required
    def edit_watch_entry(entry_id: int):
        entry = get_watchlist_entry_or_404(entry_id)
        if entry["owner_id"] != g.user["id"]:
            abort(404)
        return render_template("watchlist_form.html", entry=entry, errors={})

    @app.post("/watchlist/<int:entry_id>/edit")
    @login_required
    def update_watch_entry(entry_id: int):
        entry = get_watchlist_entry_or_404(entry_id)
        if entry["owner_id"] != g.user["id"]:
            abort(404)
        status = request.form.get("status", "")
        note = request.form.get("note", "").strip()
        errors: dict[str, str] = {}
        if status not in WATCH_STATUSES:
            errors["status"] = "Выбери статус из списка."
        if len(note) > 250:
            errors["note"] = "Заметка должна быть не длиннее 250 символов."
        if errors:
            return render_template("watchlist_form.html", entry={**dict(entry), "status": status, "note": note}, errors=errors), 400
        get_db().execute("UPDATE watchlist SET status = ?, note = ? WHERE id = ? AND user_id = ?", (status, note, entry_id, g.user["id"]))
        get_db().commit()
        flash("Запись в списке обновлена.", "success")
        return redirect(url_for("my_watchlist"))

    @app.post("/watchlist/<int:entry_id>/delete")
    @login_required
    def delete_watch_entry(entry_id: int):
        entry = get_watchlist_entry_or_404(entry_id)
        if entry["owner_id"] != g.user["id"]:
            abort(404)
        get_db().execute("DELETE FROM watchlist WHERE id = ? AND user_id = ?", (entry_id, g.user["id"]))
        get_db().commit()
        flash("Фильм удалён из твоего списка.", "success")
        return redirect(url_for("my_watchlist"))

    @app.get("/admin")
    @admin_required
    def admin_panel():
        entries = get_db().execute(
            """SELECT w.*, m.title, m.release_year, u.username, u.full_name, u.email
               FROM watchlist AS w JOIN movies AS m ON m.id = w.movie_id
               JOIN users AS u ON u.id = w.user_id
               ORDER BY w.created_at DESC, w.id DESC"""
        ).fetchall()
        users = get_db().execute(
            "SELECT id, full_name, username, email, role, created_at FROM users ORDER BY created_at DESC, id DESC"
        ).fetchall()
        return render_template("admin.html", entries=entries, users=users)

    @app.post("/admin/watchlist/<int:entry_id>/status")
    @admin_required
    def admin_update_status(entry_id: int):
        entry = get_watchlist_entry_or_404(entry_id)
        status = request.form.get("status", "")
        if status not in WATCH_STATUSES:
            flash("Некорректный статус.", "error")
            return redirect(url_for("admin_panel"))
        get_db().execute("UPDATE watchlist SET status = ? WHERE id = ?", (status, entry_id))
        get_db().commit()
        flash(f"Статус записи «{entry['title']}» обновлён.", "success")
        return redirect(url_for("admin_panel"))

    @app.errorhandler(400)
    def bad_request(_error):
        return render_template("error.html", code=400, message="Форма устарела или запрос некорректен. Обнови страницу и попробуй снова."), 400

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="У твоего аккаунта нет доступа к этому разделу."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
