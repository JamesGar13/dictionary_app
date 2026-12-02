import json
from datetime import datetime
from pathlib import Path


class CalendarStorage:
    def __init__(self, file_path: str = "data/calendar_events.json"):
        self.path = Path(file_path)
        self._ensure_file()

    def _ensure_file(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_data({})

    def load_data(self) -> dict[str, list[dict]]:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError):
            self.save_data({})
            return {}

    def save_data(self, data: dict[str, list[dict]]):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def get_events_for_date(self, date_str: str) -> list[dict]:
        data = self.load_data()
        events = data.get(date_str, [])
        return sorted(events, key=lambda item: item.get("time", "00:00"))

    def add_event(self, date_str: str, time_str: str, title: str):
        data = self.load_data()
        events = data.setdefault(date_str, [])
        events.append(
            {
                "id": int(datetime.now().timestamp() * 1000),
                "time": time_str,
                "title": title,
            }
        )
        # Сортуємо події дня за часом
        data[date_str] = sorted(events, key=lambda item: item.get("time", "00:00"))
        self.save_data(data)

    def delete_event(self, date_str: str, event_id: int):
        data = self.load_data()
        if date_str in data:
            data[date_str] = [e for e in data[date_str] if e.get("id") != event_id]
            if not data[date_str]:
                del data[date_str]
            self.save_data(data)