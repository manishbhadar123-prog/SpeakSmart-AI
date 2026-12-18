"""
SpeakSmart AI - Advanced Natural Language Processing & Fluency Analysis Engine
Handles grammar auditing, passive voice & run-on detection, vocabulary enhancement,
filler-word detection, confidence/tone scoring, deterministic + optional AI pro-rewriting,
and readability assessment.
"""

import json
import random
import re
import urllib.error
import urllib.request

try:
    import textstat
    HAS_TEXTSTAT = True
except ImportError:
    HAS_TEXTSTAT = False


# 1. FILLER WORDS & PHRASES CONFIGURATION
FILLER_WORDS = [
    "um", "uh", "er", "ah", "erm", "like", "actually", "basically",
    "literally", "honestly", "seriously", "totally", "right", "okay so"
]

FILLER_PHRASES = [
    "you know", "i mean", "sort of", "kind of", "at the end of the day",
    "to be honest", "as a matter of fact", "believe me", "needless to say",
    "at this point in time", "for what it's worth"
]

# 2. WEAK TO STRONG VOCABULARY DICTIONARY
VOCAB_UPGRADES = {
    "good": ["effective", "exceptional", "proficient", "constructive", "valuable"],
    "bad": ["suboptimal", "adverse", "deficient", "detrimental", "unfavorable"],
    "very good": ["exemplary", "outstanding", "superb", "distinguished"],
    "very bad": ["catastrophic", "deplorable", "grievous", "severely flawed"],
    "very big": ["substantial", "extensive", "monumental", "colossal"],
    "very small": ["diminutive", "compact", "microscopic", "negligible"],
    "very hard": ["arduous", "demanding", "rigorous", "formidable"],
    "very easy": ["straightforward", "effortless", "uncomplicated"],
    "very important": ["crucial", "paramount", "pivotal", "vital", "essential"],
    "very happy": ["delighted", "thrilled", "gratified", "exuberant"],
    "very sad": ["disheartened", "crestfallen", "despondent"],
    "very fast": ["rapid", "swift", "expeditious", "accelerated"],
    "very slow": ["sluggish", "gradual", "leisurely"],
    "very clear": ["lucid", "unambiguous", "transparent", "articulate"],
    "a lot of": ["numerous", "substantial", "an abundance of", "myriad"],
    "help": ["facilitate", "assist", "empower", "collaborate"],
    "think": ["consider", "postulate", "contemplate", "surmise", "anticipate"],
    "make": ["generate", "fabricate", "establish", "formulate", "construct"],
    "show": ["demonstrate", "illustrate", "exhibit", "manifest", "delineate"],
    "problem": ["complication", "challenge", "impediment", "obstacle", "dilemma"],
    "start": ["commence", "initiate", "embark upon", "instigate"],
    "finish": ["conclude", "culminate", "finalize", "accomplish"],
    "change": ["transform", "modify", "adapt", "revolutionize"],
    "get": ["acquire", "obtain", "derive", "attain", "procure"],
    "tell": ["articulate", "convey", "disclose", "communicate"],
    "need": ["require", "necessitate", "mandate"],
    "big": ["significant", "prominent", "extensive", "considerable"],
    "small": ["minor", "modest", "incremental"],
    "interesting": ["compelling", "engaging", "intriguing", "thought-provoking"],
    "different": ["distinct", "disparate", "divergent", "novel"],
    "use": ["utilize", "leverage", "employ", "harness"],
    "fix": ["resolve", "remediate", "rectify", "address"],
    "check": ["verify", "evaluate", "inspect", "audit"],
}

