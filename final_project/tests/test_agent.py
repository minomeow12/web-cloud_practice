import pytest
from unittest.mock import patch, MagicMock
from app.agent import run_agent, _detect_fallback_mood, VALID_MOODS


def test_detect_fallback_mood():
    """Verify fallback mood heuristic maps keywords appropriately."""
    assert _detect_fallback_mood("i feel so lonely and isolated") == "lonely"
    assert _detect_fallback_mood("so stressed about my upcoming exam") == "stressed"
    assert _detect_fallback_mood("i am crying and feeling so sad") == "sad"
    assert _detect_fallback_mood("so angry and frustrated at my roommate") == "frustrated"
    assert _detect_fallback_mood("i am so proud and happy today") == "hopeful"
    assert _detect_fallback_mood("just thinking about how time flies") == "reflective"


def test_run_agent_offline_fallback_first_turn():
    """Verify that when no Gemini client is configured, agent returns valid first turn fallback."""
    messages = [{"role": "user", "text": "dear diary, today was a rough day"}]
    with patch("app.agent.get_genai_client", return_value=None):
        result = run_agent(messages=messages, support_mode="unknown", recs_given=[])
        assert "do you want my honest advice, or do you just need to let it out?" in result["message"]
        assert result["message"] == result["message"].lower()
        assert result["mood"] in VALID_MOODS
        assert result["song"] is None
        assert result["video"] is None


def test_run_agent_offline_fallback_subsequent_turn():
    """Verify offline fallback for subsequent turns."""
    messages = [
        {"role": "user", "text": "i feel so overwhelmed with work"},
        {"role": "sis", "text": "do you want my honest advice, or do you just need to let it out?"},
        {"role": "user", "text": "just need to vent, everything is piling up"},
    ]
    with patch("app.agent.get_genai_client", return_value=None):
        result = run_agent(messages=messages, support_mode="vent", recs_given=[])
        assert "i'm right here with you" in result["message"]
        assert result["message"] == result["message"].lower()
        assert result["support_mode"] == "vent"
        assert result["song"] is None
        assert result["video"] is None


def test_run_agent_pre_execution_constraints_first_turn():
    """Verify that tools are NOT passed to Gemini on turn 1."""
    messages = [{"role": "user", "text": "i failed my driving test today"}]

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = '{"message": "oh no, i\'m so sorry about your test. do you want my honest advice, or do you just need to let it out?", "mood": "sad", "support_mode": "vent"}'
    mock_client.models.generate_content.return_value = mock_response

    with patch("app.agent.get_genai_client", return_value=mock_client):
        result = run_agent(messages=messages, support_mode="unknown", recs_given=[])

        # Verify generate_content was called with tools=None
        _, kwargs = mock_client.models.generate_content.call_args
        config = kwargs.get("config")
        assert config.tools is None
        assert result["song"] is None
        assert result["video"] is None


def test_run_agent_pre_execution_constraints_max_recs():
    """Verify that tools are disabled once 2 recommendations have already been given."""
    messages = [
        {"role": "user", "text": "first entry"},
        {"role": "sis", "text": "response 1"},
        {"role": "user", "text": "second entry"},
        {"role": "sis", "text": "response 2 with rec 1"},
        {"role": "user", "text": "third entry"},
    ]
    recs_given = [
        {"type": "song", "title": "Song 1"},
        {"type": "video", "title": "Video 1"},
    ]

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = '{"message": "i hear you loud and clear. you have so much on your plate right now.", "mood": "stressed", "support_mode": "vent"}'
    mock_client.models.generate_content.return_value = mock_response

    with patch("app.agent.get_genai_client", return_value=mock_client):
        result = run_agent(messages=messages, support_mode="vent", recs_given=recs_given)

        _, kwargs = mock_client.models.generate_content.call_args
        config = kwargs.get("config")
        assert config.tools is None
        assert result["song"] is None
        assert result["video"] is None


def test_run_agent_tools_enabled_on_turn_2_with_mock_tool_call():
    """Verify tool execution passes song/video recommendations when tools are called."""
    messages = [
        {"role": "user", "text": "i'm really stressed about exams"},
        {"role": "sis", "text": "do you want my advice or to vent?"},
        {"role": "user", "text": "give me some advice please, i can't focus"},
    ]

    mock_song = {
        "title": "Vienna",
        "artist": "Billy Joel",
        "url": "https://open.spotify.com/track/vienna",
        "art": "https://i.scdn.co/vienna.jpg",
    }

    mock_client = MagicMock()

    # Simulate Gemini calling search_song tool during generate_content
    def mock_generate_content(model, contents, config):
        if config.tools:
            # Execute tool directly as Gemini runtime would
            tool_fn = next((t for t in config.tools if t.__name__ == "tool_search_song"), None)
            if tool_fn:
                with patch("app.agent.search_song", return_value=mock_song):
                    tool_fn(title="Vienna", artist="Billy Joel")

        resp = MagicMock()
        resp.text = '{"message": "you are putting so much pressure on yourself. slow down, you\'re doing better than you think. you mentioned studying, so here is a song about slowing down.", "mood": "stressed", "support_mode": "advice"}'
        return resp

    mock_client.models.generate_content.side_effect = mock_generate_content

    with patch("app.agent.get_genai_client", return_value=mock_client):
        result = run_agent(messages=messages, support_mode="advice", recs_given=[])
        assert result["song"] is not None
        assert result["song"]["title"] == "Vienna"
        assert result["mood"] == "stressed"
        assert result["support_mode"] == "advice"
        assert result["message"] == result["message"].lower()


def test_run_agent_mid_session_mode_switch_vent_to_advice():
    """Verify that Big Sis dynamically updates support_mode when user switches from vent to advice."""
    messages = [
        {"role": "user", "text": "everything went wrong today"},
        {"role": "sis", "text": "i'm right here. do you want advice or to let it out?"},
        {"role": "user", "text": "let it out"},
        {"role": "sis", "text": "i'm listening, let it all out."},
        {"role": "user", "text": "actually, what should i do next? what is your advice?"},
    ]

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = '{"message": "take one small step at a time. first, get a glass of water and rest for ten minutes.", "mood": "reflective", "support_mode": "advice"}'
    mock_client.models.generate_content.return_value = mock_response

    with patch("app.agent.get_genai_client", return_value=mock_client):
        result = run_agent(messages=messages, support_mode="vent", recs_given=[])
        assert result["support_mode"] == "advice"
        assert "take one small step" in result["message"]


def test_run_agent_mid_session_mode_switch_advice_to_vent():
    """Verify that Big Sis dynamically updates support_mode when user switches from advice to vent."""
    messages = [
        {"role": "user", "text": "i need advice on my resume"},
        {"role": "sis", "text": "happy to help you polish it up."},
        {"role": "user", "text": "actually never mind, i just want to vent without advice right now"},
    ]

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = '{"message": "i completely understand. no advice right now, just holding space for you.", "mood": "reflective", "support_mode": "vent"}'
    mock_client.models.generate_content.return_value = mock_response

    with patch("app.agent.get_genai_client", return_value=mock_client):
        result = run_agent(messages=messages, support_mode="advice", recs_given=[])
        assert result["support_mode"] == "vent"
        assert "no advice right now" in result["message"]
