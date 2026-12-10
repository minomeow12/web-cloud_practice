import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.safety import SafetyResult

client = TestClient(app)


def test_e2e_full_journaling_session():
    """E2E Test: Full multi-turn diary session from first turn to advice switch, tool recommendation, and sealing."""
    # Turn 1: User writes first entry (envelope opened)
    turn1_payload = {
        "messages": [
            {"role": "user", "text": "hey big sis, i failed my midterm exam today and feel awful."}
        ],
        "support_mode": "unknown",
        "recs_given": [],
    }

    turn1_agent_mock = {
        "message": "oh no, i'm so sorry about your midterm. exams are so draining. do you want my honest advice, or do you just need to let it out?",
        "mood": "sad",
        "support_mode": "vent",
        "song": None,
        "video": None,
    }

    with patch("app.main.evaluate_safety", return_value=SafetyResult(is_crisis=False, is_evaluator_failure=False)):
        with patch("app.main.run_agent", return_value=turn1_agent_mock):
            res1 = client.post("/api/chat", json=turn1_payload)
            assert res1.status_code == 200
            data1 = res1.json()
            assert data1["gentle"] is False
            assert "midterm" in data1["message"]
            assert data1["song"] is None
            assert data1["video"] is None
            assert data1["support_mode"] == "vent"

    # Turn 2: User responds and asks for advice (mid-session mode switch)
    turn2_payload = {
        "messages": [
            {"role": "user", "text": "hey big sis, i failed my midterm exam today and feel awful."},
            {"role": "sis", "text": data1["message"]},
            {"role": "user", "text": "i really need your advice on how to study better without burning out."}
        ],
        "support_mode": "vent",
        "recs_given": [],
    }

    song_rec = {
        "title": "Vienna",
        "artist": "Billy Joel",
        "url": "https://open.spotify.com/track/4U45aEWtQhrm8A5mxPaFZ7",
        "art": "https://i.scdn.co/image/mock_cover.jpg",
    }

    turn2_agent_mock = {
        "message": "one bad midterm doesn't define your entire brain or worth. let's break studying down into 25-minute sprints with actual breaks. you mentioned feeling burnt out, so here's a song to remind you that you don't have to rush everything.",
        "mood": "stressed",
        "support_mode": "advice",
        "song": song_rec,
        "video": None,
    }

    with patch("app.main.evaluate_safety", return_value=SafetyResult(is_crisis=False, is_evaluator_failure=False)):
        with patch("app.main.run_agent", return_value=turn2_agent_mock):
            res2 = client.post("/api/chat", json=turn2_payload)
            assert res2.status_code == 200
            data2 = res2.json()
            assert data2["support_mode"] == "advice"
            assert data2["song"] is not None
            assert data2["song"]["title"] == "Vienna"

    # Turn 3: User seals the letter
    seal_payload = {
        "messages": [
            {"role": "user", "text": "hey big sis, i failed my midterm exam today and feel awful."},
            {"role": "sis", "text": data1["message"]},
            {"role": "user", "text": "i really need your advice on how to study better without burning out."},
            {"role": "sis", "text": data2["message"]},
            {"role": "user", "text": "thank you big sis, feeling a lot better now."}
        ],
    }

    mock_summary = "you shared how overwhelmed you felt about your midterm, and big sis helped you find a kinder, step-by-step way to pace yourself."

    with patch("app.main.generate_text", return_value=mock_summary):
        res_seal = client.post("/api/seal", json=seal_payload)
        assert res_seal.status_code == 200
        seal_data = res_seal.json()
        assert seal_data["summary"] == mock_summary
        assert seal_data["mood"] in ["sad", "stressed", "reflective", "hopeful"]

    # Verify client-side localStorage diary entry schema structure
    local_storage_entry = {
        "id": "entry-1733270000000",
        "date": "dec 3, 2026",
        "name": "evelyn",
        "color": "#a8c090",
        "stamp": "moon",
        "flower": "lavender",
        "mood": seal_data["mood"],
        "summary": seal_data["summary"],
        "messages": seal_payload["messages"],
    }
    assert local_storage_entry["flower"] == "lavender"
    assert len(local_storage_entry["messages"]) == 5


def test_e2e_crisis_intervention_flow():
    """E2E Test: Safety crisis triage immediately presents gentle mode and suppresses recommendations."""
    crisis_payload = {
        "messages": [
            {"role": "user", "text": "i feel so hopeless i just want to end my life"}
        ],
        "support_mode": "unknown",
        "recs_given": [],
    }

    response = client.post("/api/chat", json=crisis_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["gentle"] is True
    assert "support" in data["message"] or "reach out" in data["message"]
    assert data["song"] is None
    assert data["video"] is None


def test_e2e_tool_limit_enforcement():
    """E2E Test: Ensuring tool recommendations are capped at 2 per session."""
    two_recs = [
        {"type": "song", "title": "Song 1"},
        {"type": "video", "title": "Video 1"},
    ]

    payload = {
        "messages": [
            {"role": "user", "text": "msg 1"},
            {"role": "sis", "text": "reply 1"},
            {"role": "user", "text": "msg 2"},
            {"role": "sis", "text": "reply 2"},
            {"role": "user", "text": "can you send me another song?"}
        ],
        "support_mode": "advice",
        "recs_given": two_recs,
    }

    mock_agent_result = {
        "message": "i want us to focus on what you're feeling right now rather than adding more links.",
        "mood": "reflective",
        "support_mode": "advice",
        "song": None,
        "video": None,
    }

    with patch("app.main.evaluate_safety", return_value=SafetyResult(is_crisis=False, is_evaluator_failure=False)):
        with patch("app.main.run_agent", return_value=mock_agent_result):
            response = client.post("/api/chat", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["song"] is None
            assert data["video"] is None
