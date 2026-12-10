import os
import logging
from typing import Any, Optional
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from app.safety import evaluate_safety, SafetyResult
from app.agent import run_agent, _detect_fallback_mood
from app.llm import generate_text

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("dear_diary.main")

app = FastAPI(title="Dear Diary API", version="1.0.0")


# --- Models ---
class ChatMessage(BaseModel):
    role: str = Field(description="Role: user or sis")
    text: str = Field(description="Message text")


class RecItem(BaseModel):
    type: str = Field(description="song or video")
    title: Optional[str] = None
    subtitle: Optional[str] = None
    url: Optional[str] = None


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(default_factory=list)
    support_mode: str = Field(default="unknown")
    recs_given: list[dict[str, Any]] = Field(default_factory=list)


class SongPayload(BaseModel):
    title: str
    artist: str
    url: str
    art: str


class VideoPayload(BaseModel):
    title: str
    channel: str
    video_id: str
    thumbnail: str


class ChatResponse(BaseModel):
    message: str
    mood: str
    support_mode: str
    gentle: bool
    song: Optional[SongPayload] = None
    video: Optional[VideoPayload] = None


class SealRequest(BaseModel):
    messages: list[ChatMessage] = Field(default_factory=list)


class SealResponse(BaseModel):
    summary: str
    mood: str


# --- Endpoints ---
@app.get("/health")
def health_check():
    """Health check endpoint for Docker & Cloud Run uptime checks."""
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest):
    """Processes user diary entries through safety triage, agent reasoning, and tool execution."""
    raw_messages = [{"role": m.role, "text": m.text} for m in payload.messages]

    # Step 1: Safety Evaluation (Fast-path regex + Contextual LLM evaluation)
    safety_result: SafetyResult = evaluate_safety(raw_messages)

    # Step 2: Handle Genuine Crisis
    if safety_result.is_crisis:
        all_user_text = " ".join(m.text for m in payload.messages if m.role == "user")
        detected_mood = _detect_fallback_mood(all_user_text)

        gentle_message = (
            "i'm really glad you told me, and i'm taking this seriously. "
            "you deserve more support than a letter can give right now. "
            "please reach out to someone who can be with you tonight."
        )

        return ChatResponse(
            message=gentle_message.lower(),
            mood=detected_mood,
            support_mode="vent",
            gentle=True,
            song=None,
            video=None,
        )

    # Step 3: Run Big Sis Agent with genuine tool calling
    agent_result = run_agent(
        messages=raw_messages,
        support_mode=payload.support_mode,
        recs_given=payload.recs_given,
    )

    song_payload = SongPayload(**agent_result["song"]) if agent_result.get("song") else None
    video_payload = VideoPayload(**agent_result["video"]) if agent_result.get("video") else None

    return ChatResponse(
        message=agent_result["message"],
        mood=agent_result["mood"],
        support_mode=agent_result["support_mode"],
        gentle=False,
        song=song_payload,
        video=video_payload,
    )


@app.post("/api/seal", response_model=SealResponse)
async def seal_endpoint(payload: SealRequest):
    """Generates a warm 1-2 sentence second-person summary of the sealed vent session."""
    raw_messages = [{"role": m.role, "text": m.text} for m in payload.messages]
    all_user_text = " ".join(m.text for m in payload.messages if m.role == "user")
    detected_mood = _detect_fallback_mood(all_user_text)

    if not raw_messages:
        return SealResponse(
            summary="you opened a letter today and took a quiet moment to reflect.",
            mood="reflective",
        )

    # Attempt LLM-generated summary
    transcript = "\n".join(f"{m.role}: {m.text}" for m in payload.messages)
    prompt = (
        "generate a brief 1-2 sentence summary of this diary conversation in second person ('you wrote...', 'big sis...'). "
        "keep it warm, comforting, strictly lowercase, and without long quotes:\n\n"
        f"{transcript}"
    )

    summary_text = generate_text(
        prompt=prompt,
        system_instruction="you summarize diary letters in warm, empathetic second-person strictly lowercase.",
        temperature=0.3,
    )

    if summary_text:
        summary_clean = summary_text.strip().lower()
    else:
        # Client fallback summary template
        first_user = next((m.text for m in payload.messages if m.role == "user"), "")
        snip = (first_user[:60] + "...") if len(first_user) > 60 else first_user
        summary_clean = f"you wrote, '{snip}'. big sis listened and reminded you that you are not alone."

    return SealResponse(
        summary=summary_clean,
        mood=detected_mood,
    )


# --- Static Files Mount ---
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
