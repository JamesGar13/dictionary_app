import json
import re
import tempfile
from pathlib import Path
import yt_dlp


class YouTubeVideoService:
    def __init__(self, auth_file: str = "data/yt_browser.json"):
        self.auth_path = Path(auth_file)
        self._cookie_file_path: str | None = self._prepare_netscape_cookies()

    def _prepare_netscape_cookies(self) -> str | None:
        """Конвертує cookie з data/yt_browser.json у формат Netscape для yt-dlp (без DPAPI)."""
        if not self.auth_path.exists():
            return None
        try:
            data = json.loads(self.auth_path.read_text(encoding="utf-8"))
            raw_cookie = data.get("cookie", "")
            if not raw_cookie:
                return None

            lines = ["# Netscape HTTP Cookie File\n"]
            for pair in raw_cookie.split(";"):
                pair = pair.strip()
                if "=" not in pair:
                    continue
                name, value = pair.split("=", 1)
                lines.append(
                    f".youtube.com\tTRUE\t/\tTRUE\t2147483647\t{name.strip()}\t{value.strip()}\n"
                )

            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt", delete=False, encoding="utf-8"
            )
            tmp.writelines(lines)
            tmp.close()
            return tmp.name
        except Exception:
            return None

    def search_videos(self, query: str, limit: int = 12) -> list[dict]:
        """Шукає відео на YouTube за текстовим запитом і повертає список метаданих."""
        search_opts = {
            "quiet": True,
            "no_warnings": True,
            "no_color": True,
            "extract_flat": True,
        }
        with yt_dlp.YoutubeDL(search_opts) as ydl:
            info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)

        videos = []
        for entry in (info or {}).get("entries", []) or []:
            if not entry:
                continue
            video_id = entry.get("id")
            if not video_id:
                continue

            duration_sec = entry.get("duration")
            duration_str = self._format_duration(duration_sec) if duration_sec else "Відео"

            thumbnails = entry.get("thumbnails") or []
            thumb_url = (
                thumbnails[-1]["url"]
                if thumbnails
                else f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
            )

            videos.append({
                "videoId": video_id,
                "title": entry.get("title", "Без назви"),
                "channel": entry.get("channel") or entry.get("uploader") or "YouTube",
                "duration": duration_str,
                "thumbnail": thumb_url,
            })
        return videos

    def _try_extract(
        self,
        url: str,
        clients: list[str],
        use_cookies: bool = False,
    ) -> str:
        opts = {
            "format": "best[vcodec!=none][acodec!=none]/b/best",
            "quiet": True,
            "no_warnings": True,
            "no_color": True,
            "extractor_args": {"youtube": {"player_client": clients}},
        }
        if use_cookies and self._cookie_file_path:
            opts["cookiefile"] = self._cookie_file_path

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                raise RuntimeError("Порожня відповідь від yt-dlp.")

            if info.get("url"):
                return info["url"]

            formats = [
                f for f in info.get("formats") or []
                if f.get("vcodec") not in (None, "none")
                and f.get("acodec") not in (None, "none")
                and f.get("url")
            ]
            if formats:
                return formats[-1]["url"]

            raise RuntimeError("Не вдалося отримати прямий потік для цього відео.")

    def get_stream_url(self, video_id: str) -> str:
        url = f"https://www.youtube.com/watch?v={video_id}"
        attempts: list[tuple[list[str], bool]] = [
            (["android", "web"], False),
            (["tv_embedded", "web"], False),
            (["android", "web"], True),
            (["mweb", "web"], True),
        ]

        last_error: Exception | None = None
        for clients, use_cookies in attempts:
            if use_cookies and not self._cookie_file_path:
                continue
            try:
                return self._try_extract(url, clients=clients, use_cookies=use_cookies)
            except Exception as ex:
                last_error = ex
                continue

        clean_msg = re.sub(r"\x1b\[[0-9;]*m", "", str(last_error or "Невідома помилка"))
        raise RuntimeError(clean_msg) from last_error

    def cleanup_cache(self):
        """Залишено для сумісності з викликами при закритті плеєра."""
        pass

    @staticmethod
    def _format_duration(seconds: int | float) -> str:
        total = int(seconds)
        mins, secs = divmod(total, 60)
        hours, mins = divmod(mins, 60)
        if hours > 0:
            return f"{hours}:{mins:02d}:{secs:02d}"
        return f"{mins}:{secs:02d}"