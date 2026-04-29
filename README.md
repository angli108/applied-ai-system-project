# Game Glitch Investigator — Applied AI System

A number guessing game extended into a full applied AI system with Retrieval-Augmented Generation (RAG) and a self-critiquing reliability testing loop.

**Loom Walkthrough:** (https://www.loom.com/share/37c863a4f89f4d6ba838794c95981123)

---

## What the Project Does

This is a number guessing game where you try to guess a secret number within a limited number of attempts. The game gives hints after each guess and tracks your score.

The AI extension adds two features:

**1. RAG — Strategy Tips (Retrieval-Augmented Generation)**
After each guess, the app searches a knowledge base of strategy tips using TF-IDF cosine similarity and surfaces the 2 most relevant tips based on the current game state (difficulty, outcome, attempt count). Each tip shown is fresh — previously seen tips are skipped so the player gets new advice on every guess.

**2. Reliability Testing + Self-Critique Loop**
The Reliability tab runs a binary search solver across N trials, assigns a confidence score to each (0–100 based on attempts remaining), then a `_self_critique()` function analyzes the aggregate results and outputs a verdict — **Reliable**, **Borderline**, or **Unreliable** — with a mathematical explanation. On Hard mode it detects that binary search needs up to 6 steps but the limit is 5, and flags it as a structural problem in the game design.

---

## System Architecture

```
User guess
    │
    ▼
Streamlit UI (app.py)
    │
    ├── parse_guess() ──────────────────────► logic_utils.py
    ├── check_guess()                         (shared by UI, solver, and tests)
    └── update_score()
    │
    ▼
RAG Pipeline
    │
    ├── KnowledgeBase.retrieve(query, k=8)   knowledge_base.jsonl
    │       TF-IDF cosine similarity              (10 strategy tips)
    └── Filter already-shown tips ──────────► Display fresh tips to player
    │
    ▼
Reliability Tab
    │
    ├── Random secret generator
    ├── Binary search solver ───────────────► check_guess() (same logic as UI)
    ├── _confidence_score() per trial
    ├── Aggregate metrics
    └── _self_critique() ───────────────────► Verdict + explanation

Unit Tests (pytest)
    └── test_game_logic.py + test_rag_utils.py  (39 tests total)
```

See [`assets/system_diagram.md`](assets/system_diagram.md) for the Mermaid diagram.

---

## AI Features

| Feature | Implementation |
|---|---|
| **RAG** | `rag_utils.py` — TF-IDF cosine similarity over `knowledge_base.jsonl`. Query built from difficulty + outcome + attempt count. Returns top-2 fresh tips per guess. |
| **Reliability / Testing System** | `app.py` Reliability tab — N trials, confidence scoring, `_self_critique()` verdict with mathematical reasoning about attempt limits. |

---

## Setup

Requirements: Python 3.9+

```bash
# Clone the repo
git clone <your-repo-url>
cd applied-ai-system-project

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py

# Run tests
pytest tests/ -v
```

No API keys required.

---

## Sample Interactions

**Example 1 — Playing with RAG tips**

```
Guess: 80  →  📉 Go LOWER!
💡 Strategy Tips — Attempt 1
  Track Your Bounds: After Too High with guess G, set high = G - 1.
                     Your next guess should be (low + high) / 2.
  Normal Mode Tips:  Binary search requires at most 7 guesses. Play efficiently.

Guess: 40  →  📈 Go HIGHER!
💡 Strategy Tips — Attempt 2
  Binary Search Example: New range is 41–79, guess (41+79)/2 = 60.
  Best First Guess:      Never start at the extremes — that wastes a guess.
```

**Example 2 — Reliability test, Normal difficulty**

```
Win Rate:        10 / 10
Avg Attempts:    7.0
Avg Confidence:  38 / 100
Verdict:         Reliable

Self-Critique: The solver won 100% of trials with an average confidence of
38/100. Binary search fits comfortably within the 8-attempt limit for this range.
```

**Example 3 — Reliability test, Hard difficulty (structural problem detected)**

```
Win Rate:       9 / 10
Avg Confidence: 28 / 100
Verdict:        Borderline

Self-Critique: Binary search needs up to 6 steps but the limit is only 5.
Some secrets will always escape. This is a structural issue in the game design.
```

**Example 4 — Invalid input guardrail**

```
Input: "abc"  →  That is not a number.
Input: "7.9"  →  Accepted, truncated to 7.
```

---

## Design Decisions

**Why TF-IDF instead of an embedding model?**
TF-IDF runs locally with no API, no cost, and no rate limits. For a 10-document knowledge base, it's accurate enough. The trade-off is it can't understand semantic similarity, "go lower" and "too high" won't match unless those exact words appear. For a larger knowledge base, embedding-based retrieval would be worth the added complexity.

**Why skip already-shown tips?**
Without tracking, TF-IDF returns the same top-2 documents for similar queries (same difficulty, same outcome type). Tracking shown tip IDs in session state guarantees the player sees new information on every guess, which makes the RAG feature actually useful rather than decorative.

**Why binary search + self-critique instead of an API?**
A deterministic solver produces reproducible results. The self-critique layer is what makes it more than a counter, it uses `⌈log₂(range)⌉` to detect when a difficulty setting is mathematically impossible to beat consistently, which is a real insight the system produces on its own.

---

## Testing

```bash
pytest tests/ -v
# 39 tests across test_game_logic.py, test_rag_utils.py, test_ai_coach.py
```

All 39 tests pass. Tests cover game logic, RAG retrieval accuracy, and AI component error handling.

---

## Logging

Every game event (guess, outcome, new game) and every RAG retrieval is written to `logs/app_YYYYMMDD.log`. This provides a full audit trail of system behavior without cluttering the UI.

---

## Reflection

**What this project says about me as an AI engineer:**

I care about AI systems that work predictably and explain themselves. When the external API kept failing with quota errors, I didn't just work around it, I rebuilt the AI feature using TF-IDF retrieval so it would run completely locally, no keys, no rate limits, no surprises. The self-critique loop reflects the same instinct: I didn't want the reliability tab to just show a win rate and stop there. I wanted it to reason about why the result was what it was, including catching cases where the game's own rules made winning mathematically impossible. That kind of transparency, a system that audits its own behavior and flags its own limits is what I think responsible AI engineering looks like.

