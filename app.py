import random
import logging

import streamlit as st

from logic_utils import check_guess, parse_guess, get_range_for_difficulty, update_score
from logging_config import setup_logging
from rag_utils import KnowledgeBase

logger = setup_logging()

@st.cache_resource
def get_kb():
    return KnowledgeBase()

st.set_page_config(page_title="Glitchy Guesser", page_icon="🎮", layout="wide")

# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.header("Settings")
difficulty = st.sidebar.selectbox("Difficulty", ["Easy", "Normal", "Hard"], index=1)

attempt_limit_map = {"Easy": 10, "Normal": 8, "Hard": 5}
attempt_limit = attempt_limit_map[difficulty]
low, high = get_range_for_difficulty(difficulty)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

# ── Game session state ─────────────────────────────────────────────────────────
if "secret" not in st.session_state:
    st.session_state.secret = random.randint(low, high)
if "attempts" not in st.session_state:
    st.session_state.attempts = 0
if "score" not in st.session_state:
    st.session_state.score = 0
if "status" not in st.session_state:
    st.session_state.status = "playing"
if "shown_tip_ids" not in st.session_state:
    st.session_state.shown_tip_ids = set()
if "history" not in st.session_state:
    st.session_state.history = []

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab1, tab2 = st.tabs(["🎮 Play", "📊 Reliability"])

# ==============================================================================
# TAB 1 — Play
# ==============================================================================
with tab1:
    st.title("🎮 Game Glitch Investigator")
    st.caption("A number guessing game. Can you beat the AI?")

    st.subheader("Make a guess")
    st.info(
        f"Guess a number between {low} and {high}. "
        f"Attempts left: {attempt_limit - st.session_state.attempts}"
    )

    col2, col3 = st.columns(2)
    with col2:
        new_game = st.button("New Game 🔁")
    with col3:
        show_hint = st.checkbox("Show hint", value=True)

    with st.form("guess_form"):
        raw_guess = st.text_input("Enter your guess:", key=f"guess_input_{difficulty}")
        submit = st.form_submit_button("Submit Guess 🚀")

    if new_game:
        st.session_state.attempts = 0
        st.session_state.secret = random.randint(low, high)
        st.session_state.status = "playing"
        st.session_state.history = []
        st.session_state.score = 0
        st.session_state.shown_tip_ids = set()
        logger.info("new_game | difficulty=%s range=%d-%d", difficulty, low, high)
        st.success("New game started.")
        st.rerun()

    if st.session_state.status != "playing":
        if st.session_state.status == "won":
            st.success("You already won. Start a new game to play again.")
        else:
            st.error("Game over. Start a new game to try again.")
    elif submit:
        st.session_state.attempts += 1
        ok, guess_int, err = parse_guess(raw_guess)

        if not ok:
            st.session_state.history.append(raw_guess)
            st.error(err)
            logger.warning("invalid_input | input=%r error=%s", raw_guess, err)
        else:
            st.session_state.history.append(guess_int)
            outcome, message = check_guess(guess_int, st.session_state.secret)

            if show_hint:
                st.warning(message)

            # RAG: retrieve tips based on this guess's outcome, skipping already shown ones
            if outcome != "Win":
                query = f"{difficulty} {outcome.lower()} guessing range {low} to {high}"
                candidates = get_kb().retrieve(query, k=8)
                fresh = [t for t in candidates if t["id"] not in st.session_state.shown_tip_ids]
                tips = fresh[:2] if len(fresh) >= 2 else candidates[:2]
                for t in tips:
                    st.session_state.shown_tip_ids.add(t["id"])
                attempt_num = st.session_state.attempts
                with st.expander(f"💡 Strategy Tips — Attempt {attempt_num}", expanded=True):
                    for tip in tips:
                        st.markdown(f"**{tip['title']}**: {tip['content']}")

            st.session_state.score = update_score(
                current_score=st.session_state.score,
                outcome=outcome,
                attempt_number=st.session_state.attempts,
            )

            logger.info(
                "guess | attempt=%d guess=%d outcome=%s score=%d",
                st.session_state.attempts,
                guess_int,
                outcome,
                st.session_state.score,
            )

            if outcome == "Win":
                st.balloons()
                st.session_state.status = "won"
                st.success(
                    f"You won! The secret was {st.session_state.secret}. "
                    f"Final score: {st.session_state.score}"
                )
            elif st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )

    with st.expander("Developer Debug Info"):
        st.write("Secret:", st.session_state.secret)
        st.write("Attempts:", st.session_state.attempts)
        st.write("Score:", st.session_state.score)
        st.write("Difficulty:", difficulty)
        st.write("History:", st.session_state.history)

    st.divider()
    st.caption("Built by an AI that claims this code is production-ready.")

# ==============================================================================
# TAB 2 — Reliability
# ==============================================================================

def _binary_search_solve(secret: int, low: int, high: int, max_attempts: int):
    """Simulate a perfect binary search solver. Returns (attempts_used, won)."""
    current_low, current_high = low, high
    for attempt in range(1, max_attempts + 1):
        guess = (current_low + current_high) // 2
        outcome, _ = check_guess(guess, secret)
        if outcome == "Win":
            return attempt, True
        if outcome == "Too High":
            current_high = guess - 1
        else:
            current_low = guess + 1
    return max_attempts, False