# 3. GRAMMAR RULES AND COMMON ERROR PATTERNS
GRAMMAR_PATTERNS = [
    # Redundant phrases
    {
        "pattern": r"\b(revert back)\b",
        "replacement": "revert",
        "auto_fix": "revert",
        "category": "Redundancy",
        "explanation": "'Revert' already means to go back or return. Saying 'revert back' is redundant."
    },
    {
        "pattern": r"\b(advance forward)\b",
        "replacement": "advance",
        "auto_fix": "advance",
        "category": "Redundancy",
        "explanation": "'Advance' already means moving forward."
    },
    {
        "pattern": r"\b(repeat again)\b",
        "replacement": "repeat",
        "auto_fix": "repeat",
        "category": "Redundancy",
        "explanation": "'Repeat' already implies doing or saying something again."
    },
    {
        "pattern": r"\b(past history)\b",
        "replacement": "history",
        "auto_fix": "history",
        "category": "Redundancy",
        "explanation": "History refers exclusively to past events; 'past' is unnecessary."
    },
    {
        "pattern": r"\b(end result)\b",
        "replacement": "result",
        "auto_fix": "result",
        "category": "Redundancy",
        "explanation": "A result is inherently the outcome at the end."
    },
    {
        "pattern": r"\b(free gift)\b",
        "replacement": "gift",
        "auto_fix": "gift",
        "category": "Redundancy",
        "explanation": "A gift is by definition free."
    },

    # Incorrect preposition usage
    {
        "pattern": r"\b(discuss about)\b",
        "replacement": "discuss",
        "auto_fix": "discuss",
        "category": "Preposition Misuse",
        "explanation": "'Discuss' is a transitive verb that directly takes an object. Use 'discuss the topic' instead of 'discuss about the topic'."
    },
    {
        "pattern": r"\b(cope up with)\b",
        "replacement": "cope with",
        "auto_fix": "cope with",
        "category": "Idiom Error",
        "explanation": "The standard English idiom is 'cope with', not 'cope up with'."
    },
    {
        "pattern": r"\b(order for (\w+))\b",
        "replacement": r"order \2",
        "auto_fix": r"order \2",
        "category": "Preposition Misuse",
        "explanation": "'Order' as a verb does not take 'for' when ordering items (e.g., 'order coffee' not 'order for coffee')."
    },
    {
        "pattern": r"\b(comprise of)\b",
        "replacement": "comprise / consist of",
        "auto_fix": "consist of",
        "category": "Phrasing",
        "explanation": "The whole comprises the parts, or consists of the parts. Avoid 'comprise of'."
    },
    {
        "pattern": r"\b(listen me)\b",
        "replacement": "listen to me",
        "auto_fix": "listen to me",
        "category": "Preposition Misuse",
        "explanation": "'Listen' requires the preposition 'to' before a person or sound."
    },
    {
        "pattern": r"\b(explain me)\b",
        "replacement": "explain to me",
        "auto_fix": "explain to me",
        "category": "Preposition Misuse",
        "explanation": "Use 'explain to me' or 'explain this to me'."
    },
    {
        "pattern": r"\b(congratulations for)\b",
        "replacement": "congratulations on",
        "auto_fix": "congratulations on",
        "category": "Preposition Misuse",
        "explanation": "One offers congratulations 'on' an achievement, not 'for'."
    },

    # Subject-verb agreement / verb tense errors
    {
        "pattern": r"\b(he|she|it) (do) not\b",
        "replacement": r"\1 does not",
        "auto_fix": r"\1 does not",
        "category": "Subject-Verb Agreement",
        "explanation": "Third-person singular subjects (he, she, it) require 'does', not 'do'."
    },
    {
        "pattern": r"\b(he|she|it) (have)\b",
        "replacement": r"\1 has",
        "auto_fix": r"\1 has",
        "category": "Subject-Verb Agreement",
        "explanation": "Third-person singular subjects take 'has', not 'have'."
    },
    {
        "pattern": r"\b(he|she|it) (go)\b",
        "replacement": r"\1 goes",
        "auto_fix": r"\1 goes",
        "category": "Subject-Verb Agreement",
        "explanation": "Third-person singular present tense requires 'goes'."
    },
    {
        "pattern": r"\b(they|we|you) (was)\b",
        "replacement": r"\1 were",
        "auto_fix": r"\1 were",
        "category": "Subject-Verb Agreement",
        "explanation": "Plural subjects and 'you' require 'were', not 'was'."
    },
    {
        "pattern": r"\b(does not has)\b",
        "replacement": "does not have",
        "auto_fix": "does not have",
        "category": "Auxiliary Verb Error",
        "explanation": "After auxiliary verb 'does/does not', use the base form 'have'."
    },
    {
        "pattern": r"\b(did not (\w+)ed)\b",
        "replacement": "did not + base verb",
        "auto_fix": None,
        "category": "Tense Agreement",
        "explanation": "After 'did not', use the base infinitive verb, not the past tense."
    },
    {
        "pattern": r"\b(did went)\b",
        "replacement": "did go / went",
        "auto_fix": "went",
        "category": "Double Past Tense",
        "explanation": "Do not combine 'did' with past tense 'went'; use 'went' or 'did go'."
    },

    # Double negatives
    {
        "pattern": r"\b(don't know nothing|doesn't know nothing)\b",
        "replacement": "doesn't know anything",
        "auto_fix": "doesn't know anything",
        "category": "Double Negative",
        "explanation": "Avoid double negatives in professional English. Use 'anything' instead of 'nothing'."
    },
    {
        "pattern": r"\b(can't see nobody)\b",
        "replacement": "can't see anybody",
        "auto_fix": "can't see anybody",
        "category": "Double Negative",
        "explanation": "Use 'anybody' with negative verbs."
    },
    {
        "pattern": r"\b(hardly never)\b",
        "replacement": "hardly ever",
        "auto_fix": "hardly ever",
        "category": "Double Negative",
        "explanation": "'Hardly' already has a negative connotation; pair with 'ever'."
    },

    # Common phrasing issues
    {
        "pattern": r"\b(myself (\w+))\b",
        "replacement": r"I am \2 / My name is \2",
        "auto_fix": r"My name is \2",
        "category": "Self-Introduction",
        "explanation": "Starting an introduction with 'Myself [Name]' is grammatically incorrect. Use 'My name is...' or 'I am...'."
    },
    {
        "pattern": r"\b(one of my friend)\b",
        "replacement": "one of my friends",
        "auto_fix": "one of my friends",
        "category": "Pluralization",
        "explanation": "'One of' must be followed by a plural noun ('one of my friends')."
    },
    {
        "pattern": r"\b(more better)\b",
        "replacement": "much better / better",
        "auto_fix": "much better",
        "category": "Double Comparative",
        "explanation": "'Better' is already comparative; do not pair it with 'more'."
    },
    {
        "pattern": r"\b(didn't knew)\b",
        "replacement": "didn't know",
        "auto_fix": "didn't know",
        "category": "Tense Agreement",
        "explanation": "After 'didn't', always use the base verb 'know'."
    },
]

