import json
from pathlib import Path

DEFAULT_DATA = {
    "desks": [
        {
            "name": "Основна дошка",
            "to_do": ["learn javascript"],
            "in_progress": ["learn python"],
            "review": ["learn css"],
            "completed": ["learn html"],
        }
    ]
}


class DeskStorage:
    def __init__(self, file_path: str = "data/tasks.json"):
        self.path = Path(file_path)
        self._ensure_file()

    def _ensure_file(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_data(DEFAULT_DATA)

    def load_data(self) -> dict:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict) or "desks" not in data or not data["desks"]:
                    self.save_data(DEFAULT_DATA)
                    return DEFAULT_DATA

                # Міграція: додаємо назву, якщо дошка створена за старим шаблоном
                updated = False
                for idx, desk in enumerate(data["desks"]):
                    if "name" not in desk:
                        desk["name"] = f"Дошка {idx + 1}"
                        updated = True
                if updated:
                    self.save_data(data)

                return data
        except (json.JSONDecodeError, OSError):
            self.save_data(DEFAULT_DATA)
            return DEFAULT_DATA

    def save_data(self, data: dict):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)