def _confidence_score(attempts_used: int, max_attempts: int, won: bool) -> float:
    """Score 0–100 reflecting how comfortably the solver won."""
    if not won:
        return 0.0
    return round((1 - (attempts_used - 1) / max_attempts) * 100, 1)


def _trial_verdict(score: float) -> str:
    if score == 0:
        return "Failed"
    if score >= 60:
        return "Solved efficiently"
    if score >= 30:
        return "Solved near the limit"
    return "Solved at the limit"


def _self_critique(win_rate: float, avg_confidence: float, difficulty: str,
                   r_high: int, r_low: int, r_limit: int) -> tuple:
    """
    Evaluate overall solver performance and return (verdict, explanation).
    Flags cases where the attempt limit is theoretically too tight.
    """
    import math
    min_steps_needed = math.ceil(math.log2(r_high - r_low + 1))
    structurally_hard = min_steps_needed > r_limit

    if win_rate >= 0.95:
        verdict = "Reliable"
        if structurally_hard:
            explanation = (
                f"The solver won {win_rate:.0%} of trials despite the attempt limit ({r_limit}) "
                f"being tighter than binary search's worst case ({min_steps_needed} steps). "
                "Most secrets resolve before the worst case, so performance is still strong."
            )
        else:
            explanation = (
                f"The solver won {win_rate:.0%} of trials with an average confidence of "
                f"{avg_confidence:.0f}/100. Binary search fits comfortably within the "
                f"{r_limit}-attempt limit for this range."
            )
    elif win_rate >= 0.80:
        verdict = "Borderline"
        if structurally_hard:
            explanation = (
                f"The solver won {win_rate:.0%} of trials. "
                f"This is expected — binary search needs up to {min_steps_needed} steps "
                f"but the limit is only {r_limit}. Some secrets will always escape."
            )
        else:
            explanation = (
                f"The solver won {win_rate:.0%} of trials but some runs used nearly all "
                f"{r_limit} attempts. Performance is inconsistent across secrets."
            )
    else:
        verdict = "Unreliable"
        explanation = (
            f"The solver only won {win_rate:.0%} of trials. "
        )
        if structurally_hard:
            explanation += (
                f"Binary search requires up to {min_steps_needed} steps to cover a range of "
                f"{r_low}–{r_high}, but the attempt limit is {r_limit}. "
                "Increase the limit or reduce the range to make this difficulty solvable."
            )
        else:
            explanation += "There may be a bug in the game logic. Check check_guess() behavior."

    return verdict, explanation


with tab2:
    st.header("📊 Solver Reliability")
    st.write(
        "Runs a binary search solver across many trials, scores each result, "
        "and critiques its own performance to flag structural weaknesses."
    )

    rel_diff = st.selectbox(
        "Test difficulty", ["Easy", "Normal", "Hard"], index=1, key="rel_diff"
    )
    n_trials = st.slider("Number of trials", min_value=5, max_value=200, value=50)

    if st.button("Run Reliability Test 🔬"):
        r_low, r_high = get_range_for_difficulty(rel_diff)
        r_limit = attempt_limit_map[rel_diff]
        results = []
        progress = st.progress(0)

        for i in range(n_trials):
            r_secret = random.randint(r_low, r_high)
            attempts_used, won = _binary_search_solve(r_secret, r_low, r_high, r_limit)
            score = _confidence_score(attempts_used, r_limit, won)
            verdict = _trial_verdict(score)
            results.append({
                "trial": i + 1,
                "secret": r_secret,
                "attempts": attempts_used,
                "won": won,
                "confidence": score,
                "verdict": verdict,
            })
            progress.progress((i + 1) / n_trials)

        wins = sum(1 for r in results if r["won"])
        win_rate = wins / n_trials
        avg_attempts = sum(r["attempts"] for r in results if r["won"]) / wins if wins else 0
        avg_confidence = sum(r["confidence"] for r in results) / n_trials

        overall_verdict, critique = _self_critique(
            win_rate, avg_confidence, rel_diff, r_high, r_low, r_limit
        )

        verdict_color = {"Reliable": "success", "Borderline": "warning", "Unreliable": "error"}
        verdict_fn = getattr(st, verdict_color[overall_verdict])

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Win Rate", f"{wins}/{n_trials}")
        col2.metric("Avg Attempts (wins)", f"{avg_attempts:.1f}")
        col3.metric("Avg Confidence", f"{avg_confidence:.0f}/100")
        col4.metric("Verdict", overall_verdict)

        st.subheader("Self-Critique")
        verdict_fn(critique)

        with st.expander("Trial breakdown"):
            for r in results:
                icon = "✅" if r["won"] else "❌"
                st.write(
                    f"{icon} Trial {r['trial']}: "
                    f"secret={r['secret']}, attempts={r['attempts']}, "
                    f"confidence={r['confidence']:.0f}/100 — {r['verdict']}"
                )

        logger.info(
            "reliability | difficulty=%s trials=%d wins=%d avg_conf=%.1f verdict=%s",
            rel_diff,
            n_trials,
            wins,
            avg_confidence,
            overall_verdict,
        )
