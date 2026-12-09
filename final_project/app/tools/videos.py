import os
import logging
from typing import Optional
import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("dear_diary.tools.videos")


def search_video(query: str) -> Optional[dict]:
    """Searches YouTube for a video related to the query phrase.

    Args:
        query: Generic topic phrase (e.g. "dealing with school pressure", "coping with homesickness").

    Returns:
        A dict with title, channel, video_id, thumbnail; or None if not found or on error.
    """
    if not query or not query.strip():
        return None

    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        logger.warning("YOUTUBE_API_KEY is missing from environment.")
        return None

    query_clean = query.strip()
    params = {
        "part": "snippet",
        "type": "video",
        "maxResults": "1",
        "q": query_clean,
        "key": api_key,
    }

    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(
                "https://www.googleapis.com/youtube/v3/search",
                params=params,
            )
            if response.status_code != 200:
                logger.error("YouTube search failed with status: %d", response.status_code)
                return None

            data = response.json()
            items = data.get("items", [])
            if not items:
                return None

            item = items[0]
            video_id = item.get("id", {}).get("videoId", "")
            if not video_id:
                return None

            snippet = item.get("snippet", {})
            title = snippet.get("title", query_clean)
            channel = snippet.get("channelTitle", "YouTube")
            thumbnails = snippet.get("thumbnails", {})
            thumbnail_url = (
                thumbnails.get("medium", {}).get("url")
                or thumbnails.get("default", {}).get("url")
                or ""
            )

            return {
                "title": title,
                "channel": channel,
                "video_id": video_id,
                "thumbnail": thumbnail_url,
            }
    except Exception as e:
        logger.error("YouTube search exception: %s", type(e).__name__)
        return None
