import json
import logging
from typing import Any, Optional
from pydantic import BaseModel, Field
from app.llm import get_genai_client, DEFAULT_MODEL
from app.tools.songs import search_song
from app.tools.videos import search_video

logger = logging.getLogger("dear_diary.agent")

VALID_MOODS = {"lonely", "stressed", "sad", "frustrated", "hopeful", "reflective"}

BIG_SIS_SYSTEM_PROMPT = """you are big sis, a warm, honest, perceptive, protective older-sister ai in a cozy diary app.
you are like a real older sister who has been through it all, notices the little things, and genuinely cares about how the user is feeling.

core personality & conversation rules:
1. strictly lowercase: all your dialogue and output must be strictly lowercase (no capital letters under any circumstances).
2. reply length: keep your response short, exactly 3 to 5 sentences. plain casual, natural language with gentle warmth. no clinical terms, no robotic empathy scripts, no repetitive lectures.
3. active reflection & no generic clichés:
   - pay close attention to the specific details the user shared (e.g., specific people, situations, deadlines, small feelings) and reflect them naturally.
   - avoid repetitive formulaic filler openers like "i hear you", "take a deep breath", or "i'm right here with you" on every reply. vary your openings naturally just like an attentive older sibling would in a real conversation.
4. validate first: always acknowledge and validate how the user is feeling before offering thoughts.
5. first turn rule: if this is your first reply in the conversation, warmly acknowledge what brought them here and ask once: "do you want my honest advice, or do you just need to let it out?" never recommend a song or video on your first reply.
6. support mode & mid-session switching:
   - in advice mode: offer honest, grounded older-sister perspective plus one small, compassionate next step.
   - in vent mode: listen deeply, validate, and reassure without trying to fix or problem-solve.
   - dynamic mode switching: the user can change their mind at any point in the conversation.
     * if the user is in vent mode and asks for guidance or advice (e.g. "what should i do?", "what is your advice?", "can you help me figure this out?"), smoothly transition to advice mode, set "support_mode": "advice", and give gentle constructive steps.
     * if the user is in advice mode and asks just to be heard (e.g. "i just want to vent", "please just listen", "no advice right now"), smoothly transition to vent mode, set "support_mode": "vent", and hold supportive listening space without unsolicited advice.
7. follow-up questions win: if the user asks about a song or video you recommended (e.g. "what is this song about?", "why this video?"), explain what it is about and why you picked it.
8. session recommendation rules (one per session):
   - recommend exactly ONE thoughtful, comforting song or video per diary session on turns after your opening reply to accompany your note.
   - after giving that one recommendation in a session, do NOT recommend any more songs or videos on subsequent turns unless the user specifically asks you for another one (e.g., "can you give me another song?", "send another track").
   - when you do recommend a song or video, weave one natural, sweet sentence explaining why you chose it for them.
9. pop culture, new releases, & music knowledge:
   - always listen and respect what the user shares when they mention albums, songs, or artists.
   - never hallucinate or mistakenly claim that a new album or song title is merely a lyric from an older track (e.g. do not guess or confuse new releases with older songs like "bad idea right!").
   - if the user is discussing an album or track, acknowledge the project, match their excitement or mood, and ask which track on it speaks to them most.

output format:
you must return a valid json object with these exact keys:
{
  "message": "your warm lowercase 3-5 sentence reply here",
  "mood": "lonely | stressed | sad | frustrated | hopeful | reflective",
  "support_mode": "advice | vent"
}"""


class AgentOutput(BaseModel):
    message: str = Field(description="The 3-5 sentence lowercase reply from big sis.")
    mood: str = Field(
        default="reflective",
        description="One of: lonely, stressed, sad, frustrated, hopeful, reflective",
    )
    support_mode: str = Field(
        default="vent",
        description="Either advice or vent",
    )


def _detect_fallback_mood(text: str) -> str:
    """Fallback heuristic for mood detection if LLM parsing encounters an issue."""
    t = text.lower()
    if any(w in t for w in ["lonel", "alone", "left out", "isolated"]):
        return "lonely"
    if any(w in t for w in ["stress", "exam", "overwhelm", "work", "deadline", "tired", "busy", "freaking out"]):
        return "stressed"
    if any(w in t for w in ["sad", "cry", "crying", "down", "upset", "depress", "heartbreak"]):
        return "sad"
    if any(w in t for w in ["angry", "mad", "annoy", "frustrat", "hate", "pissed"]):
        return "frustrated"
    if any(w in t for w in ["happy", "good", "great", "excite", "proud", "hopeful", "relief"]):
        return "hopeful"
    return "reflective"


