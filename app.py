"""
SpeakSmart AI - Flask Web Application (Pro Academic Edition)
Provides REST API endpoints for NLP communication analysis, adaptive AI mock
interviews, vocabulary/pronunciation training, SQLite analytics, and CSV export.
"""

import csv
import datetime
import io
import os
from flask import Flask, Response, jsonify, render_template, request

from database import (
    delete_session,
    get_analytics_summary,
    get_history,
    init_db,
    record_vocab_attempt,
    save_interview_session,
    save_session,
)
from interview_engine import (
    evaluate_interview_answer,
    get_track_questions,
    list_tracks,
)
from nlp_engine import NLPEngine, VOCAB_TRAINING_BANK, generate_vocab_quiz

app = Flask(__name__)
engine = NLPEngine()
init_db()

PRACTICE_SCENARIOS = [
    {
        "id": "self_intro",
        "title": "Self Introduction in a Job Interview",
        "category": "Interview Prep",
        "difficulty": "Essential",
        "prompt": "Introduce yourself to a hiring manager or academic panel. Mention your background, current focus, and what drives you.",
        "tips": "Avoid starting with 'Myself...'. State your name clearly, highlight 1-2 major strengths, and maintain a steady pace (130-150 WPM)."
    },
    {
        "id": "project_pitch",
        "title": "Explaining a Technical Project",
        "category": "Academic & Technical",
        "difficulty": "Intermediate",
        "prompt": "Explain the core architecture and real-world value of a software project you built to non-technical stakeholders.",
        "tips": "Use precise vocabulary. Instead of saying 'it was very hard', try 'it posed intricate architectural challenges'."
    },
    {
        "id": "polite_disagreement",
        "title": "Disagreeing Politely in a Meeting",
        "category": "Workplace Communication",
        "difficulty": "Advanced",
        "prompt": "A colleague proposes an approach you believe will cause issues. Express your disagreement constructively and propose an alternative.",
        "tips": "Acknowledge their perspective first ('I see your point, however...'). Avoid hedging words; use diplomatic, assertive phrasing."
    },
    {
        "id": "elevator_pitch",
        "title": "30-Second Elevator Pitch",
        "category": "Fluency & Brevity",
        "difficulty": "Intermediate",
        "prompt": "Deliver a compelling, concise 30-second summary of an idea or service that sparks curiosity.",
        "tips": "Every word counts! Avoid filler words like 'um', 'basically', or 'you know'. Focus on clear impact."
    },
    {
        "id": "free_practice",
        "title": "Free Practice / Custom Topic",
        "category": "Open Practice",
        "difficulty": "All Levels",
        "prompt": "Speak or write freely on any topic of your choice to measure your communication baseline.",
        "tips": "Focus on complete sentences, natural pauses instead of filler words, and varied vocabulary."
    }
]


def _resolve_gemini_key(data: dict) -> str | None:
    """Reads optional Gemini key from request payload or environment variable."""
    req_key = (data or {}).get("gemini_api_key", "")
    if isinstance(req_key, str) and req_key.strip():
        return req_key.strip()
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    return env_key or None


@app.route("/")
def index():
    """Renders the main interactive pro dashboard."""
    return render_template(
        "index.html",
        scenarios=PRACTICE_SCENARIOS,
        interview_tracks=list_tracks(),
    )


@app.route("/api/prompts", methods=["GET"])
def get_prompts():
    """Returns available practice scenarios."""
    return jsonify({"status": "success", "scenarios": PRACTICE_SCENARIOS})


