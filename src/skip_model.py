"""
Schritt 4: Machine Learning - kann ein Modell vorhersagen, ob ich einen Song skippe?

Aufruf:  python src/skip_model.py
Ergebnis: Kennzahlen im Terminal + images/feature_importance.png

Wichtige Entscheidungen (gut fürs Bewerbungsgespräch!):

1. ZIELVARIABLE: "Skip" = Song wurde weniger als 30 Sekunden gehört.
   Spotifys eigenes Feld "skipped" ist unzuverlässig: 2022 steht dort bei nur
   19 % der Streams "skipped", ab 2023 bei über 70 %. Da hat Spotify offenbar
   die Erfassung geändert. Die 30-Sekunden-Regel ist über alle Jahre gleich
   (Spotify zählt einen Stream auch erst ab 30 Sekunden).

2. KEIN DATA LEAKAGE: Das Modell darf nur wissen, was man beim START eines
   Songs schon weiß. "reason_end" (wie der Song geendet hat) oder "ms_played"
   verraten die Antwort direkt -> verboten. Auch Merkmale wie "wie oft skippe
   ich diesen Künstler" werden nur aus FRÜHEREN Streams berechnet.

3. ZEITLICHER SPLIT: Trainiert wird mit 2022-2025, getestet mit 2026.
   So wird das Modell wie in der Realität geprüft: Es sagt die Zukunft voraus.

4. VERSTECKTER LEAK GEFUNDEN: siehe Kommentar in build_features().
"""

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DB_PATH = Path("data/spotify.db")
OUT_DIR = Path("images")
SKIP_SECONDS = 30
TEST_YEAR = 2026

FEATURES = {
    "hour": "Hour of day",
    "weekday": "Weekday",
    "shuffle": "Shuffle on",
    "started_by_click": "Started by clicking the song",
    "started_by_forward": "Started by skipping previous song",
    "started_automatically": "Started automatically (previous song ended)",
    "on_console": "Playing on PlayStation",
    "prev_skipped": "Previous song was skipped",
    "artist_plays_before": "How often I played this artist before",
    "artist_skip_rate_before": "My past skip rate for this artist",
    "track_plays_before": "How often I played this song before",
    "track_skip_rate_before": "My past skip rate for this song",
}


def load() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("SELECT * FROM streams ORDER BY ts", conn)
    df["ts"] = pd.to_datetime(df["ts"])
    df["skip"] = (df["ms_played"] < SKIP_SECONDS * 1000).astype(int)
    return df


def past_stats(df: pd.DataFrame, key: str, prefix: str) -> pd.DataFrame:
    """Anzahl früherer Plays und frühere Skip-Rate - nur aus der VERGANGENHEIT.

    cumcount() zählt, wie oft der Key vorher schon vorkam.
    cumsum() - aktueller Wert = Summe der Skips VOR diesem Stream.
    """
    group = df.groupby(key)["skip"]
    plays_before = group.cumcount()
    skips_before = group.cumsum() - df["skip"]
    df[f"{prefix}_plays_before"] = plays_before
    # Noch nie gehört -> durchschnittliche Skip-Rate als neutraler Startwert
    df[f"{prefix}_skip_rate_before"] = (skips_before / plays_before).fillna(0.5)
    return df


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df["started_by_click"] = (df["reason_start"] == "clickrow").astype(int)
    df["started_by_forward"] = (df["reason_start"] == "fwdbtn").astype(int)
    df["started_automatically"] = (df["reason_start"] == "trackdone").astype(int)
    df["on_console"] = df["platform"].str.contains("playstation|sony", case=False).astype(int)

    # Was ist direkt davor passiert? (shift(1) = vorherige Zeile)
    df["prev_skipped"] = df["skip"].shift(1).fillna(0)

    # ACHTUNG, versteckter Leak: Ein Merkmal "Minuten seit dem vorherigen Song"
    # ergab 96 % Accuracy. Grund: "ts" ist das ENDE eines Streams, nicht der Start.
    # Der Abstand zwischen zwei ts ist also ungefähr die Hördauer des aktuellen
    # Songs - und genau die wollen wir vorhersagen. Darum ist es nicht dabei.

    df = past_stats(df, "artist", "artist")
    df = past_stats(df, "track_uri", "track")
    return df