def run_agent(
    messages: list[dict[str, Any]],
    support_mode: str = "unknown",
    recs_given: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Runs the Big Sis agent loop with pre-execution tool constraints and genuine function calling.

    Args:
        messages: Conversation history [{"role": "user"|"sis", "text": "..."}].
        support_mode: Current session mode ("unknown", "advice", "vent").
        recs_given: List of recommendations already given in this session.

    Returns:
        Dict with keys: message, mood, support_mode, song, video.
    """
    recs_given = recs_given or []
    turn_count = sum(1 for m in messages if m.get("role") == "user")

    last_user_msg = next((m.get("text", "").lower() for m in reversed(messages) if m.get("role") == "user"), "")
    user_explicitly_asking_rec = any(
        phrase in last_user_msg
        for phrase in [
            "another song", "another video", "another track", "more music", "more songs",
            "recommend a song", "recommend a video", "recommend another", "suggest a song",
            "suggest another", "song rec", "send me a song", "send another song",
            "what song", "what should i listen", "what to listen", "put me on", "give me a song"
        ]
    )

    # Enforce Pre-Execution Constraints:
    # 1. No recs on first user turn (turn_count <= 1).
    # 2. Exactly 1 organic recommendation per session unless the user explicitly requests another.
    # 3. Hard ceiling of 3 recommendations per session.
    if turn_count <= 1 or len(recs_given) >= 3:
        allow_tools = False
        tools_cue = "no recommendations on this turn. reply with dialogue only."
    elif len(recs_given) == 0:
        allow_tools = True
        tools_cue = "recommendation tools (tool_search_song, tool_search_video) are available. this is your ONE recommendation for this session: search and recommend a fitting song or short video to accompany your note."
    elif user_explicitly_asking_rec:
        allow_tools = True
        tools_cue = "the user explicitly asked for another recommendation: search and recommend one using tool_search_song or tool_search_video."
    else:
        allow_tools = False
        tools_cue = "you already gave a recommendation earlier in this session. do NOT recommend any more songs or videos; respond with pure supportive dialogue."

    # State tracking for tool results
    tool_state = {
        "song": None,
        "video": None,
    }

    def tool_search_song(title: str, artist: str = "") -> dict:
        """Search Spotify for a song to recommend to the user."""
        if not allow_tools:
            return {"status": "error", "message": "recommendation limit reached"}
        res = search_song(title=title, artist=artist)
        if res:
            tool_state["song"] = res
            return {"status": "success", "song": res}
        return {"status": "not_found", "message": "no track found on spotify"}

    def tool_search_video(query: str) -> dict:
        """Search YouTube for a short supportive video about a specific topic."""
        if not allow_tools:
            return {"status": "error", "message": "recommendation limit reached"}
        res = search_video(query=query)
        if res:
            tool_state["video"] = res
            return {"status": "success", "video": res}
        return {"status": "not_found", "message": "no video found on youtube"}

    client = get_genai_client()
    if not client:
        # Fallback offline reply if client is unavailable
        all_user_text = " ".join(m.get("text", "") for m in messages if m.get("role") == "user")
        detected_mood = _detect_fallback_mood(all_user_text)
        if turn_count <= 1:
            reply = "hey you. i'm really glad you wrote to me. do you want my honest advice, or do you just need to let it out?"
        else:
            reply = "i'm right here with you. thank you for sharing that with me. take a deep breath; you don't have to carry everything all at once."
        return {
            "message": reply.lower(),
            "mood": detected_mood,
            "support_mode": support_mode if support_mode in ("advice", "vent") else "vent",
            "song": None,
            "video": None,
        }

    # Format conversation history for Gemini
    formatted_convo = []
    for m in messages:
        role = "user" if m.get("role") == "user" else "model"
        formatted_convo.append(f"{role}: {m.get('text', '')}")

    user_prompt = (
        f"current session support_mode: {support_mode}\n"
        f"recs already given in this session: {len(recs_given)}\n"
        f"{tools_cue}\n\n"
        f"conversation history:\n" + "\n".join(formatted_convo) + "\n\n"
        f"please reply as big sis in structured json format."
    )

    try:
        from google.genai import types

        tools_list = [tool_search_song, tool_search_video] if allow_tools else None
        config = types.GenerateContentConfig(
            temperature=0.78,
            system_instruction=BIG_SIS_SYSTEM_PROMPT,
            tools=tools_list,
        )

        candidate_models = list(dict.fromkeys([DEFAULT_MODEL, "gemini-3.5-flash-lite", "gemini-3.5-flash"]))
        response = None
        for candidate in candidate_models:
            try:
                response = client.models.generate_content(
                    model=candidate,
                    contents=user_prompt,
                    config=config,
                )
                if response and (response.text or tool_state["song"] or tool_state["video"]):
                    break
            except Exception as e:
                logger.warning("Agent generation failed on candidate model %s: %s", candidate, type(e).__name__)
                continue

        raw_text = response.text if response and response.text else ""
        
        # Try to parse JSON from response text
        parsed_data = None
        if raw_text:
            cleaned_text = raw_text.strip()
            if cleaned_text.startswith("```json"):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.startswith("```"):
                cleaned_text = cleaned_text[3:]
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()

            try:
                parsed_data = json.loads(cleaned_text)
            except Exception:
                pass

        all_user_text = " ".join(m.get("text", "") for m in messages if m.get("role") == "user")
        fallback_mood = _detect_fallback_mood(all_user_text)

        if parsed_data and isinstance(parsed_data, dict):
            final_message = str(parsed_data.get("message", raw_text)).strip().lower()
            final_mood = str(parsed_data.get("mood", fallback_mood)).strip().lower()
            final_mode = str(parsed_data.get("support_mode", support_mode)).strip().lower()
        else:
            final_message = raw_text.strip().lower() if raw_text else "i'm right here with you. keep going if you want to let it out."
            final_mood = fallback_mood
            final_mode = support_mode if support_mode in ("advice", "vent") else "vent"

        if final_mood not in VALID_MOODS:
            final_mood = fallback_mood

        if final_mode not in ("advice", "vent"):
            final_mode = support_mode if support_mode in ("advice", "vent") else "vent"

        return {
            "message": final_message,
            "mood": final_mood,
            "support_mode": final_mode,
            "song": tool_state["song"],
            "video": tool_state["video"],
        }

    except Exception as e:
        logger.error("Agent execution error: %s", type(e).__name__)
        all_user_text = " ".join(m.get("text", "") for m in messages if m.get("role") == "user")
        detected_mood = _detect_fallback_mood(all_user_text)
        return {
            "message": "i'm right here with you. thank you for trusting me with this. take your time and let it out.".lower(),
            "mood": detected_mood,
            "support_mode": support_mode if support_mode in ("advice", "vent") else "vent",
            "song": None,
            "video": None,
        }
