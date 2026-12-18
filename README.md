# SpeakSmart AI Pro 🎙️🧠
**Advanced Communication, Grammar, Mock Interview & Fluency Platform (Academic Capstone Edition)**

SpeakSmart AI Pro is a full-featured, offline-ready communication enhancement platform built with **Python**, **Flask**, **SQLite**, and modern **Web Speech & Web Audio APIs**.

---

## 🌟 Pro Features
1. **🎙️ Speech & Grammar Studio**:
   - Real-time voice dictation + **Live Audio Waveform Visualizer** (`Web Audio API`).
   - **Smart Auto-Rewriter**: Side-by-side comparison of your draft vs. an executive-ready rewrite (works 100% locally via deterministic NLP, with optional Gemini AI enhancement in Settings).
   - **Grammar & Style Audit**: Subject-verb agreement, redundancies, prepositions, run-on sentences, and **passive voice detection**.
   - **Filler Word & Confidence Analyzer**: Detects fillers (`"um"`, `"basically"`, `"you know"`) and hedging language (`"maybe"`, `"I guess"`) vs. assertive action verbs.
   - **Printable Academic Evaluation Sheet**: Official university-style PDF/print scorecard.
2. **🤖 AI Mock Interviewer (Voice Q&A)**:
   - 4 curated tracks (*Campus Placement & HR*, *Academic Project Defense / Technical Viva*, *Behavioral STAR Method*, *Software Engineering*).
   - Reads questions aloud using **Speech Synthesis (TTS)**.
   - Evaluates fluency + STAR/keyword content depth and asks an **adaptive follow-up question**.
3. **💎 Vocabulary & Pronunciation Lab**:
   - Interactive multiple-choice **Executive Word Upgrade Quiz** with SQLite mastery tracking.
   - Pronunciation flashcards with phonetic guides and **Normal (1.0x) / Slow (0.7x)** audio playback.
4. **📈 Progress & SQLite Analytics**:
   - Persistent local database (`speaksmart.db`) tracking scores across sessions.
   - Interactive **Score Progression Line Chart** and **CSV Report Export**.

---

## 🚀 How to Run in VS Code or Terminal

1. Open folder `C:\Users\Manish Rangdaar\.gemini\antigravity\scratch\speaksmart-ai` in VS Code.
2. Open the VS Code terminal (`Ctrl + ~`) and run:
   ```powershell
   py app.py
   ```
   *(Or double-click `run.bat` in Windows File Explorer.)*
3. Open **Google Chrome** or **Microsoft Edge** and visit:
   ```
   http://127.0.0.1:5000
   ```

---

## 🧪 Automated Tests
Run all 11 unit and API integration tests:
```powershell
py -m unittest test_nlp.py test_api.py -v
```

---

## 📂 Project Structure
```
speaksmart-ai/
├── app.py                      # Flask REST API server & CSV export
├── nlp_engine.py               # NLP analyzer, passive voice, confidence & rewriter
├── interview_engine.py         # Adaptive multi-track mock interview engine
├── database.py                 # SQLite persistence & analytics queries
├── requirements.txt            # Python dependencies (Flask, textstat)
├── run.bat                     # Windows one-click launcher
├── test_nlp.py                 # NLP & quiz unit tests
├── test_api.py                 # Flask API & SQLite integration tests
├── ACADEMIC_PROJECT_REPORT.md  # Formal Academic Report & Viva Voce Guide
├── README.md                   # Quickstart guide
├── templates/
│   └── index.html              # 4-tab Pro dashboard & native <dialog> modals
└── static/
    ├── css/styles.css          # Glassmorphism UI, focus rings & print layout
    └── js/app.js               # Audio waveform, TTS, Chart.js & safe DOM UI
```
