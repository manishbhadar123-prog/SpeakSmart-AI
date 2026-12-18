"""
SpeakSmart AI - SQLite Persistence Layer
Stores communication evaluations, mock interview results, and vocabulary mastery.
"""

from contextlib import contextmanager
from datetime import datetime
import json
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "speaksmart.db")


@contextmanager
def get_connection(db_path: str = DB_PATH):
    """Context manager that yields a SQLite connection, commits/rolls back, and closes it."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str = DB_PATH) -> None:
    """Initializes database tables if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL DEFAULT 'Candidate',
                mode TEXT NOT NULL DEFAULT 'speech_studio',
                scenario TEXT NOT NULL,
                transcript TEXT NOT NULL,
                rewritten_text TEXT DEFAULT '',
                overall_score REAL NOT NULL,
                grade TEXT NOT NULL,
                grammar_score REAL NOT NULL,
                vocab_score REAL NOT NULL,
                filler_score REAL NOT NULL,
                fluency_score REAL NOT NULL,
                confidence_score REAL DEFAULT 75.0,
                tone_label TEXT DEFAULT 'Balanced',
                word_count INTEGER NOT NULL,
                filler_count INTEGER NOT NULL,
                wpm REAL,
                readability REAL NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS interview_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL DEFAULT 'Candidate',
                track_id TEXT NOT NULL,
                track_title TEXT NOT NULL,
                question_count INTEGER NOT NULL,
                avg_score REAL NOT NULL,
                summary_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS vocab_progress (
                word TEXT PRIMARY KEY,
                attempts INTEGER NOT NULL DEFAULT 0,
                correct_count INTEGER NOT NULL DEFAULT 0,
                last_practiced TEXT NOT NULL
            );
            """
        )


def save_session(evaluation: dict, student_name: str = "Candidate", mode: str = "speech_studio", db_path: str = DB_PATH) -> int:
    """Persists an analyzed communication session and returns its row ID."""
    created_at = evaluation.get("timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    scores = evaluation.get("scores", {})
    metrics = evaluation.get("metrics", {})
    confidence = evaluation.get("confidence", {})

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO sessions (
                student_name, mode, scenario, transcript, rewritten_text,
                overall_score, grade, grammar_score, vocab_score,
                filler_score, fluency_score, confidence_score, tone_label,
                word_count, filler_count, wpm, readability, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_name.strip() or "Candidate",
                mode,
                evaluation.get("scenario", "Free Practice"),
                evaluation.get("original_text", ""),
                evaluation.get("rewritten_text", ""),
                float(evaluation.get("overall_score", 0)),
                evaluation.get("grade", "C"),
                float(scores.get("grammar", 0)),
                float(scores.get("vocabulary", 0)),
                float(scores.get("filler_control", 0)),
                float(scores.get("fluency", 0)),
                float(confidence.get("score", 75.0)),
                confidence.get("label", "Balanced"),
                int(metrics.get("word_count", 0)),
                int(metrics.get("total_fillers", 0)),
                metrics.get("wpm"),
                float(metrics.get("readability", 0)),
                created_at,
            ),
        )
        return cursor.lastrowid


def get_history(limit: int = 30, db_path: str = DB_PATH) -> list[dict]:
    """Fetches recent evaluated sessions ordered newest first."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, student_name, mode, scenario, transcript, rewritten_text,
                   overall_score, grade, grammar_score, vocab_score,
                   filler_score, fluency_score, confidence_score, tone_label,
                   word_count, filler_count, wpm, readability, created_at
            FROM sessions
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def delete_session(session_id: int, db_path: str = DB_PATH) -> bool:
    """Deletes a session by ID. Returns True if a row was removed."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        return cursor.rowcount > 0


def save_interview_session(
    student_name: str,
    track_id: str,
    track_title: str,
    question_count: int,
    avg_score: float,
    summary: dict,
    db_path: str = DB_PATH,
) -> int:
    """Saves a completed mock interview record."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO interview_sessions (
                student_name, track_id, track_title, question_count,
                avg_score, summary_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_name.strip() or "Candidate",
                track_id,
                track_title,
                question_count,
                round(float(avg_score), 1),
                json.dumps(summary),
                created_at,
            ),
        )
        return cursor.lastrowid


def get_analytics_summary(db_path: str = DB_PATH) -> dict:
    """Computes aggregate KPIs and chronological trend series for dashboard charts."""
    with get_connection(db_path) as conn:
        stats = conn.execute(
            """
            SELECT
                COUNT(*) AS total_sessions,
                COALESCE(ROUND(AVG(overall_score), 1), 0) AS avg_score,
                COALESCE(MAX(overall_score), 0) AS best_score,
                COALESCE(SUM(word_count), 0) AS total_words,
                COALESCE(SUM(filler_count), 0) AS total_fillers
            FROM sessions
            """
        ).fetchone()

        trend_rows = conn.execute(
            """
            SELECT id, scenario, overall_score, grammar_score, vocab_score,
                   filler_score, fluency_score, created_at
            FROM sessions
            ORDER BY id ASC
            LIMIT 25
            """
        ).fetchall()

        interview_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM interview_sessions"
        ).fetchone()["cnt"]

        vocab_stats = conn.execute(
            """
            SELECT COUNT(*) AS practiced,
                   COALESCE(SUM(correct_count), 0) AS correct,
                   COALESCE(SUM(attempts), 0) AS attempts
            FROM vocab_progress
            """
        ).fetchone()

    return {
        "total_sessions": stats["total_sessions"],
        "avg_score": stats["avg_score"],
        "best_score": stats["best_score"],
        "total_words": stats["total_words"],
        "total_fillers": stats["total_fillers"],
        "interview_count": interview_count,
        "vocab_practiced": vocab_stats["practiced"],
        "vocab_accuracy": round((vocab_stats["correct"] / vocab_stats["attempts"] * 100), 1)
        if vocab_stats["attempts"] > 0
        else 0.0,
        "trend": [dict(r) for r in trend_rows],
    }


def record_vocab_attempt(word: str, is_correct: bool, db_path: str = DB_PATH) -> dict:
    """Updates quiz/pronunciation mastery stats for a vocabulary item."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inc_correct = 1 if is_correct else 0
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO vocab_progress (word, attempts, correct_count, last_practiced)
            VALUES (?, 1, ?, ?)
            ON CONFLICT(word) DO UPDATE SET
                attempts = attempts + 1,
                correct_count = correct_count + ?,
                last_practiced = ?
            """,
            (word.lower(), inc_correct, now, inc_correct, now),
        )
        row = conn.execute(
            "SELECT word, attempts, correct_count, last_practiced FROM vocab_progress WHERE word = ?",
            (word.lower(),),
        ).fetchone()
        return dict(row)
