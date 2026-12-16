INSERT OR IGNORE INTO genres (name) VALUES
    ('Драма'),
    ('Фантастика'),
    ('Мелодрама'),
    ('Приключения'),
    ('Комедия');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'Тёплый север', 'Тихая история о возвращении домой и людях, которые помогают начать сначала.', 2025, 108, 8.7, 'poster-amber', id FROM genres WHERE name = 'Драма' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'Тёплый север');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'Сигнал изнутри', 'Экипаж исследовательской станции получает сообщение, которое меняет представление о времени.', 2024, 126, 9.1, 'poster-blue', id FROM genres WHERE name = 'Фантастика' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'Сигнал изнутри');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'По ту сторону лета', 'Двое незнакомцев встречаются в приморском городе и учатся не откладывать важные слова.', 2025, 112, 8.4, 'poster-rose', id FROM genres WHERE name = 'Мелодрама' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'По ту сторону лета');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'Там, где тихо', 'Путешествие по лесным тропам становится для друзей дорогой к неожиданному открытию.', 2023, 99, 8.9, 'poster-green', id FROM genres WHERE name = 'Приключения' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'Там, где тихо');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'Последний трамвай', 'За одну ночную поездку пассажиры успевают изменить планы, познакомиться и рассмешить друг друга.', 2024, 96, 8.2, 'poster-orange', id FROM genres WHERE name = 'Комедия' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'Последний трамвай');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'Глубина света', 'Подводная экспедиция обнаруживает источник света в месте, куда не доходят солнечные лучи.', 2025, 132, 9.0, 'poster-cyan', id FROM genres WHERE name = 'Фантастика' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'Глубина света');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'Маленькие победы', 'Небольшая команда соседей превращает обычные бытовые задачи в череду весёлых приключений.', 2023, 104, 8.5, 'poster-lilac', id FROM genres WHERE name = 'Комедия' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'Маленькие победы');

INSERT INTO movies (title, synopsis, release_year, duration_minutes, rating, poster_theme, genre_id)
SELECT 'Ветер перемен', 'Фотограф отправляется через степи к морю, чтобы снять место, о котором рассказывал дедушка.', 2024, 117, 8.6, 'poster-sand', id FROM genres WHERE name = 'Приключения' AND NOT EXISTS (SELECT 1 FROM movies WHERE title = 'Ветер перемен');
