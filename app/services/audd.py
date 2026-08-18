from dataclasses import dataclass
from urllib.parse import quote_plus
import httpx


AUDD_URL = "https://api.audd.io/"


@dataclass
class RecognizedSong:
    title: str
    artist: str
    album: str | None
    release_date: str | None
    song_link: str | None
    apple_url: str | None
    spotify_url: str | None
    artwork_url: str | None

    @property
    def youtube_search_url(self) -> str:
        q = quote_plus(f"{self.artist} {self.title}")
        return f"https://www.youtube.com/results?search_query={q}"


class AudDService:
    def __init__(self, api_token: str):
        self.api_token = api_token

    async def recognize(
        self,
        audio_bytes: bytes,
        filename: str = "audio.ogg",
        content_type: str = "application/octet-stream",
    ) -> RecognizedSong | None:
        data = {
            "api_token": self.api_token,
            "return": "apple_music,spotify",
        }
        files = {
            "file": (filename, audio_bytes, content_type),
        }

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(40.0, connect=15.0),
            follow_redirects=True,
            headers={"User-Agent": "QoshiqTopBot/1.0"},
        ) as client:
            response = await client.post(AUDD_URL, data=data, files=files)
            response.raise_for_status()
            payload = response.json()

        if payload.get("status") != "success":
            error = payload.get("error", {})
            message = error.get("error_message") or "AudD API xatosi"
            raise RuntimeError(message)

        result = payload.get("result")
        if not result:
            return None

        apple = result.get("apple_music") or {}
        spotify = result.get("spotify") or {}

        spotify_url = None
        if isinstance(spotify, dict):
            spotify_url = (spotify.get("external_urls") or {}).get("spotify")

        artwork = None
        if isinstance(apple, dict):
            art = apple.get("artwork") or {}
            artwork = art.get("url")
            if artwork:
                artwork = artwork.replace("{w}", "600").replace("{h}", "600")

        return RecognizedSong(
            title=result.get("title") or "Noma'lum",
            artist=result.get("artist") or "Noma'lum",
            album=result.get("album"),
            release_date=result.get("release_date"),
            song_link=result.get("song_link"),
            apple_url=apple.get("url") if isinstance(apple, dict) else None,
            spotify_url=spotify_url,
            artwork_url=artwork,
        )
