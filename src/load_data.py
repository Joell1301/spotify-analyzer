"""
Schritt 1: Spotify-JSON-Dateien einlesen, bereinigen und in SQLite speichern.

Aufruf:  python src/load_data.py
Ergebnis: data/spotify.db mit der Tabelle "streams"
"""

import glob
import sqlite3
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
DB_PATH = Path("data/spotify.db")


def load_raw_files() -> pd.DataFrame:
    """Alle Streaming_History_Audio_*.json Dateien zu einer Tabelle zusammenfügen."""
    files = sorted(glob.glob(str(RAW_DIR / "Streaming_History_Audio_*.json")))
    if not files:
        raise FileNotFoundError(f"Keine Dateien in {RAW_DIR} gefunden.")
    print(f"{len(files)} Dateien gefunden")
    return pd.concat([pd.read_json(f) for f in files], ignore_index=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Spalten umbenennen, Datentypen setzen, unnötige/private Daten entfernen."""
    df = df.rename(columns={
        "master_metadata_track_name": "track",
        "master_metadata_album_artist_name": "artist",
        "master_metadata_album_album_name": "album",
        "spotify_track_uri": "track_uri",
    })

    # Nur Musik behalten (Podcasts haben keinen Track-Namen)
    df = df[df["track"].notna()].copy()

    # Zeitstempel ist UTC -> in Wiener Zeit umrechnen, damit "Uhrzeit" stimmt
    df["ts"] = pd.to_datetime(df["ts"], utc=True).dt.tz_convert("Europe/Vienna")

    # Hilfsspalten für die Analyse
    df["seconds_played"] = df["ms_played"] / 1000
    df["date"] = df["ts"].dt.date.astype(str)
    df["year"] = df["ts"].dt.year
    df["month"] = df["ts"].dt.month
    df["hour"] = df["ts"].dt.hour
    df["weekday"] = df["ts"].dt.day_of_week  # 0 = Montag
    df["ts"] = df["ts"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # skipped ist manchmal leer -> als "nicht übersprungen" werten
    df["skipped"] = df["skipped"].fillna(False).astype(int)
    df["shuffle"] = df["shuffle"].fillna(False).astype(int)

    # Doppelte Einträge entfernen
    df = df.drop_duplicates(subset=["ts", "track_uri", "ms_played"])

    # IP-Adresse & Co. NICHT speichern (Datenschutz!)
    keep = ["ts", "date", "year", "month", "hour", "weekday", "platform",
            "track", "artist", "album", "track_uri", "ms_played",
            "seconds_played", "reason_start", "reason_end", "shuffle",
            "skipped", "conn_country"]
    return df[keep]


def save_to_sqlite(df: pd.DataFrame) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("streams", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_artist ON streams(artist)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_date ON streams(date)")
    print(f"{len(df):,} Streams in {DB_PATH} gespeichert")


if __name__ == "__main__":
    raw = load_raw_files()
    print(f"{len(raw):,} Rohzeilen eingelesen")
    save_to_sqlite(clean(raw))
