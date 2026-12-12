"""
Schritt 5: Interaktives Dashboard mit Streamlit.

Aufruf:  streamlit run app.py
Dann öffnet sich die App im Browser. Man kann die eigene Datenbank nutzen
oder eigene Spotify-JSON-Dateien hochladen.
"""

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from src.load_data import clean

DB_PATH = Path("data/spotify.db")
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

st.set_page_config(page_title="Spotify Listening Analyzer", page_icon="🎧", layout="wide")


@st.cache_data
def load_from_db() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query("SELECT * FROM streams", conn)


@st.cache_data
def load_from_uploads(files) -> pd.DataFrame:
    raw = pd.concat([pd.read_json(f) for f in files], ignore_index=True)
    return clean(raw)


def hours(ms: pd.Series) -> float:
    return ms.sum() / 3_600_000


# ---------- Datenquelle wählen ----------
st.title("🎧 Spotify Listening Analyzer")
st.caption("Explore your Spotify extended streaming history.")

uploads = st.sidebar.file_uploader(
    "Upload your own Streaming_History_Audio_*.json files",
    type="json", accept_multiple_files=True,
)
if uploads:
    df = load_from_uploads(uploads)
elif DB_PATH.exists():
    df = load_from_db()
else:
    st.info("Upload your Spotify JSON files in the sidebar to get started.")
    st.stop()

# ---------- Filter ----------
years = sorted(df["year"].unique())
chosen = st.sidebar.multiselect("Years", years, default=years)
df = df[df["year"].isin(chosen)]
if df.empty:
    st.warning("No data for the selected years.")
    st.stop()

# ---------- Kennzahlen ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Hours listened", f"{hours(df['ms_played']):,.0f}")
c2.metric("Streams", f"{len(df):,}")
c3.metric("Different songs", f"{df['track_uri'].nunique():,}")
c4.metric("Different artists", f"{df['artist'].nunique():,}")

# ---------- Top-Listen ----------
left, right = st.columns(2)

with left:
    st.subheader("Top artists")
    n = st.slider("How many?", 5, 30, 10)
    top_artists = (df.groupby("artist")["ms_played"].sum() / 3_600_000) \
        .sort_values(ascending=False).head(n).rename("Hours")
    try:
        st.bar_chart(top_artists, horizontal=True)
    except TypeError:  # ältere Streamlit-Versionen kennen "horizontal" noch nicht
        st.bar_chart(top_artists)

with right:
    st.subheader("Top songs")
    plays = df[df["ms_played"] >= 30_000]  # wie bei Spotify: ab 30 Sekunden
    top_songs = plays.groupby(["track", "artist"]).size() \
        .sort_values(ascending=False).head(n).rename("Plays").reset_index()
    top_songs.index = range(1, len(top_songs) + 1)
    st.dataframe(top_songs)

# ---------- Verlauf ----------
st.subheader("Listening time per month")
monthly = df.assign(ym=df["date"].str[:7]).groupby("ym")["ms_played"].sum() / 3_600_000
st.line_chart(monthly.rename("Hours"))

# ---------- Wann höre ich? ----------
st.subheader("When do I listen?")
heat = df.pivot_table(index="weekday", columns="hour", values="ms_played",
                      aggfunc="sum", fill_value=0) / 3_600_000
heat = heat.reindex(index=range(7), columns=range(24), fill_value=0)
heat.index = WEEKDAYS
st.dataframe(heat.style.background_gradient(cmap="Blues").format("{:.0f}"))
st.caption("Hours per weekday (rows) and hour of day (columns), Vienna time.")

# ---------- Künstler im Detail ----------
st.subheader("Artist deep dive")
artist = st.selectbox("Pick an artist", top_artists.index)
a = df[df["artist"] == artist]
k1, k2, k3 = st.columns(3)
k1.metric("Hours", f"{hours(a['ms_played']):,.1f}")
k2.metric("Streams", f"{len(a):,}")
k3.metric("Skipped (< 30 s)", f"{(a['ms_played'] < 30_000).mean():.0%}")
st.bar_chart(a.groupby("year")["ms_played"].sum().div(3_600_000).rename("Hours"))
