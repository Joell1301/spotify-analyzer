# 🎧 Spotify Listening Analyzer

An end-to-end data project analyzing my complete Spotify listening history
(**183,000+ streams, 4,400+ hours, 2022–2026**) with Python, SQL and Machine Learning.

## Questions this project answers
- Who are my top artists and songs – overall and per year?
- When do I listen to music (time of day, weekday)?
- Which artists do I skip the most?
- **Can a machine learning model predict whether I will skip a song?**

## Tech stack
| Area | Tools |
|------|-------|
| Data processing | Python, pandas |
| Database | SQLite, SQL (CTEs, window functions) |
| Visualization | matplotlib |
| Machine learning | scikit-learn |
| App | Streamlit |

## Project status
- [x] Load & clean raw JSON data into SQLite (`src/load_data.py`)
- [x] SQL analysis (`sql/queries.sql`)
- [ ] Visualizations
- [ ] Skip prediction model
- [ ] Interactive Streamlit dashboard

## Run it with your own data
1. Request your data from Spotify: *Account → Privacy → Extended streaming history*
2. Copy the `Streaming_History_Audio_*.json` files into `data/raw/`
3. Install dependencies: `pip install -r requirements.txt`
4. Build the database: `python src/load_data.py`

## Privacy
Raw Spotify exports contain personal data such as IP addresses.
The `data/` folder is excluded via `.gitignore`, and IP addresses are dropped during cleaning.