def evaluate(name: str, model, X_test, y_test) -> dict:
    proba = model.predict_proba(X_test)[:, 1]
    acc = accuracy_score(y_test, proba >= 0.5)
    auc = roc_auc_score(y_test, proba)
    print(f"{name:<22} Accuracy: {acc:6.1%}   ROC-AUC: {auc:.3f}")
    return {"model": name, "accuracy": acc, "roc_auc": auc}


def plot_importance(model, X_test, y_test) -> None:
    # Permutation Importance: Wie viel schlechter wird das Modell,
    # wenn man ein Merkmal zufällig durchmischt?
    sample = X_test.sample(min(20_000, len(X_test)), random_state=42)
    result = permutation_importance(model, sample, y_test.loc[sample.index],
                                    scoring="roc_auc", n_repeats=3, random_state=42)
    imp = pd.Series(result.importances_mean, index=[FEATURES[c] for c in X_test.columns])
    imp = imp.sort_values().tail(8)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(imp.index, imp.values, color="#257de0", height=0.6)
    ax.set_title("What predicts a skip?", loc="left", fontsize=14, fontweight="bold", pad=22)
    ax.text(0, 1.02, "Drop in ROC-AUC when the feature is shuffled (permutation importance)",
            transform=ax.transAxes, fontsize=10, color="#666666")
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#e6e6e6")
    ax.tick_params(colors="#666666", length=0)
    ax.grid(axis="x", color="#e6e6e6")
    ax.set_axisbelow(True)
    fig.tight_layout()
    OUT_DIR.mkdir(exist_ok=True)
    fig.savefig(OUT_DIR / "feature_importance.png", dpi=150, facecolor="white")
    print(f"gespeichert: {OUT_DIR / 'feature_importance.png'}")


def leakage_demo(df, train, test, y_train, y_test) -> None:
    """Zeigt, was passiert, wenn man (verbotenerweise) reason_end benutzt."""
    cols = list(FEATURES) + ["ended_by_forward"]
    df["ended_by_forward"] = (df["reason_end"] == "fwdbtn").astype(int)
    model = HistGradientBoostingClassifier(random_state=42)
    model.fit(df.loc[train, cols], y_train)
    print("\n--- Leakage-Demo (NICHT verwenden!) ---")
    evaluate("mit reason_end", model, df.loc[test, cols], y_test)
    print("Besser als das ehrliche Modell - aber nur, weil es Informationen\n"
          "vom ENDE des Songs benutzt. Beim Start weiß das niemand -> Schummeln.")


def main() -> None:
    df = build_features(load())
    X, y = df[list(FEATURES)], df["skip"]

    train = df["year"] < TEST_YEAR
    test = df["year"] == TEST_YEAR
    X_train, X_test, y_train, y_test = X[train], X[test], y[train], y[test]
    print(f"Training: {len(X_train):,} Streams (2022-2025)")
    print(f"Test:     {len(X_test):,} Streams ({TEST_YEAR})")
    print(f"Skip-Anteil im Test: {y_test.mean():.1%}\n")

    baseline = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
    logreg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
    boosting = HistGradientBoostingClassifier(random_state=42).fit(X_train, y_train)

    results = [
        evaluate("Baseline (raten)", baseline, X_test, y_test),
        evaluate("Logistic Regression", logreg, X_test, y_test),
        evaluate("Gradient Boosting", boosting, X_test, y_test),
    ]
    pd.DataFrame(results).to_csv(OUT_DIR / "model_results.csv", index=False)

    plot_importance(boosting, X_test, y_test)
    leakage_demo(df, train, test, y_train, y_test)


if __name__ == "__main__":
    main()
