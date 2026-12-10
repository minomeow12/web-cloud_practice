import pytest
from unittest.mock import patch, MagicMock
from app.tools.songs import search_song, _token_cache, _get_spotify_access_token
from app.tools.videos import search_video


def test_spotify_missing_credentials(monkeypatch):
    """Verify search_song returns None when credentials are missing."""
    monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
    monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
    _token_cache["access_token"] = None
    _token_cache["expires_at"] = 0.0

    res = search_song("Unwritten", "Natasha Bedingfield")
    assert res is None


def test_spotify_token_caching_and_search_success(monkeypatch):
    """Verify search_song caches the access token and parses track metadata correctly."""
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "mock_id")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "mock_secret")
    _token_cache["access_token"] = None
    _token_cache["expires_at"] = 0.0

    mock_token_resp = MagicMock()
    mock_token_resp.status_code = 200
    mock_token_resp.json.return_value = {
        "access_token": "mock_bearer_token",
        "expires_in": 3600,
    }

    mock_search_resp = MagicMock()
    mock_search_resp.status_code = 200
    mock_search_resp.json.return_value = {
        "tracks": {
            "items": [
                {
                    "name": "Unwritten",
                    "artists": [{"name": "Natasha Bedingfield"}],
                    "external_urls": {"spotify": "https://open.spotify.com/track/12345"},
                    "album": {
                        "images": [{"url": "https://i.scdn.co/image/abcde"}]
                    },
                }
            ]
        }
    }

    with patch("httpx.Client.post", return_value=mock_token_resp):
        with patch("httpx.Client.get", return_value=mock_search_resp):
            res = search_song("Unwritten", "Natasha Bedingfield")
            assert res is not None
            assert res["title"] == "Unwritten"
            assert res["artist"] == "Natasha Bedingfield"
            assert res["url"] == "https://open.spotify.com/track/12345"
            assert res["art"] == "https://i.scdn.co/image/abcde"


def test_spotify_empty_results_handling(monkeypatch):
    """Verify search_song returns None when no items match."""
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "mock_id")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "mock_secret")
    _token_cache["access_token"] = "valid_cached_token"
    _token_cache["expires_at"] = 9999999999.0

    mock_search_resp = MagicMock()
    mock_search_resp.status_code = 200
    mock_search_resp.json.return_value = {"tracks": {"items": []}}

    with patch("httpx.Client.get", return_value=mock_search_resp):
        res = search_song("non_existent_track_xyz_999")
        assert res is None


def test_youtube_missing_api_key(monkeypatch):
    """Verify search_video returns None when YOUTUBE_API_KEY is not set."""
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    res = search_video("coping with exam stress")
    assert res is None


def test_youtube_search_success(monkeypatch):
    """Verify search_video parses YouTube v3 response correctly."""
    monkeypatch.setenv("YOUTUBE_API_KEY", "mock_yt_key")

    mock_yt_resp = MagicMock()
    mock_yt_resp.status_code = 200
    mock_yt_resp.json.return_value = {
        "items": [
            {
                "id": {"videoId": "dQw4w9WgXcQ"},
                "snippet": {
                    "title": "Dealing with School Pressure",
                    "channelTitle": "Supportive Channel",
                    "thumbnails": {
                        "medium": {"url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/mqdefault.jpg"}
                    },
                },
            }
        ]
    }

    with patch("httpx.Client.get", return_value=mock_yt_resp):
        res = search_video("dealing with school pressure")
        assert res is not None
        assert res["title"] == "Dealing with School Pressure"
        assert res["channel"] == "Supportive Channel"
        assert res["video_id"] == "dQw4w9WgXcQ"
        assert res["thumbnail"] == "https://i.ytimg.com/vi/dQw4w9WgXcQ/mqdefault.jpg"


def test_youtube_quota_or_error_handling(monkeypatch):
    """Verify search_video returns None gracefully on 403 quota exceeded."""
    monkeypatch.setenv("YOUTUBE_API_KEY", "mock_yt_key")

    mock_error_resp = MagicMock()
    mock_error_resp.status_code = 403

    with patch("httpx.Client.get", return_value=mock_error_resp):
        res = search_video("exam pressure")
        assert res is None
