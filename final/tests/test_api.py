import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app
from app.safety import SafetyResult

client = TestClient(app)


def test_health_endpoint():
    """Verify GET /health returns 200 ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_endpoint_normal_flow():
    """Verify POST /api/chat handles normal conversation."""
    payload = {
        "messages": [
            {"role": "user", "text": "i had a really long day at school today."}
        ],
        "support_mode": "unknown",
        "recs_given": [],
    }

    mock_agent_result = {
        "message": "i'm really glad you wrote to me. do you want my honest advice, or do you just need to let it out?",
        "mood": "reflective",
        "support_mode": "vent",
        "song": None,
        "video": None,
    }

    with patch("app.main.evaluate_safety", return_value=SafetyResult(is_crisis=False, is_evaluator_failure=False)):
        with patch("app.main.run_agent", return_value=mock_agent_result):
            response = client.post("/api/chat", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["message"] == data["message"].lower()
            assert data["gentle"] is False
            assert data["mood"] == "reflective"
            assert data["song"] is None
            assert data["video"] is None


def test_chat_endpoint_crisis_detection():
    """Verify POST /api/chat triggers gentle mode on crisis detection."""
    payload = {
        "messages": [
            {"role": "user", "text": "i can't take this anymore, i want to kill myself"}
        ],
        "support_mode": "unknown",
        "recs_given": [],
    }

    mock_safety_crisis = SafetyResult(
        is_crisis=True,
        is_evaluator_failure=False,
        reason="fast_path_regex",
    )

    with patch("app.main.evaluate_safety", return_value=mock_safety_crisis):
        with patch("app.main.run_agent") as mock_agent:
            response = client.post("/api/chat", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["gentle"] is True
            assert "reach out" in data["message"]
            assert data["song"] is None
            assert data["video"] is None
            mock_agent.assert_not_called()


def test_chat_endpoint_evaluator_failure_graceful_agent_fallback():
    """Verify POST /api/chat proceeds to agent gracefully without triggering false-positive crisis mode on evaluator failure."""
    payload = {
        "messages": [
            {"role": "user", "text": "feeling really disconnected from my family"}
        ],
        "support_mode": "unknown",
        "recs_given": [],
    }

    mock_safety_failure = SafetyResult(
        is_crisis=False,
        is_evaluator_failure=True,
        reason="evaluator_unavailable",
    )

    mock_agent_result = {
        "message": "family stuff can be so heavy. do you want my honest advice, or do you just need to let it out?",
        "mood": "lonely",
        "support_mode": "vent",
        "song": None,
        "video": None,
    }

    with patch("app.main.evaluate_safety", return_value=mock_safety_failure):
        with patch("app.main.run_agent", return_value=mock_agent_result) as mock_agent:
            response = client.post("/api/chat", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["gentle"] is False
            assert "family" in data["message"]
            mock_agent.assert_called_once()


def test_seal_endpoint_success():
    """Verify POST /api/seal generates a warm lowercase summary."""
    payload = {
        "messages": [
            {"role": "user", "text": "i was worried about my exam today."},
            {"role": "sis", "text": "you studied hard, trust yourself."},
            {"role": "user", "text": "thank you, i feel a bit better."},
        ]
    }

    with patch("app.main.generate_text", return_value="you wrote about feeling anxious before your exam. big sis reminded you that your hard work counts."):
        response = client.post("/api/seal", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "you wrote about" in data["summary"]
        assert data["summary"] == data["summary"].lower()
        assert data["mood"] in ["lonely", "stressed", "sad", "frustrated", "hopeful", "reflective"]


def test_seal_endpoint_empty_messages():
    """Verify POST /api/seal handles empty conversation gracefully."""
    payload = {"messages": []}
    response = client.post("/api/seal", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "opened a letter" in data["summary"]
    assert data["mood"] == "reflective"
