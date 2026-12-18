"""
SpeakSmart AI - Adaptive Mock Interview Engine
Provides multi-track interviews, STAR-method/technical depth scoring,
and adaptive follow-up question generation (local + optional Gemini AI).
"""

import json
import re
import urllib.error
import urllib.request

INTERVIEW_TRACKS = {
    "campus_placement": {
        "id": "campus_placement",
        "title": "Campus Placement & HR Readiness",
        "description": "Practice essential HR questions for college placements and entry-level roles.",
        "questions": [
            {
                "question": "Tell me about yourself and what sparked your interest in your field of study.",
                "focus": "Clarity, Confidence, Structure",
                "keywords": ["study", "degree", "project", "skill", "interest", "passion", "learn", "goal"],
                "tip": "Use Present-Past-Future order: your current academic focus, key projects, and career goals."
            },
            {
                "question": "What is your greatest strength, and how have you demonstrated it in a team or project?",
                "focus": "Evidence & Assertive Tone",
                "keywords": ["team", "example", "project", "helped", "built", "led", "achieved", "result"],
                "tip": "Back up your strength with one concrete real-world example rather than just listing adjectives."
            },
            {
                "question": "Describe a weakness or skill gap you noticed in yourself and what steps you took to improve it.",
                "focus": "Self-Awareness & Growth Mindset",
                "keywords": ["improve", "practice", "learned", "challenge", "step", "better", "progress"],
                "tip": "Spend 20% on the weakness and 80% on the concrete actions you took to overcome it."
            },
            {
                "question": "Where do you see yourself growing professionally over the next two to three years?",
                "focus": "Vision & Professional Vocabulary",
                "keywords": ["grow", "learn", "contribute", "role", "skill", "build", "impact", "team"],
                "tip": "Connect your personal learning goals to how you want to add value to an organization."
            },
            {
                "question": "Why should we select you over other candidates with similar academic grades?",
                "focus": "Persuasion & Confidence",
                "keywords": ["project", "adapt", "problem", "practical", "dedication", "solve", "deliver"],
                "tip": "Highlight practical execution, adaptability, and communication—avoid hedging words like 'maybe'."
            }
        ]
    },
    "technical_viva": {
        "id": "technical_viva",
        "title": "Academic Project Defense & Technical Viva",
        "description": "Defend your software architecture, algorithms, and testing choices in front of examiners.",
        "questions": [
            {
                "question": "Briefly summarize the problem statement of your project and why existing solutions fall short.",
                "focus": "Problem Framing & Vocabulary",
                "keywords": ["problem", "solution", "gap", "cost", "manual", "automated", "user", "improve"],
                "tip": "State who experiences the problem, why it matters, and your core innovation in 2-3 crisp sentences."
            },
            {
                "question": "Walk me through the system architecture and explain why you chose this technology stack.",
                "focus": "Technical Precision & Fluency",
                "keywords": ["backend", "frontend", "database", "api", "python", "architecture", "module", "because"],
                "tip": "Explain the flow from user input to backend processing and storage, stating clear reasons for each choice."
            },
            {
                "question": "What was the hardest technical bug or bottleneck you encountered, and how did you resolve it?",
                "focus": "Troubleshooting & Active Voice",
                "keywords": ["bug", "error", "issue", "debug", "test", "fixed", "resolved", "solution"],
                "tip": "Use active verbs like 'diagnosed', 'isolated', and 'rectified' instead of passive phrasing."
            },
            {
                "question": "How did you validate and test your application to ensure reliability and accuracy?",
                "focus": "Quality Assurance & Evidence",
                "keywords": ["test", "unit", "integration", "verify", "accuracy", "edge", "case", "result"],
                "tip": "Mention specific test cases, boundary conditions, and measurable verification results."
            },
            {
                "question": "If given another semester, what advanced features or scalability upgrades would you implement?",
                "focus": "Forward Thinking & Scalability",
                "keywords": ["future", "scale", "cloud", "model", "security", "performance", "integrate"],
                "tip": "Discuss realistic extensions such as cloud deployment, caching, or advanced ML models."
            }
        ]
    },
    "behavioral_star": {
        "id": "behavioral_star",
        "title": "Behavioral & Leadership (STAR Method)",
        "description": "Master Situation, Task, Action, and Result storytelling for top company interviews.",
        "questions": [
            {
                "question": "Tell me about a time you faced a tight deadline on a group assignment. How did you handle it?",
                "focus": "STAR Completeness",
                "keywords": ["situation", "deadline", "task", "action", "divided", "completed", "result", "time"],
                "tip": "Clearly cover Situation, Task, Action you personally took, and the final Result."
            },
            {
                "question": "Describe a situation where a teammate disagreed with your approach. How did you resolve the conflict?",
                "focus": "Diplomacy & Collaboration",
                "keywords": ["listen", "perspective", "compromise", "data", "agreed", "collaborated", "outcome"],
                "tip": "Show empathy and objectivity—explain how you evaluated pros and cons together."
            },
            {
                "question": "Give an example of when you took initiative without being asked to solve an unexpected issue.",
                "focus": "Ownership & Assertiveness",
                "keywords": ["noticed", "initiative", "created", "solved", "improved", "impact", "saved"],
                "tip": "Emphasize your proactive decision and the positive impact it produced."
            }
        ]
    },
    "software_eng": {
        "id": "software_eng",
        "title": "Software Engineering Communication",
        "description": "Explain technical trade-offs, APIs, and debugging clearly to peers and managers.",
        "questions": [
            {
                "question": "How would you explain what a REST API is to a non-technical project manager?",
                "focus": "Simplification & Analogies",
                "keywords": ["request", "response", "bridge", "waiter", "server", "data", "client", "format"],
                "tip": "Use a clean real-world analogy (like a restaurant waiter) and avoid unexplained jargon."
            },
            {
                "question": "When choosing between a SQL database like SQLite/PostgreSQL and a NoSQL store, what factors guide your decision?",
                "focus": "Structured Comparison",
                "keywords": ["schema", "structured", "relation", "scale", "flexible", "query", "consistency"],
                "tip": "Organize your answer clearly: 'First, consider data structure; second, consider scalability...'"
            },
            {
                "question": "How do you ensure the code you write is maintainable for other developers on your team?",
                "focus": "Engineering Best Practices",
                "keywords": ["clean", "comment", "modular", "function", "test", "naming", "documentation", "review"],
                "tip": "Mention modular functions, meaningful names, automated tests, and concise docstrings."
            }
        ]
    }
}


