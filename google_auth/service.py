import json
import os
from pathlib import Path
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import re

# Дозволяє oauthlib приймати еквівалентні/перевпорядковані scopes від Google
os.environ["OAUTHLIB_RELAX_TOKEN_SCOPE"] = "1"

YOUTUBE_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    YOUTUBE_SCOPE,
]

class GoogleAccountService:
    def __init__(
        self,
        client_secret_path: str = "data/google_client_secret.json",
        auth_storage_path: str = "data/google_auth.json",
    ):
        self.client_secret_path = Path(client_secret_path)
        self.auth_storage_path = Path(auth_storage_path)
        self.auth_storage_path.parent.mkdir(parents=True, exist_ok=True)

        self.creds: Credentials | None = None
        self.profile: dict = {}
        self._load_saved_session()

    def _load_saved_session(self):
        if not self.auth_storage_path.exists():
            return
        try:
            raw = json.loads(self.auth_storage_path.read_text(encoding="utf-8"))
            token_data = raw.get("credentials")
            self.profile = raw.get("profile") or {}
            if token_data:
                self.creds = Credentials.from_authorized_user_info(token_data, SCOPES)
                if self.creds and self.creds.expired and self.creds.refresh_token:
                    self.creds.refresh(Request())
                    self._save_session()
        except Exception as ex:
            print(f"[GOOGLE AUTH] Помилка читання сесії: {ex}")
            self.creds = None
            self.profile = {}

    def _save_session(self):
        if not self.creds:
            return
        payload = {
            "credentials": json.loads(self.creds.to_json()),
            "profile": self.profile,
        }
        self.auth_storage_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=4),
            encoding="utf-8",
        )

    @property
    def is_logged_in(self) -> bool:
        return bool(self.creds and self.creds.valid)

    def get_valid_credentials(self) -> Credentials | None:
        if not self.creds:
            return None
        if self.creds.expired and self.creds.refresh_token:
            try:
                self.creds.refresh(Request())
                self._save_session()
            except Exception:
                return None
        return self.creds if self.creds.valid else None

    def sign_in(self) -> tuple[bool, str]:
        """Відкриває вікно входу Google у браузері та зберігає токен і профіль."""
        if not self.client_secret_path.exists():
            return (
                False,
                f"Не знайдено {self.client_secret_path}. Завантаж OAuth Desktop JSON із Google Cloud.",
            )

        try:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(self.client_secret_path),
                SCOPES,
            )
            creds = flow.run_local_server(
                port=0,
                prompt="consent select_account",
                success_message="Вхід успішний! Можеш закрити цю вкладку та повернутися до Dictionary App.",
            )

            granted = set(creds.scopes or [])
            if YOUTUBE_SCOPE not in granted:
                return False, "Постав галочку доступу до YouTube у вікні входу"

            self.creds = creds
            self.profile = self._fetch_user_profile()
            self._save_session()
            name = self.profile.get("name") or self.profile.get("email") or "Google"
            return True, f"Увійшли як {name}"
        except Exception as ex:
            return False, f"Помилка входу: {ex}"

    def sign_out(self):
        """Видаляє локально збережену сесію Google."""
        self.creds = None
        self.profile = {}
        if self.auth_storage_path.exists():
            try:
                self.auth_storage_path.unlink()
            except OSError:
                pass

    def _fetch_user_profile(self) -> dict:
        creds = self.get_valid_credentials()
        if not creds:
            return {}
        try:
            resp = requests.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {creds.token}"},
                timeout=10,
            )
            if resp.ok:
                data = resp.json()
                return {
                    "sub": data.get("sub"),
                    "name": data.get("name", ""),
                    "email": data.get("email", ""),
                    "picture": data.get("picture", ""),
                }
        except Exception:
            pass
        return {}

    @staticmethod
    def _parse_iso_duration_seconds(duration_iso: str) -> int:
        """Перетворює тривалість формату ISO 8601 (напр. PT3M42S) у секунди."""
        match = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", duration_iso or "")
        if not match:
            return 0
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)
        return hours * 3600 + minutes * 60 + seconds

    def get_liked_music_tracks(self, limit: int = 40) -> tuple[list[dict], str | None]:
        """Отримує лише вподобану музику (categoryId == '10', без Shorts) через YouTube Data API v3."""
        creds = self.get_valid_credentials()
        if not creds:
            return [], "Потрібен вхід у Google-акаунт"

        try:
            youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
            tracks: list[dict] = []
            page_token: str | None = None

            # Переглядаємо до 3 сторінок по 50 вподобаних відео, щоб набрати достатньо музики
            for _ in range(3):
                request = youtube.videos().list(
                    part="snippet,contentDetails",
                    myRating="like",
                    maxResults=50,
                    pageToken=page_token,
                )
                response = request.execute()

                for item in response.get("items", []):
                    video_id = item.get("id")
                    snippet = item.get("snippet") or {}
                    details = item.get("contentDetails") or {}
                    if not video_id:
                        continue

                    # 1. Категорія "10" у YouTube — це офіційно Music
                    if snippet.get("categoryId") != "10":
                        continue

                    # 2. Відсіюємо Shorts (коротші за 65 сек або з тегом #shorts)
                    title = snippet.get("title", "Без назви")
                    description = snippet.get("description", "")
                    duration_sec = self._parse_iso_duration_seconds(details.get("duration", ""))
                    if "#shorts" in title.lower() or "#shorts" in description.lower():
                        continue
                    if 0 < duration_sec < 65:
                        continue

                    thumbs = snippet.get("thumbnails") or {}
                    thumb_url = (
                        (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url")
                    )

                    artist = snippet.get("channelTitle", "YouTube Music")
                    # Прибираємо службовий суфікс "- Topic" у автогенерованих музичних каналів YouTube
                    if artist.endswith(" - Topic"):
                        artist = artist[:-8]

                    tracks.append({
                        "videoId": video_id,
                        "title": title,
                        "artist": artist,
                        "thumbnail": thumb_url,
                    })

                    if len(tracks) >= limit:
                        break

                page_token = response.get("nextPageToken")
                if len(tracks) >= limit or not page_token:
                    break

            if not tracks:
                return [], "Серед вподобаних не знайдено музичних треків"
            return tracks, None

        except HttpError as ex:
            status = getattr(ex.resp, "status", "")
            raw_text = str(ex)
            print(f"[YOUTUBE API ERROR] status={status}: {raw_text}")
            if "accessNotConfigured" in raw_text or "has not been used in project" in raw_text:
                return [], "Увімкни YouTube Data API v3 у Google Cloud!"
            if "insufficientPermissions" in raw_text or status == 403:
                return [], "Немає дозволу YouTube — перелогінься з галочкою"
            if status == 401:
                return [], "Сесія застаріла — вийди й увійди в Google знову"
            return [], f"Помилка YouTube ({status})"
        except Exception as ex:
            print(f"[YOUTUBE API ERROR] {ex}")
            return [], str(ex)[:55]