# 4. CONFIDENCE & TONE LEXICON
HEDGING_PHRASES = [
    "maybe", "perhaps", "i guess", "sort of", "kind of", "just wanted to",
    "not sure", "probably", "try to", "hopefully", "i think maybe", "sorry"
]

ASSERTIVE_WORDS = [
    "achieved", "architected", "built", "collaborated", "constructed", "delivered",
    "demonstrates", "designed", "developed", "engineered", "established", "evaluated",
    "executed", "facilitated", "implemented", "improved", "initiated", "led",
    "optimized", "organized", "proposed", "recommended", "resolved", "streamlined",
    "validated", "verified"
]

# 5. EXECUTIVE VOCABULARY & PRONUNCIATION TRAINING BANK
VOCAB_TRAINING_BANK = [
    {
        "word": "Articulate",
        "phonetic": "/ɑːrˈtɪk.jə.lət/",
        "part_of_speech": "Adjective",
        "replaces": "good at talking",
        "meaning": "Having the ability to speak fluently, clearly, and coherently.",
        "example": "She gave an articulate explanation of the neural network architecture.",
        "distractors": ["Hesitant", "Verbose", "Ambiguous"]
    },
    {
        "word": "Mitigate",
        "phonetic": "/ˈmɪt.ɪ.ɡeɪt/",
        "part_of_speech": "Verb",
        "replaces": "make less bad",
        "meaning": "To make something harmful, unpleasant, or bad less severe or serious.",
        "example": "We added input validation to mitigate security vulnerabilities.",
        "distractors": ["Aggravate", "Ignore", "Postpone"]
    },
    {
        "word": "Paramount",
        "phonetic": "/ˈpær.ə.maʊnt/",
        "part_of_speech": "Adjective",
        "replaces": "very important",
        "meaning": "More important than anything else; supreme.",
        "example": "Data privacy is of paramount importance in healthcare applications.",
        "distractors": ["Trivial", "Optional", "Secondary"]
    },
    {
        "word": "Facilitate",
        "phonetic": "/fəˈsɪl.ɪ.teɪt/",
        "part_of_speech": "Verb",
        "replaces": "help",
        "meaning": "To make an action or process easier or smoother.",
        "example": "The automated pipeline facilitates rapid testing across modules.",
        "distractors": ["Obstruct", "Complicate", "Abandon"]
    },
    {
        "word": "Exemplary",
        "phonetic": "/ɪɡˈzem.plər.i/",
        "part_of_speech": "Adjective",
        "replaces": "very good",
        "meaning": "Serving as a desirable model; representing the best of its kind.",
        "example": "Our team maintained exemplary documentation throughout the semester.",
        "distractors": ["Mediocre", "Careless", "Substandard"]
    },
    {
        "word": "Impediment",
        "phonetic": "/ɪmˈped.ɪ.mənt/",
        "part_of_speech": "Noun",
        "replaces": "big problem",
        "meaning": "A hindrance or obstruction in doing something.",
        "example": "Network latency was the primary impediment to real-time syncing.",
        "distractors": ["Catalyst", "Advantage", "Breakthrough"]
    },
    {
        "word": "Substantial",
        "phonetic": "/səbˈstæn.ʃəl/",
        "part_of_speech": "Adjective",
        "replaces": "very big / a lot of",
        "meaning": "Of considerable importance, size, or worth.",
        "example": "Caching produced a substantial improvement in API response time.",
        "distractors": ["Negligible", "Fragile", "Minute"]
    },
    {
        "word": "Lucid",
        "phonetic": "/ˈluː.sɪd/",
        "part_of_speech": "Adjective",
        "replaces": "very clear",
        "meaning": "Expressed clearly; easy to understand.",
        "example": "The presenter offered a lucid overview of the database schema.",
        "distractors": ["Cryptic", "Muddled", "Vague"]
    },
    {
        "word": "Leverage",
        "phonetic": "/ˈlev.ər.ɪdʒ/",
        "part_of_speech": "Verb",
        "replaces": "use",
        "meaning": "To use something to maximum advantage.",
        "example": "We leveraged Python NLP libraries to analyze student transcripts.",
        "distractors": ["Discard", "Neglect", "Squander"]
    },
    {
        "word": "Rectify",
        "phonetic": "/ˈrek.tɪ.faɪ/",
        "part_of_speech": "Verb",
        "replaces": "fix",
        "meaning": "To put something right; correct an error or defect.",
        "example": "Unit tests helped us rectify edge-case parsing bugs early.",
        "distractors": ["Corrupt", "Worsen", "Overlook"]
    },
    {
        "word": "Expeditious",
        "phonetic": "/ˌek.spəˈdɪʃ.əs/",
        "part_of_speech": "Adjective",
        "replaces": "very fast",
        "meaning": "Done with speed and efficiency.",
        "example": "Local regex processing ensures expeditious feedback without server lag.",
        "distractors": ["Sluggish", "Delayed", "Lethargic"]
    },
    {
        "word": "Postulate",
        "phonetic": "/ˈpɒs.tʃə.leɪt/",
        "part_of_speech": "Verb",
        "replaces": "think / guess",
        "meaning": "To suggest or assume the existence or truth of something as a basis for reasoning.",
        "example": "Based on the error logs, we postulated a timeout issue.",
        "distractors": ["Refute", "Forget", "Dismiss"]
    }
]


