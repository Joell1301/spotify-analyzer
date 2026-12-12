# 🎧 Spotify Listening Analyzer

An end-to-end data project built on my complete Spotify listening history
(**183,000+ streams, 4,400+ hours, March 2022 – November 2026**), using Python, SQL and machine learning.

**Pipeline:** raw JSON export → cleaned SQLite database → SQL analysis → visualizations → skip-prediction model → interactive Streamlit dashboard

## Key findings

| | |
|---|---|
| Total listening time | **4,475 hours** (about 186 full days) |
| Different songs / artists | 9,699 songs from 2,046 artists |
| #1 artist | Drake, 564 hours (top artist every year since 2023) |
| Most played song | "Dreams" by Shindy, 590 plays |
| Record day | 28 Aug 2026, 12.8 hours of music |

![Top artists](images/top_artists.png)

![Listening time per month](images/listening_over_time.png)

![When do I listen](images/heatmap_hour_weekday.png)

## Machine learning: can a model predict whether I skip a song?

A **skip** is defined as a stream played for less than 30 seconds. The model only uses information that is
known **when a song starts**: time of day, how the song was started, whether the previous song was skipped,
and how often I played or skipped this artist and song **in the past**.

The model is trained on 2022–2025 and tested on 2026, so it is evaluated on data from the future,
just as it would be used in practice.

| Model | Accuracy | ROC-AUC |
|---|---|---|
| Baseline (always predict the majority class) | 50.2 % | 0.500 |
| Logistic Regression | 69.0 % | 0.755 |
| **Gradient Boosting** | **69.5 %** | **0.767** |

![Feature importance](images/feature_importance.png)

The strongest signals are my listening "mode" (a song reached by pressing *next* is likely to be skipped too)
and my own history with that specific song.

### Lessons learned
- **Hidden data leakage.** A first version scored 96 % accuracy, which was too good to be true.
  Spotify's `ts` field is the time a stream *ended*, so "minutes since the previous song" was almost exactly
  the length of the current stream, the very thing being predicted. Removing that feature dropped the score to
  a realistic 69.5 %. Fields such as `reason_end` are excluded for the same reason.
- **Don't trust labels blindly.** Spotify's own `skipped` flag marks 19 % of streams in 2022 but over 70 % from
  2023 onwards, so the tracking clearly changed. A consistent "< 30 seconds" rule is used instead.
- **SQL pitfall.** Naming a column alias `month` while the table already has a `month` column made SQLite
  group by the wrong one. Unique alias names fixed it.

## Tech stack

| Area | Tools |
|------|-------|
| Data processing | Python, pandas |
| Database | SQLite, SQL (CTEs, window functions) |
| Visualization | matplotlib |
| Machine learning | scikit-learn (Logistic Regression, Gradient Boosting, permutation importance) |
| App | Streamlit |

## Project structure

```
├── app.py                 # Streamlit dashboard
├── src/
│   ├── load_data.py       # JSON → cleaned SQLite database
│   ├── analysis.py        # charts in images/
│   └── skip_model.py      # skip prediction model
├── sql/queries.sql        # SQL analysis queries
└── images/                # generated charts
```

## Run it with your own data

1. Request your data from Spotify: *Account → Privacy → Extended streaming history*
2. Copy the `Streaming_History_Audio_*.json` files into `data/raw/`
3. Install dependencies: `pip install -r requirements.txt`
4. Build the database: `python src/load_data.py`
5. Create the charts: `python src/analysis.py`
6. Train the model: `python src/skip_model.py`
7. Start the dashboard: `streamlit run app.py` (you can also upload JSON files directly in the app)

## Privacy

Raw Spotify exports contain personal data such as IP addresses.
The `data/` folder is excluded via `.gitignore`, and IP addresses are dropped during cleaning.
