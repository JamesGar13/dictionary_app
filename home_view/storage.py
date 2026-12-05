import json
from datetime import datetime
from pathlib import Path

DEFAULT_SHORTCUTS = [
    {"id": 1, "title": "Tasks", "target": "section:tasks", "color": "#FFB780"},
    {"id": 2, "title": "Notes", "target": "section:notes", "color": "#80C8FF"},
    {"id": 3, "title": "Timer", "target": "section:timer", "color": "#80FFB7"},
    {"id": 4, "title": "Canva", "target": "https://www.canva.com", "color": "#FF80C8"},
]


class HomeShortcutsStorage:
    def __init__(self, file_path: str = "data/home_shortcuts.json"):
        self.path = Path(file_path)
        self._ensure_file()

    def _ensure_file(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_shortcuts(DEFAULT_SHORTCUTS)

    def load_shortcuts(self) -> list[dict]:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else list(DEFAULT_SHORTCUTS)
        except (json.JSONDecodeError, OSError):
            return list(DEFAULT_SHORTCUTS)

    def save_shortcuts(self, items: list[dict]):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=4)

    def add_shortcut(self, title: str, target: str, color: str = "#8088FF"):
        items = self.load_shortcuts()
        items.append(
            {
                "id": int(datetime.now().timestamp() * 1000),
                "title": title,
                "target": target,
                "color": color,
            }
        )
        self.save_shortcuts(items)

    def delete_shortcut(self, item_id: int):
        items = [i for i in self.load_shortcuts() if i.get("id") != item_id]
        self.save_shortcuts(items)