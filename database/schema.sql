PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS genres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE CHECK (length(trim(name)) BETWEEN 2 AND 40)
);

CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 2 AND 100),
    synopsis TEXT NOT NULL CHECK (length(trim(synopsis)) BETWEEN 10 AND 700),
    release_year INTEGER NOT NULL CHECK (release_year BETWEEN 1888 AND 2100),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 1 AND 600),
    rating REAL NOT NULL CHECK (rating BETWEEN 0 AND 10),
    poster_theme TEXT NOT NULL DEFAULT 'poster-amber',
    genre_id INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_movies_genre FOREIGN KEY (genre_id)
        REFERENCES genres(id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_movies_genre_id ON movies(genre_id);
CREATE INDEX IF NOT EXISTS idx_movies_title ON movies(title);
