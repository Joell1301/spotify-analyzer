"""
Schritt 3: Diagramme aus der SQLite-Datenbank erstellen.

Aufruf:  python src/analysis.py
Ergebnis: PNG-Bilder im Ordner images/ (werden in der README angezeigt)
"""

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Bilder speichern, ohne ein Fenster zu öffnen
import matplotlib.pyplot as plt
import pandas as pd

DB_PATH = Path("data/spotify.db")
OUT_DIR = Path("images")

BLUE = "#257de0"
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def query(sql: str) -> pd.DataFrame:
    """Eine SQL-Abfrage ausführen und das Ergebnis als DataFrame zurückgeben."""
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(sql, conn)


def style(ax, title: str, subtitle: str = "") -> None:
    """Einheitlicher, ruhiger Stil für alle Diagramme."""
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=TEXT, pad=22)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=10, color=MUTED)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT_DIR / name, dpi=150, facecolor="white")
    plt.close(fig)
    print(f"gespeichert: {OUT_DIR / name}")


def top_artists() -> None:
    df = query("""
        SELECT artist, SUM(ms_played) / 3600000.0 AS hours
        FROM streams GROUP BY artist ORDER BY hours DESC LIMIT 10
    """).iloc[::-1]  # umdrehen, damit Platz 1 oben steht

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(df["artist"], df["hours"], color=BLUE, height=0.6)
    ax.bar_label(bars, fmt="%.0f h", padding=4, color=TEXT, fontsize=9)
    ax.xaxis.set_visible(False)
    style(ax, "Top 10 artists by listening time", "Hours listened, Mar 2022 – Nov 2026")
    save(fig, "top_artists.png")


def listening_over_time() -> None:
    df = query("""
        SELECT substr(date, 1, 7) AS year_month, SUM(ms_played) / 3600000.0 AS hours
        FROM streams GROUP BY year_month ORDER BY year_month
    """)
    # Achtung: nicht "month" nennen - so heißt schon eine Spalte (1-12) in der Tabelle!
    df["year_month"] = pd.to_datetime(df["year_month"])
    df = df.iloc[1:-1]  # erster & letzter Monat sind unvollständig

    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(df["year_month"], df["hours"], color=BLUE, linewidth=2)
    ax.fill_between(df["year_month"], df["hours"], color=BLUE, alpha=0.08)
    ax.grid(axis="y", color=GRID)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Hours per month", color=MUTED)
    style(ax, "Listening time per month", "Total hours of music streamed each month")
    save(fig, "listening_over_time.png")


def hour_weekday_heatmap() -> None:
    df = query("""
        SELECT weekday, hour, SUM(ms_played) / 3600000.0 AS hours
        FROM streams GROUP BY weekday, hour
    """)
    grid = df.pivot(index="weekday", columns="hour", values="hours").fillna(0)

    fig, ax = plt.subplots(figsize=(11, 4))
    im = ax.imshow(grid, cmap="Blues", aspect="auto")
    ax.set_yticks(range(7), WEEKDAYS)
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}:00" for h in range(0, 24, 2)])
    cbar = fig.colorbar(im, ax=ax, pad=0.01)
    cbar.set_label("Hours", color=MUTED)
    cbar.outline.set_visible(False)
    style(ax, "When do I listen?", "Total hours by weekday and hour of day (Vienna time)")
    ax.spines["bottom"].set_visible(False)
    save(fig, "heatmap_hour_weekday.png")


def skip_rate_by_hour() -> None:
    df = query("""
        SELECT hour, 100.0 * AVG(skipped) AS skip_rate
        FROM streams GROUP BY hour ORDER BY hour
    """)

    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(df["hour"], df["skip_rate"], color=BLUE, width=0.7)
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}" for h in range(0, 24, 2)])
    ax.set_xlabel("Hour of day", color=MUTED)
    ax.set_ylabel("Skip rate (%)", color=MUTED)
    ax.set_ylim(0, 100)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    style(ax, "How often do I skip – by time of day?", "Share of streams that were skipped")
    save(fig, "skip_rate_by_hour.png")


if __name__ == "__main__":
    OUT_DIR.mkdir(exist_ok=True)
    top_artists()
    listening_over_time()
    hour_weekday_heatmap()
    skip_rate_by_hour()
