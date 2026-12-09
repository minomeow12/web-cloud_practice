import os
import time
import base64
import logging
from typing import Optional, Any
import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("dear_diary.tools.songs")

# In-memory token cache
_token_cache: dict[str, Any] = {
    "access_token": None,
    "expires_at": 0.0,
}


def _get_spotify_access_token() -> Optional[str]:
    """Retrieves or refreshes a Spotify OAuth2 Client Credentials access token."""
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")

    if not client_id or not client_secret:
        logger.warning("SPOTIFY_CLIENT_ID or SPOTIFY_CLIENT_SECRET is missing.")
        return None

    now = time.time()
    if _token_cache["access_token"] and _token_cache["expires_at"] > now + 60:
        return _token_cache["access_token"]

    try:
        auth_header = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
        headers = {
            "Authorization": f"Basic {auth_header}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        data = {"grant_type": "client_credentials"}

        with httpx.Client(timeout=5.0) as client:
            response = client.post(
                "https://accounts.spotify.com/api/token",
                headers=headers,
                data=data,
            )
            if response.status_code == 200:
                body = response.json()
                token = body.get("access_token")
                expires_in = body.get("expires_in", 3600)
                _token_cache["access_token"] = token
                _token_cache["expires_at"] = now + expires_in
                return token
            else:
                logger.error("Spotify token request failed with status: %d", response.status_code)
                return None
    except Exception as e:
        logger.error("Spotify token request exception: %s", type(e).__name__)
        return None


def search_song(title: str, artist: str = "") -> Optional[dict]:
    """Searches for a track on Spotify and returns track metadata or None.

    Args:
        title: The track name (e.g. "Unwritten").
        artist: Optional artist name (e.g. "Natasha Bedingfield").

    Returns:
        A dict with title, artist, url, art; or None if not found or on error.
    """
    if not title or not title.strip():
        return None

    title_clean = title.strip()
    artist_clean = artist.strip() if artist else ""

    token = _get_spotify_access_token()
    if not token:
        return None

    query = f"{title_clean} {artist_clean}".strip()
    headers = {"Authorization": f"Bearer {token}"}
    params = {"q": query, "type": "track,album", "limit": "3"}

    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(
                "https://api.spotify.com/v1/search",
                headers=headers,
                params=params,
            )
            if response.status_code != 200:
                logger.error("Spotify search failed with status: %d", response.status_code)
                return None

            data = response.json()
            track_items = data.get("tracks", {}).get("items", [])
            album_items = data.get("albums", {}).get("items", [])

            if track_items:
                track = track_items[0]
                track_name = track.get("name", title_clean)
                artists = [a.get("name") for a in track.get("artists", []) if a.get("name")]
                track_artist = ", ".join(artists) if artists else (artist_clean or "Unknown Artist")
                track_url = track.get("external_urls", {}).get("spotify", "")
                images = track.get("album", {}).get("images", [])
                album_art = images[0].get("url", "") if images else ""

                return {
                    "title": track_name,
                    "artist": track_artist,
                    "url": track_url,
                    "art": album_art,
                }

            if album_items:
                album = album_items[0]
                album_name = album.get("name", title_clean)
                artists = [a.get("name") for a in album.get("artists", []) if a.get("name")]
                album_artist = ", ".join(artists) if artists else (artist_clean or "Unknown Artist")
                album_url = album.get("external_urls", {}).get("spotify", "")
                images = album.get("images", [])
                album_art = images[0].get("url", "") if images else ""

                return {
                    "title": album_name,
                    "artist": album_artist,
                    "url": album_url,
                    "art": album_art,
                }

            return None
    except Exception as e:
        logger.error("Spotify search exception: %s", type(e).__name__)
        return None