class NLPEngine:
    """Core & Advanced NLP analysis engine for communication evaluation."""

    def analyze_fillers(self, text: str) -> dict:
        """Identifies and counts filler words and phrases."""
        lowered = text.lower()
        filler_counts = {}
        filler_matches = []
        total_fillers = 0

        for phrase in FILLER_PHRASES:
            pattern = rf"\b{re.escape(phrase)}\b"
            for match in re.finditer(pattern, lowered):
                filler_counts[phrase] = filler_counts.get(phrase, 0) + 1
                filler_matches.append({
                    "phrase": phrase,
                    "start": match.start(),
                    "end": match.end(),
                    "type": "filler_phrase"
                })
                total_fillers += 1

        for word in FILLER_WORDS:
            pattern = rf"\b{re.escape(word)}\b"
            for match in re.finditer(pattern, lowered):
                start, end = match.start(), match.end()
                overlap = any(m["start"] <= start and m["end"] >= end for m in filler_matches)
                if not overlap:
                    filler_counts[word] = filler_counts.get(word, 0) + 1
                    filler_matches.append({
                        "phrase": word,
                        "start": start,
                        "end": end,
                        "type": "filler_word"
                    })
                    total_fillers += 1

        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)
        filler_ratio = (total_fillers / word_count * 100) if word_count > 0 else 0.0

        if filler_ratio <= 1.0:
            score = 100
        elif filler_ratio <= 3.0:
            score = 90 - (filler_ratio - 1.0) * 7.5
        elif filler_ratio <= 7.0:
            score = 75 - (filler_ratio - 3.0) * 6.25
        else:
            score = max(20, 50 - (filler_ratio - 7.0) * 4)

        return {
            "total_fillers": total_fillers,
            "filler_ratio": round(filler_ratio, 1),
            "filler_counts": filler_counts,
            "score": round(score, 1),
            "matches": filler_matches
        }

    def analyze_grammar(self, text: str) -> dict:
        """Identifies grammatical, stylistic, passive voice, and structural issues."""
        issues = []
        lowered = text.lower()

        for item in GRAMMAR_PATTERNS:
            pattern = item["pattern"]
            for match in re.finditer(pattern, lowered, flags=re.IGNORECASE):
                replacement = item["replacement"]
                if "\\" in replacement:
                    try:
                        replacement = match.expand(replacement)
                    except re.error:
                        pass
                issues.append({
                    "matched": text[match.start():match.end()],
                    "start": match.start(),
                    "end": match.end(),
                    "replacement": replacement,
                    "category": item["category"],
                    "explanation": item["explanation"]
                })

        # Lowercase 'i' as standalone pronoun
        for match in re.finditer(r"\b(i)\b", text):
            issues.append({
                "matched": "i",
                "start": match.start(),
                "end": match.end(),
                "replacement": "I",
                "category": "Capitalization",
                "explanation": "The personal pronoun 'I' should always be capitalized."
            })

        # Passive voice heuristic detection (be-verb + past participle)
        passive_matches = []
        passive_pattern = r"\b(is|are|was|were|be|been)\s+((?:\w+(?:ed|en))|built|made|done|written|given|shown|taken|known|seen)\b"
        for match in re.finditer(passive_pattern, lowered):
            participle = match.group(2)
            if participle in {"good", "interested", "excited", "happy", "ready", "tired", "pleased", "delighted", "used"}:
                continue
            passive_matches.append({
                "phrase": text[match.start():match.end()],
                "start": match.start(),
                "end": match.end()
            })

        # Long / run-on sentence check
        sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
        total_sentences = len(sentences)
        run_on_sentences = [
            s for s in sentences if len(re.findall(r"\b\w+\b", s)) > 28
        ]

        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)

        penalty_per_issue = 12 if word_count < 50 else (8 if word_count < 150 else 5)
        raw_score = 100 - (len(issues) * penalty_per_issue) - (len(run_on_sentences) * 4)
        grammar_score = max(25, min(100, raw_score))

        return {
            "total_issues": len(issues),
            "issues": issues,
            "passive_voice": passive_matches,
            "passive_count": len(passive_matches),
            "run_on_count": len(run_on_sentences),
            "score": round(grammar_score, 1),
            "sentence_count": total_sentences
        }

    def analyze_vocabulary(self, text: str) -> dict:
        """Analyzes vocabulary sophistication and offers contextual upgrades."""
        lowered = text.lower()
        suggestions = []
        words = re.findall(r"\b[a-z']+\b", lowered)
        total_words = len(words)

        checked_spans = []
        for phrase, upgrades in VOCAB_UPGRADES.items():
            if " " in phrase:
                pattern = rf"\b{re.escape(phrase)}\b"
                for match in re.finditer(pattern, lowered):
                    checked_spans.append((match.start(), match.end()))
                    suggestions.append({
                        "original": text[match.start():match.end()],
                        "start": match.start(),
                        "end": match.end(),
                        "suggestions": upgrades[:3],
                        "context": f"Replace '{match.group(0)}' with a more articulate, professional term."
                    })

        for phrase, upgrades in VOCAB_UPGRADES.items():
            if " " not in phrase:
                pattern = rf"\b{re.escape(phrase)}\b"
                for match in re.finditer(pattern, lowered):
                    start, end = match.start(), match.end()
                    if not any(s <= start and end <= e for s, e in checked_spans):
                        suggestions.append({
                            "original": text[match.start():match.end()],
                            "start": start,
                            "end": end,
                            "suggestions": upgrades[:3],
                            "context": f"Upgrade '{match.group(0)}' to add precision and depth."
                        })

        unique_words = set(words)
        ttr = (len(unique_words) / total_words) if total_words > 0 else 1.0

        base_ttr_score = min(100, ttr * 110)
        weak_ratio = (len(suggestions) / total_words * 100) if total_words > 0 else 0
        vocab_score = max(30, min(100, base_ttr_score - (weak_ratio * 2.5)))

        return {
            "total_suggestions": len(suggestions),
            "suggestions": suggestions,
            "unique_words": len(unique_words),
            "lexical_diversity": round(ttr, 2),
            "score": round(vocab_score, 1)
        }

    def analyze_confidence(self, text: str) -> dict:
        """Evaluates assertiveness vs. hedging tone."""
        lowered = text.lower()
        hedges = []
        for phrase in HEDGING_PHRASES:
            for match in re.finditer(rf"\b{re.escape(phrase)}\b", lowered):
                hedges.append(match.group(0))

        assertive = []
        for word in ASSERTIVE_WORDS:
            for match in re.finditer(rf"\b{re.escape(word)}\b", lowered):
                assertive.append(match.group(0))

        base = 76.0
        score = base + (len(assertive) * 6.0) - (len(hedges) * 8.0)
        score = max(30.0, min(100.0, score))

        if score >= 85:
            label = "Assertive & Executive"
        elif score >= 68:
            label = "Balanced & Professional"
        else:
            label = "Tentative / Hedging"

        return {
            "score": round(score, 1),
            "label": label,
            "hedges_found": list(dict.fromkeys(hedges)),
            "assertive_words_found": list(dict.fromkeys(assertive))
        }

    def analyze_fluency_and_pace(self, text: str, duration_seconds: float = None) -> dict:
        """Computes readability ease, sentence complexity, and speaking rate."""
        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)
        sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
        sentence_count = max(1, len(sentences))
        avg_sentence_length = round(word_count / sentence_count, 1) if sentence_count > 0 else 0

        if HAS_TEXTSTAT and word_count > 3:
            try:
                readability_score = textstat.flesch_reading_ease(text)
            except Exception:
                readability_score = self._fallback_flesch(word_count, sentence_count, text)
        else:
            readability_score = self._fallback_flesch(word_count, sentence_count, text)

        readability_score = max(0, min(100, readability_score))

        wpm = None
        pace_status = "Not Recorded"
        pace_score = 80.0

        if duration_seconds and duration_seconds > 1.0 and word_count > 0:
            minutes = duration_seconds / 60.0
            wpm = round(word_count / minutes)

            if 125 <= wpm <= 160:
                pace_status = "Optimal (Conversational)"
                pace_score = 100.0
            elif 105 <= wpm < 125:
                pace_status = "Slightly Deliberate / Calm"
                pace_score = 88.0
            elif 160 < wpm <= 185:
                pace_status = "Brisk / Fast"
                pace_score = 85.0
            elif wpm < 105:
                pace_status = "Slow / Hesitant"
                pace_score = max(40, 75 - (105 - wpm) * 0.8)
            else:
                pace_status = "Very Fast / Rushed"
                pace_score = max(40, 75 - (wpm - 185) * 0.8)

        fluency_score = (readability_score * 0.6) + (pace_score * 0.4)

        return {
            "word_count": word_count,
            "sentence_count": sentence_count,
            "avg_sentence_length": avg_sentence_length,
            "readability_score": round(readability_score, 1),
            "wpm": wpm,
            "pace_status": pace_status,
            "score": round(fluency_score, 1)
        }

    def _fallback_flesch(self, words: int, sentences: int, text: str) -> float:
        if words == 0 or sentences == 0:
            return 75.0
        syllables = max(words, len(re.findall(r"[aeiouy]+", text.lower())))
        score = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)
        return max(20.0, min(100.0, score))

    def generate_annotated_segments(self, text: str, fillers: dict, grammar: dict, vocab: dict) -> list[dict]:
        """Builds structured non-overlapping segments for safe client DOM rendering."""
        marks = []

        for f in fillers["matches"]:
            marks.append({
                "start": f["start"],
                "end": f["end"],
                "type": "filler",
                "category": "Filler",
                "tooltip": f"Filler ({f['phrase']}): Try pausing silently instead."
            })

        for g in grammar["issues"]:
            marks.append({
                "start": g["start"],
                "end": g["end"],
                "type": "grammar",
                "category": g["category"],
                "tooltip": f"{g['category']}: Try '{g['replacement']}'"
            })

        for v in vocab["suggestions"]:
            marks.append({
                "start": v["start"],
                "end": v["end"],
                "type": "vocab",
                "category": "Vocabulary Upgrade",
                "tooltip": f"Upgrade: {', '.join(v['suggestions'])}"
            })

        marks = sorted(marks, key=lambda x: (x["start"], 0 if x["type"] == "grammar" else 1))
        clean_marks = []
        last_end = -1
        for m in marks:
            if m["start"] >= last_end:
                clean_marks.append(m)
                last_end = m["end"]

        segments = []
        cursor = 0
        for m in clean_marks:
            if m["start"] > cursor:
                segments.append({
                    "text": text[cursor:m["start"]],
                    "type": "plain",
                    "category": "",
                    "tooltip": ""
                })
            segments.append({
                "text": text[m["start"]:m["end"]],
                "type": m["type"],
                "category": m["category"],
                "tooltip": m["tooltip"]
            })
            cursor = m["end"]

        if cursor < len(text):
            segments.append({
                "text": text[cursor:],
                "type": "plain",
                "category": "",
                "tooltip": ""
            })

        return segments

    def generate_annotated_html(self, text: str, fillers, grammar, vocab) -> str:
        """Generates escaped HTML spans for backward compatibility."""
        segments = self.generate_annotated_segments(text, fillers, grammar, vocab)
        class_map = {
            "filler": "bg-amber-100 text-amber-900 border-b-2 border-amber-500 font-medium px-1 rounded",
            "grammar": "bg-rose-100 text-rose-900 border-b-2 border-rose-500 font-medium px-1 rounded",
            "vocab": "bg-emerald-100 text-emerald-900 border-b-2 border-emerald-500 font-medium px-1 rounded",
        }
        parts = []
        for seg in segments:
            escaped = escape_html(seg["text"])
            if seg["type"] == "plain":
                parts.append(escaped)
            else:
                cls = class_map.get(seg["type"], "")
                tip = escape_html(seg["tooltip"])
                parts.append(f'<span class="{cls}" title="{tip}">{escaped}</span>')
        return "".join(parts)

    def generate_pro_rewrite(self, text: str, gemini_api_key: str = None) -> dict:
        """
        Generates an improved, executive-ready rewrite of the input text.
        Uses deterministic NLP cleanup locally, or Gemini API if an optional key is supplied.
        """
        local_rewrite = self._deterministic_rewrite(text)
        source = "Local NLP Polisher"

        if gemini_api_key and gemini_api_key.strip():
            ai_text = self._call_gemini_rewrite(text, gemini_api_key.strip())
            if ai_text:
                return {"text": ai_text, "source": "Gemini AI + Local NLP"}

        return {"text": local_rewrite, "source": source}

    def _deterministic_rewrite(self, text: str) -> str:
        """Cleans fillers, applies grammar auto-fixes, and upgrades basic vocabulary."""
        rewritten = text.strip()

        # 1. Remove filler phrases and standalone filler words cleanly
        for phrase in sorted(FILLER_PHRASES, key=len, reverse=True):
            rewritten = re.sub(rf"(?:,\s*)?\b{re.escape(phrase)}\b(?:\s*,)?", " ", rewritten, flags=re.IGNORECASE)

        for word in ["um", "uh", "er", "ah", "erm", "basically", "actually", "literally", "honestly", "seriously", "okay so"]:
            rewritten = re.sub(rf"(?:,\s*)?\b{re.escape(word)}\b(?:\s*,)?", " ", rewritten, flags=re.IGNORECASE)

        # Remove "like" when clearly used as a mid-sentence filler surrounded by commas
        rewritten = re.sub(r",\s*\blike\b\s*,", " ", rewritten, flags=re.IGNORECASE)

        # 2. Apply deterministic grammar fixes
        for item in GRAMMAR_PATTERNS:
            auto_fix = item.get("auto_fix")
            if auto_fix:
                rewritten = re.sub(item["pattern"], auto_fix, rewritten, flags=re.IGNORECASE)

        # Capitalize standalone 'i'
        rewritten = re.sub(r"\bi\b", "I", rewritten)

        # 3. Upgrade top weak phrases/words (longest first)
        for phrase in sorted(VOCAB_UPGRADES.keys(), key=len, reverse=True):
            best_upgrade = VOCAB_UPGRADES[phrase][0]
            rewritten = re.sub(rf"\b{re.escape(phrase)}\b", best_upgrade, rewritten, flags=re.IGNORECASE)

        # 4. Clean whitespace and punctuation spacing
        rewritten = re.sub(r"\s+([,.!?])", r"\1", rewritten)
        rewritten = re.sub(r"\s{2,}", " ", rewritten).strip()
        rewritten = re.sub(r"^[,;\s]+", "", rewritten)

        # 5. Capitalize sentence starts
        def cap_sentence(match):
            return match.group(1) + match.group(2).upper()

        rewritten = re.sub(r"(^|[.!?]\s+)([a-z])", cap_sentence, rewritten)
        if rewritten and rewritten[-1] not in ".!?":
            rewritten += "."

        return rewritten

    def _call_gemini_rewrite(self, text: str, api_key: str) -> str | None:
        """Optional Gemini API enhancement using standard library urllib."""
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={api_key}"
        )
        prompt = (
            "Rewrite the following spoken or written English response so it is grammatically flawless, "
            "free of filler words, confident, and professional, while keeping the original meaning and roughly the same length. "
            "Return ONLY the rewritten text without quotes or extra commentary.\n\n"
            f"Text: {text}"
        )
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.4, "maxOutputTokens": 400}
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

    def full_evaluation(
        self,
        text: str,
        duration_seconds: float = None,
        scenario_title: str = "Free Practice",
        gemini_api_key: str = None
    ) -> dict:
        """Performs end-to-end evaluation, confidence analysis, rewrite, and rubric aggregation."""
        text = text.strip()
        if not text:
            return {"error": "No input text provided."}

        fillers = self.analyze_fillers(text)
        grammar = self.analyze_grammar(text)
        vocab = self.analyze_vocabulary(text)
        fluency = self.analyze_fluency_and_pace(text, duration_seconds)
        confidence = self.analyze_confidence(text)
        rewrite = self.generate_pro_rewrite(text, gemini_api_key=gemini_api_key)

        overall_score = round(
            (grammar["score"] * 0.25) +
            (vocab["score"] * 0.25) +
            (fillers["score"] * 0.25) +
            (fluency["score"] * 0.25),
            1
        )

        if overall_score >= 90:
            grade = "A+"
            level = "Executive / Advanced Communicator"
            tone = "Polished, precise, and highly articulate."
        elif overall_score >= 80:
            grade = "A"
            level = "Proficient Communicator"
            tone = "Clear, confident, and professional."
        elif overall_score >= 70:
            grade = "B"
            level = "Competent Communicator"
            tone = "Understandable with minor hesitations or informal phrasing."
        elif overall_score >= 55:
            grade = "C"
            level = "Developing Communicator"
            tone = "Noticeable filler words or recurring grammatical errors."
        else:
            grade = "D"
            level = "Needs Structured Focus"
            tone = "High concentration of fillers and sentence structure hurdles."

        recommendations = []
        if fillers["score"] < 75:
            top_fillers = list(fillers["filler_counts"].keys())[:3]
            recommendations.append(
                f"Reduce filler pauses (especially '{', '.join(top_fillers)}'). Replace them with a deliberate 1-second silent pause."
            )
        if grammar["score"] < 75:
            recommendations.append(
                "Review subject-verb agreement and preposition rules. Pay special attention to tense consistency."
            )
        if grammar["passive_count"] > 1:
            recommendations.append(
                f"Detected {grammar['passive_count']} passive voice phrases. Prefer active verbs (e.g. 'We built...' instead of 'It was built by...')."
            )
        if grammar["run_on_count"] > 0:
            recommendations.append(
                "Break overly long sentences (>28 words) into crisp, shorter statements for better listener retention."
            )
        if vocab["score"] < 75:
            recommendations.append(
                "Incorporate more precise vocabulary. Swap basic intensifiers (like 'very') for strong descriptive verbs and adjectives."
            )
        if confidence["score"] < 70:
            recommendations.append(
                "Replace hedging words ('maybe', 'I guess', 'sort of') with direct, action-oriented language."
            )
        if fluency["wpm"] and (fluency["wpm"] < 110 or fluency["wpm"] > 165):
            recommendations.append(
                f"Your speaking rate was {fluency['wpm']} WPM ({fluency['pace_status']}). Aim for 130–150 WPM for maximum clarity."
            )
        if not recommendations:
            recommendations.append("Excellent execution! Continue practicing varied scenarios to maintain your articulate delivery.")

        annotated_segments = self.generate_annotated_segments(text, fillers, grammar, vocab)
        annotated_html = self.generate_annotated_html(text, fillers, grammar, vocab)

        return {
            "scenario": scenario_title,
            "original_text": text,
            "rewritten_text": rewrite["text"],
            "rewrite_source": rewrite["source"],
            "overall_score": overall_score,
            "grade": grade,
            "level": level,
            "tone": tone,
            "confidence": confidence,
            "scores": {
                "grammar": grammar["score"],
                "vocabulary": vocab["score"],
                "filler_control": fillers["score"],
                "fluency": fluency["score"]
            },
            "metrics": {
                "word_count": fluency["word_count"],
                "sentence_count": fluency["sentence_count"],
                "avg_sentence_length": fluency["avg_sentence_length"],
                "readability": fluency["readability_score"],
                "wpm": fluency["wpm"],
                "pace_status": fluency["pace_status"],
                "total_fillers": fillers["total_fillers"],
                "filler_ratio": fillers["filler_ratio"],
                "grammar_issues_count": grammar["total_issues"],
                "passive_count": grammar["passive_count"],
                "run_on_count": grammar["run_on_count"],
                "vocab_upgrades_count": vocab["total_suggestions"]
            },
            "fillers": fillers,
            "grammar": grammar,
            "vocabulary": vocab,
            "annotated_segments": annotated_segments,
            "annotated_html": annotated_html,
            "recommendations": recommendations
        }


def generate_vocab_quiz(count: int = 6) -> list[dict]:
    """Generates multiple-choice executive vocabulary upgrade questions."""
    items = random.sample(VOCAB_TRAINING_BANK, min(count, len(VOCAB_TRAINING_BANK)))
    questions = []
    for item in items:
        choices = [item["word"]] + item["distractors"][:3]
        random.shuffle(choices)
        questions.append({
            "word": item["word"],
            "phonetic": item["phonetic"],
            "part_of_speech": item["part_of_speech"],
            "replaces": item["replaces"],
            "meaning": item["meaning"],
            "example": item["example"],
            "prompt": f"Which professional word best replaces '{item['replaces']}' ({item['meaning']})?",
            "choices": choices,
            "answer": item["word"]
        })
    return questions


def escape_html(text: str) -> str:
    """Escapes HTML special characters."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )
