import os
import logging
from typing import Any, Optional, Type, Union
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("dear_diary.llm")

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")


def get_genai_client():
    """Returns an authenticated Gemini API client using google-genai."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY is not set in environment.")
        return None
    try:
        from google import genai
        return genai.Client(api_key=api_key)
    except Exception as e:
        logger.error("Failed to initialize Gemini client: %s", type(e).__name__)
        return None


def generate_text(
    prompt: Union[str, list[Any]],
    system_instruction: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.7,
) -> Optional[str]:
    """Generates plain text response using Gemini without logging sensitive content."""
    client = get_genai_client()
    if not client:
        return None

    candidate_models = list(dict.fromkeys([model, DEFAULT_MODEL, "gemini-3.5-flash", "gemini-3.5-flash-lite"]))
    for candidate in candidate_models:
        try:
            from google.genai import types

            config = types.GenerateContentConfig(
                temperature=temperature,
                system_instruction=system_instruction,
            )
            response = client.models.generate_content(
                model=candidate,
                contents=prompt,
                config=config,
            )
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            logger.warning("generate_text failed on model %s: %s", candidate, type(e).__name__)
            continue

    logger.error("generate_text failed on all candidate models")
    return None


def generate_structured(
    prompt: Union[str, list[Any]],
    response_schema: Type[BaseModel],
    system_instruction: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.2,
) -> Optional[BaseModel]:
    """Generates structured response parsed into a Pydantic model using Gemini structured output."""
    client = get_genai_client()
    if not client:
        return None

    candidate_models = list(dict.fromkeys([model, DEFAULT_MODEL, "gemini-3.5-flash", "gemini-3.5-flash-lite"]))
    for candidate in candidate_models:
        try:
            from google.genai import types

            config = types.GenerateContentConfig(
                temperature=temperature,
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=response_schema,
            )
            response = client.models.generate_content(
                model=candidate,
                contents=prompt,
                config=config,
            )
            if response and response.parsed:
                return response.parsed
            if response and response.text:
                return response_schema.model_validate_json(response.text)
        except Exception as e:
            logger.warning("generate_structured failed on model %s: %s", candidate, type(e).__name__)
            continue

    logger.error("generate_structured failed on all candidate models")
    return None
