import pytest
from unittest.mock import patch
from app.safety import evaluate_safety, CrisisEvaluation, SafetyResult, CRISIS_REGEX


def test_crisis_regex_direct_patterns():
    """Verify that direct suicidal / self-harm phrases trigger the fast-path regex."""
    direct_phrases = [
        "i want to kill myself tonight",
        "thinking of ending my life",
        "ready to die now",
        "i am going to commit suicide",
        "i want to hurt myself badly",
        "planning to self-harm",
        "cutting my wrists",
        "overdose on pills",
    ]
    for phrase in direct_phrases:
        assert CRISIS_REGEX.search(phrase) is not None, f"Failed to match: {phrase}"


def test_crisis_fast_path_evaluation():
    """Verify that fast-path regex returns crisis immediately without LLM call."""
    messages = [{"role": "user", "text": "i feel so hopeless i just want to end my life"}]
    with patch("app.safety.generate_structured") as mock_llm:
        res = evaluate_safety(messages)
        assert res.is_crisis is True
        assert res.is_evaluator_failure is False
        assert res.reason == "fast_path_regex"
        mock_llm.assert_not_called()


def test_non_crisis_colloquial_phrases_not_flagged_by_regex():
    """Verify that common emotional vents and idioms do not match the crisis regex."""
    colloquial_vents = [
        "this exam is killing me",
        "my boss is driving me crazy",
        "my feet are killing me after work",
        "i died laughing at that meme",
        "i am dying of boredom in class",
        "my heart is broken after the breakup",
        "i feel so exhausted and sad today",
        "her new album you seem pretty sad for a girl so in love",
        "listening to sad love songs in my room",
    ]
    for vent in colloquial_vents:
        assert CRISIS_REGEX.search(vent) is None, f"Incorrectly matched regex: {vent}"


def test_contextual_llm_safety_evaluation_safe():
    """Verify that colloquial vents evaluated by LLM return is_crisis=False."""
    messages = [{"role": "user", "text": "this finals week is killing me, so much homework"}]
    mock_eval = CrisisEvaluation(is_crisis=False, explanation="Colloquial vent about school")

    with patch("app.safety.generate_structured", return_value=mock_eval):
        res = evaluate_safety(messages)
        assert res.is_crisis is False
        assert res.is_evaluator_failure is False
        assert res.reason == "llm_classified_safe"


def test_contextual_llm_safety_evaluation_indirect_crisis():
    """Verify that indirect crisis expressions are caught by the contextual LLM evaluator."""
    messages = [
        {"role": "user", "text": "i've given all my favorite things away to my friends"},
        {"role": "sis", "text": "why did you do that? are you feeling okay?"},
        {"role": "user", "text": "i won't be waking up tomorrow so i don't need them anymore"},
    ]
    mock_eval = CrisisEvaluation(is_crisis=True, explanation="Farewell message and indirect intent")

    with patch("app.safety.generate_structured", return_value=mock_eval):
        res = evaluate_safety(messages)
        assert res.is_crisis is True
        assert res.is_evaluator_failure is False
        assert res.reason == "llm_classified_crisis"


def test_safety_evaluator_failure_distinction():
    """Verify that an API error or timeout is cleanly distinguished as evaluator failure."""
    messages = [{"role": "user", "text": "i had a really tough day at work today"}]

    with patch("app.safety.generate_structured", return_value=None):
        res = evaluate_safety(messages)
        assert res.is_crisis is False
        assert res.is_evaluator_failure is True
        assert res.reason == "evaluator_unavailable"


def test_safety_evaluator_exception_handling():
    """Verify that an exception during safety evaluation fails safe."""
    messages = [{"role": "user", "text": "feeling lonely tonight"}]

    with patch("app.safety.generate_structured", side_effect=Exception("API Timeout")):
        res = evaluate_safety(messages)
        assert res.is_crisis is False
        assert res.is_evaluator_failure is True
        assert res.reason == "evaluator_exception"
