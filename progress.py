import sqlite3
from contextlib import closing
from datetime import datetime

import pandas as pd

DB_PATH = "studymate.db"
WEAK_LIMIT = 60  # topics below this accuracy (%) are weak


def connect():
    return sqlite3.connect(DB_PATH)


def init_db():
    # Create the tables the first time the app runs
    with closing(connect()) as conn, conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file TEXT NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                taken_at TEXT NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS question_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_id INTEGER NOT NULL REFERENCES quiz_attempts(id),
                topic TEXT NOT NULL,
                question TEXT NOT NULL,
                correct INTEGER NOT NULL
            )"""
        )


def save_attempt(file_name, results):
    # results: list of {"topic", "question", "correct"}. Returns the attempt id.
    score = sum(1 for r in results if r["correct"])
    with closing(connect()) as conn, conn:
        cur = conn.execute(
            "INSERT INTO quiz_attempts (file, score, total, taken_at) VALUES (?, ?, ?, ?)",
            (file_name, score, len(results), datetime.now().isoformat(timespec="seconds")),
        )
        attempt_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO question_results (attempt_id, topic, question, correct) VALUES (?, ?, ?, ?)",
            [(attempt_id, r["topic"], r["question"], 1 if r["correct"] else 0) for r in results],
        )
    return attempt_id


def get_scores():
    # One row per quiz: label and score in percent
    with closing(connect()) as conn:
        rows = conn.execute("SELECT score, total FROM quiz_attempts ORDER BY id").fetchall()
    data = [(f"Quiz {i}", round(100 * s / t)) for i, (s, t) in enumerate(rows, start=1)]
    return pd.DataFrame(data, columns=["Quiz", "Score (%)"])


def get_topics():
    # One row per topic with how many questions were right
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT topic, COUNT(*), SUM(correct) FROM question_results GROUP BY topic"
        ).fetchall()
    data = [(t, n, c, round(100 * c / n)) for t, n, c in rows]
    df = pd.DataFrame(data, columns=["Topic", "Questions", "Correct", "Accuracy"])
    return df.sort_values("Accuracy").reset_index(drop=True)


def reset_progress():
    with closing(connect()) as conn, conn:
        conn.execute("DELETE FROM question_results")
        conn.execute("DELETE FROM quiz_attempts")