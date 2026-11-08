# Spotify Listening Analyzer

Analyse meines kompletten Spotify-Hörverlaufs (2022–2026, 183.000+ Streams) mit **Python, SQL und Machine Learning**.

## Status
- [x] Daten laden & bereinigen → SQLite (`src/load_data.py`)
- [x] SQL-Analysen (`sql/queries.sql`)
- [ ] Diagramme
- [ ] ML: Skip-Vorhersage
- [ ] Streamlit-App

## Selbst ausprobieren
1. Eigene Daten bei Spotify anfordern (Konto → Datenschutz → „Erweiterter Streamingverlauf“)
2. JSON-Dateien nach `data/raw/` kopieren
3. `pip install -r requirements.txt`
4. `python src/load_data.py`
