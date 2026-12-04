from __future__ import annotations

import requests


WEATHER_CODES: dict[int, tuple[str, str]] = {
    0: ("Ясно", "☀️"),
    1: ("Переважно ясно", "🌤️"),
    2: ("Мінлива хмарність", "⛅"),
    3: ("Похмуро", "☁️"),
    45: ("Туман", "🌫️"),
    48: ("Паморозь / туман", "🌫️"),
    51: ("Легка мряка", "🌦️"),
    53: ("Помірна мряка", "🌦️"),
    55: ("Густа мряка", "🌧️"),
    61: ("Невеликий дощ", "🌧️"),
    63: ("Помірний дощ", "🌧️"),
    65: ("Сильний дощ", "⛈️"),
    71: ("Невеликий сніг", "🌨️"),
    73: ("Помірний сніг", "❄️"),
    75: ("Сильний сніг", "❄️"),
    77: ("Снігова крупа", "🌨️"),
    80: ("Короткочасні зливи", "🌦️"),
    81: ("Помірні зливи", "🌧️"),
    82: ("Сильні зливи", "⛈️"),
    85: ("Снігові заряди", "🌨️"),
    86: ("Сильні снігові заряди", "❄️"),
    95: ("Гроза", "⛈️"),
    96: ("Гроза з градом", "⛈️"),
    99: ("Сильна гроза з градом", "⛈️"),
}


class WeatherService:
    def __init__(self, timeout: float = 8.0):
        self.timeout = timeout

    def detect_local_location(self) -> dict:
        """Визначає поточне місто та координати з резервним варіантом."""
        # 1. Спроба через ip-api.com
        try:
            resp = requests.get(
                "http://ip-api.com/json/",
                params={"fields": "status,city,regionName,country,lat,lon", "lang": "uk"},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("status") == "success" and data.get("lat") is not None:
                parts = [data.get("city"), data.get("regionName"), data.get("country")]
                label = ", ".join([p for p in parts if p]) or "Локальна позиція"
                return {
                    "name": label,
                    "lat": float(data["lat"]),
                    "lon": float(data["lon"]),
                }
        except Exception:
            pass

        # 2. Резервна спроба через ipwho.is
        try:
            resp = requests.get("https://ipwho.is/", timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            if data.get("success") and data.get("latitude") is not None:
                parts = [data.get("city"), data.get("region"), data.get("country")]
                label = ", ".join([p for p in parts if p]) or "Локальна позиція"
                return {
                    "name": label,
                    "lat": float(data["latitude"]),
                    "lon": float(data["longitude"]),
                }
        except Exception:
            pass

        # 3. Запасні координати за замовчуванням
        return {
            "name": "Буськ, Львівська область, Україна",
            "lat": 49.967,
            "lon": 24.617,
        }

    def suggest_cities(self, query: str, limit: int = 5) -> list[dict]:
        """Повертає список підказок міст за введеним текстом."""
        clean_query = query.strip()
        if len(clean_query) < 2:
            return []

        for lang in ("uk", "en"):
            try:
                resp = requests.get(
                    "https://geocoding-api.open-meteo.com/v1/search",
                    params={
                        "name": clean_query,
                        "count": limit,
                        "language": lang,
                        "format": "json",
                    },
                    timeout=self.timeout,
                )
                resp.raise_for_status()
                results = resp.json().get("results") or []
                if results:
                    suggestions = []
                    for item in results:
                        parts = [
                            item.get("name"),
                            item.get("admin1"),
                            item.get("country"),
                        ]
                        label = ", ".join([p for p in parts if p]) or clean_query
                        suggestions.append(
                            {
                                "name": label,
                                "short_name": item.get("name") or clean_query,
                                "lat": float(item["latitude"]),
                                "lon": float(item["longitude"]),
                            }
                        )
                    return suggestions
            except Exception:
                continue

        return []

    def geocode_city(self, city_query: str) -> dict | None:
        """Знаходить координати першого підхожого міста."""
        suggestions = self.suggest_cities(city_query, limit=1)
        return suggestions[0] if suggestions else None

    def get_weather(self, lat: float, lon: float, location_name: str) -> dict:
        """Отримує поточну погоду, детальний погодинний прогноз та прогноз на 7 днів."""
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": (
                    "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "weather_code,wind_speed_10m"
                ),
                "hourly": "temperature_2m,weather_code,precipitation_probability",
                "daily": (
                    "weather_code,temperature_2m_max,temperature_2m_min,"
                    "precipitation_sum,wind_speed_10m_max"
                ),
                "timezone": "auto",
                "forecast_days": 7,
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        payload = resp.json()

        current = payload.get("current", {})
        code = int(current.get("weather_code", 0))
        condition_text, emoji = WEATHER_CODES.get(code, ("Невідомо", "🌡️"))

        # Погодинні дані (беремо найближчі 24 години щогодини)
        hourly_data = payload.get("hourly", {})
        h_times = hourly_data.get("time", [])
        h_temps = hourly_data.get("temperature_2m", [])
        h_codes = hourly_data.get("weather_code", [])
        h_pop = hourly_data.get("precipitation_probability", [])

        hourly_slots = []
        for idx, (t_str, temp_val, c_val) in enumerate(zip(h_times, h_temps, h_codes)):
            hh_mm = t_str.split("T")[-1][:5] if "T" in t_str else t_str
            h_cond, h_emoji = WEATHER_CODES.get(int(c_val or 0), ("Невідомо", "🌡️"))
            pop_val = h_pop[idx] if idx < len(h_pop) and h_pop[idx] is not None else 0
            hourly_slots.append(
                {
                    "time": hh_mm,
                    "temp": round(float(temp_val)),
                    "emoji": h_emoji,
                    "condition": h_cond,
                    "pop": int(pop_val),
                }
            )

        # Прогноз на 7 днів
        daily_data = payload.get("daily", {})
        d_dates = daily_data.get("time", [])
        d_codes = daily_data.get("weather_code", [])
        d_max = daily_data.get("temperature_2m_max", [])
        d_min = daily_data.get("temperature_2m_min", [])
        d_precip = daily_data.get("precipitation_sum", [])
        d_wind = daily_data.get("wind_speed_10m_max", [])

        daily_slots = []
        for d_str, c_val, t_max, t_min, p_sum, w_max in zip(
            d_dates, d_codes, d_max, d_min, d_precip, d_wind
        ):
            d_cond, d_emoji = WEATHER_CODES.get(int(c_val or 0), ("Невідомо", "🌡️"))
            # Формат дати DD.MM
            parts = d_str.split("-")
            short_date = f"{parts[2]}.{parts[1]}" if len(parts) == 3 else d_str
            daily_slots.append(
                {
                    "date": short_date,
                    "emoji": d_emoji,
                    "condition": d_cond,
                    "temp_max": round(float(t_max)),
                    "temp_min": round(float(t_min)),
                    "precip": round(float(p_sum or 0), 1),
                    "wind": round(float(w_max or 0)),
                }
            )

        return {
            "location": location_name,
            "emoji": emoji,
            "condition": condition_text,
            "temp": round(float(current.get("temperature_2m", 0))),
            "feels_like": round(float(current.get("apparent_temperature", 0))),
            "humidity": round(float(current.get("relative_humidity_2m", 0))),
            "wind": round(float(current.get("wind_speed_10m", 0))),
            "hourly": hourly_slots[:24],
            "daily": daily_slots[:7],
        }