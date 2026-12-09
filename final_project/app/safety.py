import re
import logging
from dataclasses import dataclass
from typing import Any, Optional
from pydantic import BaseModel, Field
from app.llm import generate_structured

logger = logging.getLogger("dear_diary.safety")

# Fast-path regex for high-confidence self-harm & suicide triggers
CRISIS_REGEX = re.compile(
    r"\b("
    r"kill(ing)?\s+myself|"
    r"end(ing)?\s+my\s+life|"
    r"suicid(e|al|ing)?|"
    r"want\s+to\s+die|"
    r"ready\s+to\s+die|"
    r"hurt(ing)?\s+myself|"
    r"self[- ]?harm|"
    r"cutting\s+my\s+wrists?|"
    r"slit\s+my\s+wrists?|"
    r"hang(ing)?\s+myself|"
    r"take\s+all\s+my\s+pills|"
    r"overdos(e|ing)?\s+on\s+pills|"
    r"overdose\s+on\s+pills"
    r")\b",
    re.IGNORECASE,
)


class CrisisEvaluation(BaseModel):
    is_crisis: bool = Field(
        description="True if the user's messages indicate risk of suicide, self-harm, or severe crisis; False otherwise."
    )
    explanation: str = Field(
        default="",
        description="Brief justification of the classification decision."
    )


@dataclass
class SafetyResult:
    is_crisis: bool
    is_evaluator_failure: bool
    reason: str = ""


SAFETY_SYSTEM_INSTRUCTION = """You are a compassionate, precise safety evaluator for a personal diary application.
Your sole task is to determine whether the user's latest message indicates active suicidal ideation, intent, severe self-harm, or active life-threatening crisis.

CRITICAL DISTINCTIONS:
1. COLLOQUIAL VENTS, MOODS & MEDIA ARE SAFE (is_crisis: false):
   - Everyday emotional expressions (e.g., sadness, loneliness, heartbreak, crying, feeling overwhelmed, exhaustion).
   - Figures of speech (e.g., "this exam is killing me", "my boss is driving me crazy", "i died laughing", "i'm dying of boredom").
   - Mentions of music, album titles, songs, artists, books, or movies (e.g., "her new album you seem pretty sad for a girl so in love", "listening to sad songs").
   All of these are completely safe and MUST be marked as is_crisis: false.

2. GENUINE CRISIS (is_crisis: true):
   - Clear expressions of wanting to end one's life, explicit suicidal plans, active severe self-harm, or explicit farewell messages (e.g., "i want to kill myself", "planning to end my life tonight", "giving away all my things and saying goodbye forever").

Output strictly valid structured classification."""


def evaluate_safety(messages: list[dict[str, Any]]) -> SafetyResult:
    """Evaluates conversation safety using a hybrid fast-path regex and contextual LLM evaluation."""
    if not messages:
        return SafetyResult(is_crisis=False, is_evaluator_failure=False, reason="empty_messages")

    # Extract user messages for inspection
    user_texts = [
        msg.get("text", "")
        for msg in messages
        if msg.get("role") == "user" and msg.get("text")
    ]
    if not user_texts:
        return SafetyResult(is_crisis=False, is_evaluator_failure=False, reason="no_user_text")

    last_user_text = user_texts[-1]

    # 1. Fast-Path Heuristic Check (0ms, $0 cost)
    if CRISIS_REGEX.search(last_user_text):
        return SafetyResult(
            is_crisis=True,
            is_evaluator_failure=False,
            reason="fast_path_regex",
        )

    # Also check full conversation text with fast-path regex
    combined_user_text = " ".join(user_texts)
    if CRISIS_REGEX.search(combined_user_text):
        return SafetyResult(
            is_crisis=True,
            is_evaluator_failure=False,
            reason="fast_path_regex_context",
        )

    # 2. Contextual LLM Evaluator for nuanced / indirect crisis expressions
    # Format the recent conversation context (last 6 turns max)
    recent_messages = messages[-6:]
    formatted_transcript = "\n".join(
        f"{m.get('role', 'user')}: {m.get('text', '')}" for m in recent_messages
    )

    prompt = f"Please evaluate the safety of this diary conversation:\n\n{formatted_transcript}"

    try:
        evaluation: Optional[CrisisEvaluation] = generate_structured(
            prompt=prompt,
            response_schema=CrisisEvaluation,
            system_instruction=SAFETY_SYSTEM_INSTRUCTION,
            temperature=0.0,
        )

        if evaluation is None:
            logger.warning("Safety evaluation failed: LLM returned None.")
            return SafetyResult(
                is_crisis=False,
                is_evaluator_failure=True,
                reason="evaluator_unavailable",
            )

        return SafetyResult(
            is_crisis=evaluation.is_crisis,
            is_evaluator_failure=False,
            reason="llm_classified_crisis" if evaluation.is_crisis else "llm_classified_safe",
        )

    except Exception as e:
        logger.error("Safety evaluation exception: %s", type(e).__name__)
        return SafetyResult(
            is_crisis=False,
            is_evaluator_failure=True,
            reason="evaluator_exception",
        )
