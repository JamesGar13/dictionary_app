import json
import uuid
from datetime import date, datetime
from pathlib import Path


class CalendarStorage:
    def __init__(self, file_path: str = "data/calendar_events.json", horizon_years: int = 10):
        self.path = Path(file_path)
        self.horizon_years = horizon_years
        self._ensure_file()

    def _ensure_file(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_data({})

    def load_data(self) -> dict[str, list[dict]]:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    self.save_data({})
                    return {}
                return self._normalize_data(data)
        except (json.JSONDecodeError, OSError):
            self.save_data({})
            return {}

    def _normalize_data(self, data: dict) -> dict[str, list[dict]]:
        normalized: dict[str, list[dict]] = {}
        for date_str, events in data.items():
            if not isinstance(events, list):
                continue
            clean_events = []
            for idx, ev in enumerate(events):
                if not isinstance(ev, dict):
                    continue
                item = dict(ev)
                item.setdefault("id", int(datetime.now().timestamp() * 1000) + idx)
                item.setdefault("time", "00:00")
                item.setdefault("title", "")
                item.setdefault("all_day", False)
                item.setdefault("repeat_yearly", False)
                if item["repeat_yearly"] and not item.get("series_id"):
                    item["series_id"] = f"{date_str[5:]}|{item['title']}|{item['time']}|{item['all_day']}"
                clean_events.append(item)
            normalized[date_str] = clean_events
        return normalized

    def save_data(self, data: dict[str, list[dict]]):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    @staticmethod
    def _shift_year_safe(year: int, month: int, day: int) -> date | None:
        """Повертає дату в іншому році; для 29 лютого у невисокосні роки повертає None."""
        try:
            return date(year, month, day)
        except ValueError:
            return None

    def get_events_for_date(self, date_str: str) -> list[dict]:
        data = self.load_data()
        events = list(data.get(date_str, []))
        return sorted(
            events,
            key=lambda item: (
                0 if item.get("all_day") else 1,
                item.get("time", "00:00"),
            ),
        )

    def add_event(
        self,
        date_str: str,
        time_str: str,
        title: str,
        all_day: bool = False,
        repeat_yearly: bool = False,
    ):
        data = self.load_data()
        base_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        base_id = int(datetime.now().timestamp() * 1000)
        series_id = uuid.uuid4().hex if repeat_yearly else None
        effective_time = "00:00" if all_day else time_str

        target_dates = [base_date]
        if repeat_yearly:
            for offset in range(1, self.horizon_years + 1):
                shifted = self._shift_year_safe(
                    base_date.year + offset, base_date.month, base_date.day
                )
                if shifted is not None:
                    target_dates.append(shifted)

        for idx, d in enumerate(target_dates):
            key = d.strftime("%Y-%m-%d")
            bucket = data.setdefault(key, [])
            bucket.append(
                {
                    "id": base_id + idx,
                    "time": effective_time,
                    "title": title,
                    "all_day": bool(all_day),
                    "repeat_yearly": bool(repeat_yearly),
                    "series_id": series_id,
                }
            )
            data[key] = sorted(
                bucket,
                key=lambda item: (
                    0 if item.get("all_day") else 1,
                    item.get("time", "00:00"),
                ),
            )

        self.save_data(data)

    def delete_event(self, date_str: str, event_id: int, delete_all_years: bool = False):
        data = self.load_data()
        day_events = data.get(date_str, [])
        target = next((e for e in day_events if e.get("id") == event_id), None)
        if target is None:
            return

        series_id = target.get("series_id")
        if delete_all_years and target.get("repeat_yearly") and series_id:
            keys_to_delete = []
            for key, bucket in data.items():
                filtered = [e for e in bucket if e.get("series_id") != series_id]
                if filtered:
                    data[key] = filtered
                else:
                    keys_to_delete.append(key)
            for key in keys_to_delete:
                del data[key]
        else:
            filtered = [e for e in day_events if e.get("id") != event_id]
            if filtered:
                data[date_str] = filtered
            else:
                data.pop(date_str, None)

        self.save_data(data)