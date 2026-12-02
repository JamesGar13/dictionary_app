import os
from pathlib import Path

vlc_dir = Path(r"C:\Program Files\VideoLAN\VLC")
if vlc_dir.exists():
    os.add_dll_directory(str(vlc_dir))

import vlc
import yt_dlp
from ytmusicapi import YTMusic


class YTMusicService:
    def __init__(self, auth_file: str = "data/yt_browser.json"):
        self.auth_path = Path(auth_file)
        self.public_ytmusic = YTMusic()  # Надійний клієнт для пошуку без авторизації

        if self.auth_path.exists():
            try:
                self.ytmusic = YTMusic(str(self.auth_path))
                self.is_authenticated = True
            except Exception as ex:
                print(f"Не вдалося прочитати {auth_file}: {ex}")
                self.ytmusic = self.public_ytmusic
                self.is_authenticated = False
        else:
            self.ytmusic = self.public_ytmusic
            self.is_authenticated = False

        self.vlc_instance = vlc.Instance("--no-video", "--quiet")
        self.player = self.vlc_instance.media_player_new()

        self.ydl_opts = {
            "format": "bestaudio/best",
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
        }
    def _extract_thumbnail(self, item: dict) -> str | None:
        thumbnails = item.get("thumbnails", [])
        if thumbnails:
            # Беремо останній елемент списку (зазвичай найбільша якість)
            return thumbnails[-1].get("url")
        return None
    
    def search_tracks(self, query: str, limit: int = 10) -> list[dict]:
        """Шукає пісні в YouTube Music (через публічний API, щоб уникнути помилок сесії)."""
        try:
            results = self.public_ytmusic.search(query, filter="songs", limit=limit)
        except Exception as ex:
            print(f"Помилка пошуку YT Music: {ex}")
            return []

        tracks = []
        for item in results:
            video_id = item.get("videoId")
            if not video_id:
                continue
            artists = ", ".join(a["name"] for a in item.get("artists", []))
            tracks.append({
                "videoId": video_id,
                "title": item.get("title", "Без назви"),
                "artist": artists or "YouTube Music",
                "thumbnail": self._extract_thumbnail(item),
            })
        return tracks

    def get_my_liked_tracks(self, limit: int = 25) -> list[dict]:
        """Отримує вподобані треки з особистого акаунта."""
        if not self.is_authenticated:
            return []
        try:
            liked = self.ytmusic.get_liked_songs(limit=limit)
            tracks = []
            for item in liked.get("tracks", []):
                video_id = item.get("videoId")
                if not video_id:
                    continue
                artists = ", ".join(a["name"] for a in item.get("artists", []))
                tracks.append({
                "videoId": video_id,
                "title": item.get("title", "Без назви"),
                "artist": artists or "YouTube Music",
                "thumbnail": self._extract_thumbnail(item),
            })
            return tracks
        except Exception as ex:
            print(f"Помилка завантаження бібліотеки YT Music: {ex}")
            return []

    def play_video_id(self, video_id: str, volume: int = 50):
        """Отримує пряме посилання на аудіопотік і запускає його у VLC."""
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