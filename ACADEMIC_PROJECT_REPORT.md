# SpeakSmart AI Pro: Communication, Grammar & Mock Interview Platform
**Academic Project Report & Viva Voce Preparation Guide**

---

## 1. Project Abstract
Effective spoken and written communication is a pivotal skill in academia and professional careers. However, students often struggle with hesitant speech, excessive filler words (*"um"*, *"like"*, *"basically"*), grammatical inaccuracies, passive phrasing, and interview anxiety.

**SpeakSmart AI Pro** is an intelligent, full-stack communication coaching and evaluation platform built with **Python**, **Flask**, **SQLite**, and browser-native **Web Speech / Web Audio APIs**. The system works completely offline without requiring paid APIs (while supporting an optional Gemini API key for generative enhancement). It provides:
1. **Speech & Grammar Studio**: Live microphone waveform visualization, filler-word tracking, grammar/passive-voice/run-on auditing, confidence tone scoring, and an automated **Executive Pro Rewrite**.
2. **Adaptive AI Mock Interviewer**: Multi-track voice interviews (*Campus Placement*, *Technical Viva*, *Behavioral STAR*, *Software Engineering*) with Text-to-Speech question narration, content depth scoring, and adaptive follow-up questions.
3. **Vocabulary & Pronunciation Lab**: Phonetic flashcards with normal/slow audio playback and an interactive upgrade quiz persisted to SQLite.
4. **Progress & Analytics Engine**: Persistent SQLite storage (`speaksmart.db`), multi-session trend charts, CSV report export, and printable Academic Evaluation Sheets.

---

## 2. System Architecture

```mermaid
flowchart TD
    A[Student / Candidate] -->|Mic Audio & Text| B[4-Tab Web Dashboard HTML5 / Tailwind / JS]
    B -->|Web Audio API| C[Live Frequency Waveform]
    B -->|Web Speech API + TTS| D[Real-Time Transcription & Voice Narration]
    B -->|REST JSON APIs| E[Flask Server app.py]

    subgraph Python Backend & Storage
        E --> F[NLPEngine nlp_engine.py]
        E --> G[Mock Interviewer interview_engine.py]
        E --> H[(SQLite DB database.py / speaksmart.db)]

        F --> F1[Fillers, Hedges & Confidence Analyzer]
        F --> F2[Grammar, Passive Voice & Run-On Auditor]
        F --> F3[Vocabulary Enhancer & TTR Score]
        F --> F4[Deterministic + Optional Gemini Rewriter]
        G --> F
    end

    H -->|Trends & CSV| B
    F -->|Structured Feedback| B
```

---

## 3. Mathematical Scoring Rubric

### 1. Communication Overall Score ($S_{\text{overall}}$):
$$S_{\text{overall}} = (0.25 \times S_{\text{grammar}}) + (0.25 \times S_{\text{vocab}}) + (0.25 \times S_{\text{fillers}}) + (0.25 \times S_{\text{fluency}})$$

### 2. Interview Readiness Score ($S_{\text{interview}}$):
Combines spoken delivery ($S_{\text{overall}}$) with answer completeness & STAR/technical keyword coverage ($S_{\text{content}}$):
$$S_{\text{interview}} = (0.65 \times S_{\text{overall}}) + (0.35 \times S_{\text{content}})$$

### 3. Confidence & Assertiveness Score ($S_{\text{confidence}}$):
Starts from a neutral baseline ($76$), rewarding assertive leadership/action verbs ($+6$ each) and penalizing tentative hedging phrases such as *"maybe"*, *"I guess"*, *"sort of"* ($-8$ each), clamped to $[30, 100]$.

---

## 4. College Viva Voce / Oral Examination Q&A

### Q1: What makes this project "advanced" compared to a basic grammar checker?
> **Answer**: "Beyond rule-based grammar checks, SpeakSmart AI Pro integrates four cohesive modules backed by SQLite persistence: a real-time Web Audio waveform visualizer, a deterministic Executive Auto-Rewriter (with optional Gemini API fallback), a confidence and passive-voice tone analyzer, an adaptive voice-enabled Mock Interview simulator, and chronological progress analytics with CSV/PDF export."

### Q2: How do you prevent XSS (Cross-Site Scripting) when highlighting user transcripts?
> **Answer**: "Instead of injecting raw HTML strings via `innerHTML`, our backend returns structured non-overlapping token segments (`type`, `text`, `tooltip`), and the frontend constructs DOM `<span>` nodes safely using `document.createElement` and `.textContent`."

### Q3: How does the Mock Interviewer generate follow-up questions offline?
> **Answer**: "It evaluates the candidate's answer length, technical/STAR keyword coverage, and detects missing outcomes (such as measurable impact or team alignment). Based on what is missing or mentioned, it selects a targeted follow-up probe—and can optionally delegate to Gemini when an API key is configured."

### Q4: Why did you choose SQLite for data persistence?
> **Answer**: "SQLite is embedded directly into Python's standard library, requires zero external server configuration for academic demos, ensures student data remains private locally, and supports full SQL aggregation queries for trend charts and CSV exports."

### Q5: How do you verify software reliability?
> **Answer**: "We maintain an automated unit and API integration test suite (`test_nlp.py` and `test_api.py`) using Python's `unittest` framework and Flask's `test_client()`, testing NLP rules, SQLite persistence in isolated temporary databases, and all REST API endpoints."
