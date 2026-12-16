# ER-модель онлайн-кинотеатра «КАДР» (ЛР №3)

```mermaid
erDiagram
    GENRES ||--o{ MOVIES : "классифицирует"
    USERS ||--o{ WATCHLIST : "владеет"
    MOVIES ||--o{ WATCHLIST : "добавляется"
    GENRES {
        INTEGER id PK
        TEXT name UK
    }
    MOVIES {
        INTEGER id PK
        TEXT title
        TEXT synopsis
        INTEGER release_year
        INTEGER duration_minutes
        REAL rating
        TEXT poster_theme
        INTEGER genre_id FK
        TEXT created_at
    }
    USERS {
        INTEGER id PK
        TEXT full_name
        TEXT username UK
        TEXT email UK
        TEXT password_hash
        TEXT role
        TEXT created_at
    }
    WATCHLIST {
        INTEGER id PK
        INTEGER user_id FK
        INTEGER movie_id FK
        TEXT status
        TEXT note
        TEXT created_at
    }
```

Связи все **один-ко-многим (1:N)**: жанр связан со многими фильмами; пользователь может иметь много записей списка просмотра; фильм может быть добавлен в списки разных пользователей. Ограничение `UNIQUE(user_id, movie_id)` не позволяет одному пользователю добавить один фильм дважды. `watchlist.user_id` и `watchlist.movie_id` — внешние ключи. Удаление пользователя или фильма удаляет связанные записи списка через `ON DELETE CASCADE`.

Пароль в `users.password_hash` хранится в виде хеша Werkzeug, а не открытым текстом. Поле `users.role` допускает только `USER` или `ADMIN`. Создание структуры — `database/schema.sql`.
