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

    def _ensure_storage(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_notes([])

    def load_notes(self) -> list[dict]:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            self.save_notes([])
            return []

    def save_notes(self, notes: list[dict]):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(notes, f, ensure_ascii=False, indent=4)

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

        # Варіант 1: у буфері саме зображення (наприклад, скріншот Win+Shift+S)
        if isinstance(clip_data, Image.Image):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            dest = self.media_dir / f"clip_{timestamp}.png"
            clip_data.save(dest, "PNG")
            return str(dest)

        # Варіант 2: у буфері скопійований файл картинки з провідника
        if isinstance(clip_data, list):
            for item in clip_data:
                p = Path(item)
                if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"} and p.exists():
                    return self.copy_image_file(str(p))

        return None