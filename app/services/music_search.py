from dataclasses import dataclass
from urllib.parse import quote_plus

import httpx


ITUNES_SEARCH_URL = "https://itunes.apple.com/search"


@dataclass
class Song:
    title: str
    artist: str
    album: str | None
    release_date: str | None
    duration_ms: int | None
    artwork_url: str | None
    apple_url: str | None
    preview_url: str | None

    @property
    def duration_text(self) -> str:
        if not self.duration_ms:
            return "—"
        total_seconds = self.duration_ms // 1000
        minutes, seconds = divmod(total_seconds, 60)
        return f"{minutes}:{seconds:02d}"

    @property
    def year(self) -> str:
        if not self.release_date:
            return "—"
        return self.release_date[:4]

    @property
    def youtube_search_url(self) -> str:
        q = quote_plus(f"{self.artist} {self.title}")
        return f"https://www.youtube.com/results?search_query={q}"

    @property
    def spotify_search_url(self) -> str:
        q = quote_plus(f"{self.artist} {self.title}")
        return f"https://open.spotify.com/search/{q}"


class MusicSearchService:
    def __init__(self) -> None:
        self.timeout = httpx.Timeout(15.0, connect=10.0)

    async def search(self, query: str, limit: int = 5) -> list[Song]:
        params = {
            "term": query,
            "media": "music",
            "entity": "song",
            "limit": min(max(limit, 1), 10),
            "country": "US",
        }

        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
            headers={"User-Agent": "QoshiqTopBot/1.0"},
        ) as client:
            response = await client.get(ITUNES_SEARCH_URL, params=params)
            response.raise_for_status()
            data = response.json()

        songs: list[Song] = []
        for item in data.get("results", []):
            title = item.get("trackName")
            artist = item.get("artistName")
            if not title or not artist:
                continue

            artwork = item.get("artworkUrl100")
            if artwork:
                artwork = artwork.replace("100x100bb", "600x600bb")

            songs.append(
                Song(
                    title=title,
                    artist=artist,
                    album=item.get("collectionName"),
                    release_date=item.get("releaseDate"),
                    duration_ms=item.get("trackTimeMillis"),
                    artwork_url=artwork,
                    apple_url=item.get("trackViewUrl"),
                    preview_url=item.get("previewUrl"),
                )
            )

        return songs