@app.route("/api/analyze", methods=["POST"])
def analyze_communication():
    """Analyzes text/speech transcript, persists to SQLite, and returns structured feedback."""
    try:
        data = request.get_json(force=True) or {}
        text = str(data.get("text", "")).strip()
        duration_seconds = data.get("duration_seconds")
        scenario_title = str(data.get("scenario", "Free Practice"))
        student_name = str(data.get("student_name", "Candidate")).strip() or "Candidate"
        should_save = data.get("save_history", True)
        gemini_key = _resolve_gemini_key(data)

        if not text:
            return jsonify({
                "status": "error",
                "message": "Please provide text or record your speech to evaluate."
            }), 400

        evaluation = engine.full_evaluation(
            text=text,
            duration_seconds=float(duration_seconds) if duration_seconds else None,
            scenario_title=scenario_title,
            gemini_api_key=gemini_key
        )
        evaluation["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if should_save:
            session_id = save_session(evaluation, student_name=student_name, mode="speech_studio")
            evaluation["session_id"] = session_id

        return jsonify({"status": "success", "data": evaluation})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/history", methods=["GET"])
def history_endpoint():
    """Returns saved sessions and cumulative analytics."""
    try:
        limit = int(request.args.get("limit", 30))
        sessions = get_history(limit=max(1, min(limit, 100)))
        analytics = get_analytics_summary()
        return jsonify({
            "status": "success",
            "sessions": sessions,
            "analytics": analytics
        })
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/history/<int:session_id>", methods=["DELETE"])
def delete_history_item(session_id: int):
    """Deletes a specific session from SQLite."""
    removed = delete_session(session_id)
    if not removed:
        return jsonify({"status": "error", "message": "Session not found."}), 404
    return jsonify({"status": "success", "deleted_id": session_id})


@app.route("/api/export/csv", methods=["GET"])
def export_csv():
    """Exports saved communication sessions as a downloadable CSV report."""
    sessions = get_history(limit=500)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Session ID", "Student Name", "Mode", "Scenario", "Overall Score",
        "Grade", "Grammar", "Vocabulary", "Filler Control", "Fluency",
        "Confidence", "Tone", "Word Count", "Fillers", "WPM", "Readability", "Timestamp"
    ])
    for s in sessions:
        writer.writerow([
            s["id"], s["student_name"], s["mode"], s["scenario"], s["overall_score"],
            s["grade"], s["grammar_score"], s["vocab_score"], s["filler_score"],
            s["fluency_score"], s["confidence_score"], s["tone_label"],
            s["word_count"], s["filler_count"], s["wpm"] or "N/A",
            s["readability"], s["created_at"]
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=speaksmart_academic_report.csv"}
    )


@app.route("/api/interview/tracks", methods=["GET"])
def interview_tracks_endpoint():
    """Lists available mock interview tracks."""
    return jsonify({"status": "success", "tracks": list_tracks()})


@app.route("/api/interview/start", methods=["POST"])
def interview_start_endpoint():
    """Initializes a mock interview question set."""
    data = request.get_json(force=True) or {}
    track_id = data.get("track_id", "campus_placement")
    count = int(data.get("count", 3))
    track = get_track_questions(track_id, count=count)
    if not track:
        return jsonify({"status": "error", "message": "Invalid interview track."}), 400
    return jsonify({"status": "success", "track": track})


@app.route("/api/interview/answer", methods=["POST"])
def interview_answer_endpoint():
    """Evaluates a candidate's response to an interview question."""
    try:
        data = request.get_json(force=True) or {}
        track_id = str(data.get("track_id", "campus_placement"))
        question_text = str(data.get("question", "")).strip()
        expected_keywords = data.get("keywords", [])
        answer_text = str(data.get("answer", "")).strip()
        duration_seconds = data.get("duration_seconds")
        student_name = str(data.get("student_name", "Candidate")).strip() or "Candidate"
        gemini_key = _resolve_gemini_key(data)

        if not answer_text:
            return jsonify({"status": "error", "message": "Please provide your interview answer."}), 400

        result = evaluate_interview_answer(
            track_id=track_id,
            question_text=question_text,
            expected_keywords=expected_keywords,
            answer_text=answer_text,
            duration_seconds=float(duration_seconds) if duration_seconds else None,
            nlp_engine=engine,
            gemini_api_key=gemini_key
        )
        if "error" in result:
            return jsonify({"status": "error", "message": result["error"]}), 400

        # Persist individual answer into sessions table for trend tracking
        nlp_data = result["nlp"]
        nlp_data["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_session(nlp_data, student_name=student_name, mode="mock_interview")

        return jsonify({"status": "success", "data": result})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/interview/complete", methods=["POST"])
def interview_complete_endpoint():
    """Saves a completed mock interview summary."""
    data = request.get_json(force=True) or {}
    student_name = str(data.get("student_name", "Candidate")).strip() or "Candidate"
    track_id = str(data.get("track_id", "campus_placement"))
    track_title = str(data.get("track_title", "Mock Interview"))
    question_count = int(data.get("question_count", 0))
    avg_score = float(data.get("avg_score", 0))
    summary = data.get("summary", {})

    record_id = save_interview_session(
        student_name=student_name,
        track_id=track_id,
        track_title=track_title,
        question_count=question_count,
        avg_score=avg_score,
        summary=summary
    )
    return jsonify({"status": "success", "interview_id": record_id})


@app.route("/api/vocab/bank", methods=["GET"])
def vocab_bank_endpoint():
    """Returns curated executive vocabulary cards for pronunciation and practice."""
    return jsonify({"status": "success", "items": VOCAB_TRAINING_BANK})


@app.route("/api/vocab/quiz", methods=["GET"])
def vocab_quiz_endpoint():
    """Generates a randomized vocabulary upgrade quiz."""
    count = int(request.args.get("count", 6))
    return jsonify({"status": "success", "questions": generate_vocab_quiz(count=count)})


@app.route("/api/vocab/attempt", methods=["POST"])
def vocab_attempt_endpoint():
    """Records a user's vocabulary quiz or pronunciation attempt."""
    data = request.get_json(force=True) or {}
    word = str(data.get("word", "")).strip()
    is_correct = bool(data.get("is_correct", False))
    if not word:
        return jsonify({"status": "error", "message": "Word is required."}), 400
    progress = record_vocab_attempt(word, is_correct)
    return jsonify({"status": "success", "progress": progress})


if __name__ == "__main__":
    print("=" * 65)
    print("SpeakSmart AI (Pro Academic Edition) is starting...")
    print("Open your browser and navigate to: http://127.0.0.1:5000")
    print("=" * 65)
    app.run(host="127.0.0.1", port=5000, debug=True)
