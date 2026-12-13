import json
import shutil
from datetime import datetime
from pathlib import Path
from PIL import ImageGrab, Image


class NotesStorage:
    def __init__(
        self,
        json_path: str = "data/notes.json",
        media_dir: str = "data/notes_media",
    ):
        self.path = Path(json_path)
        self.media_dir = Path(media_dir)
        self._ensure_storage()

    def _default_data(self) -> dict:
        return {
            "groups": [
                {
                    "id": 1,
                    "name": "Загальні",
                    "notes": [],
                }
            ]
        }

    def _ensure_storage(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_data(self._default_data())

    def load_data(self) -> dict:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)

            # Автоматична міграція зі старого формату (список нотаток -> група "Загальні")
            if isinstance(data, list):
                migrated = {
                    "groups": [
                        {
                            "id": 1,
                            "name": "Загальні",
                            "notes": data,
                        }
                    ]
                }
                self.save_data(migrated)
                return migrated

            if isinstance(data, dict) and isinstance(data.get("groups"), list) and data["groups"]:
                return data

            default = self._default_data()
            self.save_data(default)
            return default
        except (json.JSONDecodeError, OSError):
            default = self._default_data()
            self.save_data(default)
            return default

    def save_data(self, data: dict):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def copy_image_file(self, source_path: str) -> str:
        """Копіює вибране з провідника фото у папку проєкту."""
        src = Path(source_path)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        dest = self.media_dir / f"img_{timestamp}{src.suffix.lower()}"
        shutil.copy2(src, dest)
        return str(dest)

    def save_clipboard_image(self) -> str | None:
        """Перевіряє буфер обміну на наявність фото/скріншота і зберігає його."""
        try:
            clip_data = ImageGrab.grabclipboard()
        except Exception:
            return None

        if isinstance(clip_data, Image.Image):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            dest = self.media_dir / f"clip_{timestamp}.png"
            clip_data.save(dest, "PNG")
            return str(dest)

        if isinstance(clip_data, list):
            for item in clip_data:
                p = Path(item)
                if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"} and p.exists():
                    return self.copy_image_file(str(p))

        return None