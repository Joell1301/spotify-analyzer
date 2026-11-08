-- Schritt 2: Fragen an die Daten stellen (SQLite)
-- Ausführen z. B. mit:  sqlite3 data/spotify.db < sql/queries.sql
-- oder mit der VS-Code-Extension "SQLite Viewer"

-- 1) Überblick: wie viel hab ich insgesamt gehört?
SELECT
    COUNT(*)                                   AS streams,
    COUNT(DISTINCT track_uri)                  AS verschiedene_songs,
    COUNT(DISTINCT artist)                     AS verschiedene_kuenstler,
    ROUND(SUM(ms_played) / 3600000.0, 1)       AS stunden_gesamt,
    MIN(date)                                  AS erster_tag,
    MAX(date)                                  AS letzter_tag
FROM streams;

-- 2) Top 10 Künstler nach Hörzeit
SELECT artist,
       ROUND(SUM(ms_played) / 3600000.0, 1) AS stunden,
       COUNT(*)                             AS streams
FROM streams
GROUP BY artist
ORDER BY stunden DESC
LIMIT 10;

-- 3) Top 10 Songs (nur Streams über 30 Sekunden zählen, wie bei Spotify)
SELECT track, artist, COUNT(*) AS plays
FROM streams
WHERE ms_played >= 30000
GROUP BY track_uri
ORDER BY plays DESC
LIMIT 10;

-- 4) Nummer-1-Künstler pro Jahr (Window Function!)
WITH per_year AS (
    SELECT year, artist,
           SUM(ms_played) / 3600000.0 AS stunden,
           RANK() OVER (PARTITION BY year ORDER BY SUM(ms_played) DESC) AS platz
    FROM streams
    GROUP BY year, artist
)
SELECT year, artist, ROUND(stunden, 1) AS stunden
FROM per_year
WHERE platz = 1
ORDER BY year;

-- 5) Um welche Uhrzeit höre ich am meisten?
SELECT hour, ROUND(SUM(ms_played) / 3600000.0, 1) AS stunden
FROM streams
GROUP BY hour
ORDER BY hour;

-- 6) Skip-Rate pro Künstler (nur Künstler mit mind. 200 Streams)
SELECT artist,
       COUNT(*)                          AS streams,
       ROUND(100.0 * AVG(skipped), 1)    AS skip_rate_prozent
FROM streams
GROUP BY artist
HAVING COUNT(*) >= 200
ORDER BY skip_rate_prozent DESC
LIMIT 10;

-- 7) Meistgehörter Tag aller Zeiten
SELECT date, ROUND(SUM(ms_played) / 3600000.0, 1) AS stunden
FROM streams
GROUP BY date
ORDER BY stunden DESC
LIMIT 5;
