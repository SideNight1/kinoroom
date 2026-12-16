# ER-модель онлайн-кинотеатра «КАДР»

```mermaid
erDiagram
    GENRES ||--o{ MOVIES : "содержит"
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
```

Связь **один-ко-многим (1:N)**: один жанр может быть присвоен многим фильмам, а у каждого фильма ровно один жанр. `movies.genre_id` — внешний ключ на `genres.id`. Ограничение `ON DELETE RESTRICT` не позволяет удалить жанр, пока с ним связаны фильмы.

Схема, запускаемая приложением, лежит в `database/schema.sql`.
