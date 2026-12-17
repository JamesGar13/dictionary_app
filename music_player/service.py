import json
import os
import random
from pathlib import Path

vlc_dir = Path(r"C:\Program Files\VideoLAN\VLC")
if vlc_dir.exists():
    os.add_dll_directory(str(vlc_dir))

import vlc
import yt_dlp
from ytmusicapi import YTMusic
from google_auth.service import GoogleAccountService


class YTMusicService:
    def __init__(
        self,
        google_auth: GoogleAccountService | None = None,
        auth_file: str = "data/yt_browser.json",
    ):
        self.google_auth = google_auth or GoogleAccountService()
        self.auth_path = Path(auth_file)
        self.public_ytmusic = YTMusic()
        self.ytmusic: YTMusic | None = None
        self._init_browser_fallback()

        self.vlc_instance = vlc.Instance("--no-video", "--quiet")
        self.player = self.vlc_instance.media_player_new()
        self.ydl_opts = {
            "format": "bestaudio/best",
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
        }

    @property
    def is_authenticated(self) -> bool:
        return self.google_auth.is_logged_in or self.ytmusic is not None

    def _init_browser_fallback(self):
        if not self.auth_path.exists():
            return
        try:
            raw = json.loads(self.auth_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and raw.get("cookie"):
                cleaned = {
                    "accept": "*/*",
                    "accept-encoding": "gzip, deflate",
                    "accept-language": raw.get("accept-language", "uk-UA,uk;q=0.9,en;q=0.8"),
                    "content-type": "application/json",
                    "cookie": raw["cookie"],
                    "origin": "https://music.youtube.com",
                    "referer": "https://music.youtube.com/",
                    "user-agent": raw.get(
                        "user-agent",
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    ),
                    "x-goog-authuser": str(raw.get("x-goog-authuser", "0")),
                    "x-origin": "https://music.youtube.com",
                }
                self.ytmusic = YTMusic(json.dumps(cleaned))
        except Exception:
            self.ytmusic = None

    def search_tracks(self, query: str, limit: int = 15, shuffle: bool = False) -> list[dict]:
        try:
            results = self.public_ytmusic.search(query, filter="songs", limit=limit)
            tracks = []
            for item in results or []:
                video_id = item.get("videoId")
                if not video_id:
                    continue
                artists = ", ".join(a.get("name", "") for a in (item.get("artists") or []) if a.get("name"))
                thumbs = item.get("thumbnails") or []
                tracks.append({
                    "videoId": video_id,
                    "title": item.get("title", "Без назви"),
                    "artist": artists or "YouTube Music",
                    "thumbnail": thumbs[-1]["url"] if thumbs else None,
                })
            if shuffle and tracks:
                random.shuffle(tracks)
            return tracks
        except Exception as ex:
            print(f"Помилка пошуку YT Music: {ex}")
            return []

    def get_my_liked_tracks(self, limit: int = 40, shuffle: bool = False) -> tuple[list[dict], str | None]:
        # 1. Пріоритет — офіційний Google OAuth (працює стабільно і без ручних cookie)
        if self.google_auth.is_logged_in:
            tracks, err = self.google_auth.get_liked_music_tracks(limit=limit)
            if tracks:
                if shuffle:
                    random.shuffle(tracks)
                return tracks, None
            return [], err

        return [], "Увійди в Google-акаунт у панелі зліва"

    def play_video_id(self, video_id: str, volume: int = 50):
        url = f"https://music.youtube.com/watch?v={video_id}"
        with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            stream_url = info["url"]

        media = self.vlc_instance.media_new(stream_url)
        self.player.set_media(media)
        self.player.audio_set_volume(volume)
        self.player.play()

    def pause_toggle(self):
        self.player.pause()

    def stop(self):
        self.player.stop()

    def set_volume(self, volume_0_to_100: int):
        self.player.audio_set_volume(max(0, min(100, int(volume_0_to_100))))

    def is_ended(self) -> bool:
        return self.player.get_state() == vlc.State.Ended