def list_tracks() -> list[dict]:
    """Returns summary metadata for all interview tracks."""
    return [
        {
            "id": t["id"],
            "title": t["title"],
            "description": t["description"],
            "total_questions": len(t["questions"])
        }
        for t in INTERVIEW_TRACKS.values()
    ]


def get_track_questions(track_id: str, count: int = 3) -> dict | None:
    """Returns a track with up to `count` questions."""
    track = INTERVIEW_TRACKS.get(track_id)
    if not track:
        return None
    selected = track["questions"][:max(1, min(count, len(track["questions"])))]
    return {
        "id": track["id"],
        "title": track["title"],
        "description": track["description"],
        "questions": selected
    }


def evaluate_interview_answer(
    track_id: str,
    question_text: str,
    expected_keywords: list[str],
    answer_text: str,
    duration_seconds: float | None,
    nlp_engine,
    gemini_api_key: str = None
) -> dict:
    """Evaluates a candidate's interview response for both delivery and content depth."""
    nlp_result = nlp_engine.full_evaluation(
        text=answer_text,
        duration_seconds=duration_seconds,
        scenario_title=f"Mock Interview ({track_id})",
        gemini_api_key=gemini_api_key
    )
    if "error" in nlp_result:
        return nlp_result

    lowered = answer_text.lower()
    word_count = nlp_result["metrics"]["word_count"]

    # Content Relevance & Depth Score
    matched_keywords = [kw for kw in expected_keywords if re.search(rf"\b{re.escape(kw)}\w*\b", lowered)]
    kw_ratio = (len(matched_keywords) / len(expected_keywords)) if expected_keywords else 0.5

    # Length adequacy: ideal interview response is ~35-120 words
    if word_count >= 35:
        length_score = 100.0
    elif word_count >= 18:
        length_score = 75.0
    elif word_count >= 8:
        length_score = 55.0
    else:
        length_score = 30.0

    content_score = round(min(100.0, (kw_ratio * 65.0) + (length_score * 0.45)), 1)

    # Interview Readiness blends Communication Delivery (65%) + Content Depth (35%)
    interview_score = round(
        (nlp_result["overall_score"] * 0.65) + (content_score * 0.35),
        1
    )

    # Construct adaptive follow-up question
    follow_up = _generate_follow_up(
        question_text=question_text,
        answer_text=answer_text,
        word_count=word_count,
        matched_keywords=matched_keywords,
        gemini_api_key=gemini_api_key
    )

    content_feedback = []
    if word_count < 25:
        content_feedback.append("Your answer is quite brief. Expand with a specific example and measurable outcome.")
    if kw_ratio < 0.3:
        missing = [k for k in expected_keywords if k not in matched_keywords][:3]
        content_feedback.append(f"Consider weaving in concrete details around: {', '.join(missing)}.")
    if not content_feedback:
        content_feedback.append("Strong structured response covering key expectations clearly.")

    return {
        "interview_score": interview_score,
        "content_score": content_score,
        "matched_keywords": matched_keywords,
        "content_feedback": content_feedback,
        "follow_up_question": follow_up,
        "nlp": nlp_result
    }


def _generate_follow_up(
    question_text: str,
    answer_text: str,
    word_count: int,
    matched_keywords: list[str],
    gemini_api_key: str = None
) -> str:
    """Generates a contextual follow-up question locally or via optional Gemini API."""
    if gemini_api_key and gemini_api_key.strip():
        ai_follow_up = _call_gemini_followup(question_text, answer_text, gemini_api_key.strip())
        if ai_follow_up:
            return ai_follow_up

    lowered = answer_text.lower()
    if word_count < 20:
        return "Could you elaborate further and walk me through one specific example from your experience?"
    if not any(w in lowered for w in ["result", "impact", "outcome", "achieved", "improved", "percent", "%"]):
        return "What was the measurable outcome or impact of the action you took?"
    if any(w in lowered for w in ["python", "database", "sql", "api", "flask", "model", "algorithm"]):
        return "What alternative design or trade-off did you consider before finalizing that technical choice?"
    if any(w in lowered for w in ["team", "group", "colleague", "member"]):
        return "How did you align your teammates and track individual responsibilities during that process?"
    return "If you were to repeat that experience today, what is one thing you would do differently?"


def _call_gemini_followup(question_text: str, answer_text: str, api_key: str) -> str | None:
    """Calls Gemini REST API to craft an intelligent interviewer follow-up question."""
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={api_key}"
    )
    prompt = (
        "You are an encouraging yet sharp technical & HR interviewer. "
        f"Original Question: {question_text}\n"
        f"Candidate Answer: {answer_text}\n\n"
        "Ask ONE concise, insightful follow-up question (max 25 words) probing deeper into their answer. "
        "Return ONLY the question text."
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.5, "maxOutputTokens": 80}
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            candidates = body.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts and "text" in parts[0]:
                    return parts[0]["text"].strip()
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        return None
    return None
