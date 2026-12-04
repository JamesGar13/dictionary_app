from __future__ import annotations

import asyncio
import flet as ft
from .service import WeatherService


class WeatherView(ft.Container):
    def __init__(self, width: int = 880, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=14,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.service = WeatherService()
        self._initialized = False
        self._suggest_task: asyncio.Task | None = None

        self.local_weather: dict | None = None
        self.city_weather: dict | None = None
        self.local_mode: str = "hourly"   # "hourly" | "every3h" | "weekly"
        self.city_mode: str = "hourly"    # "hourly" | "every3h" | "weekly"

        self.city_input = ft.TextField(
            hint_text="Введи місто (напр. Київ, Львів, Буськ, Варшава)...",
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=10),
            expand=True,
            height=42,
            content_padding=ft.Padding(left=12, top=6, right=12, bottom=6),
            on_change=self._on_city_input_change,
            on_submit=self._on_search_city,
        )

        self.search_btn = ft.Button(
            content="Показати",
            height=42,
            on_click=self._on_search_city,
            style=ft.ButtonStyle(
                bgcolor="#8088FF",
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
        )

        self.suggestions_bar = ft.Row(
            visible=False,
            spacing=6,
            wrap=True,
        )

        self.refresh_local_btn = ft.IconButton(
            icon=ft.Icons.REFRESH_ROUNDED,
            tooltip="Оновити локальну погоду",
            on_click=lambda _: self._trigger_load_local(),
        )

        # Кнопки режимів перегляду для локальної картки
        self.local_mode_buttons = self._create_mode_row(target="local")
        self.local_body = ft.Column(
            spacing=8,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Text("Завантаження локальної погоди...", size=13, color=ft.Colors.BLACK_54)
            ],
        )

        # Кнопки режимів перегляду для картки обраного міста
        self.city_mode_buttons = self._create_mode_row(target="city")
        self.city_body = ft.Column(
            spacing=8,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Text(
                    "Введи назву міста вище або обери підказку, щоб переглянути погоду.",
                    size=13,
                    color=ft.Colors.BLACK_54,
                )
            ],
        )

        local_card = ft.Container(
            expand=True,
            padding=14,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Icon(ft.Icons.MY_LOCATION_ROUNDED, color="#8088FF", size=20),
                                    ft.Text(
                                        "Локальна погода",
                                        size=16,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.BLACK_87,
                                    ),
                                ],
                            ),
                            self.refresh_local_btn,
                        ],
                    ),
                    self.local_mode_buttons,
                    ft.Divider(height=2, color=ft.Colors.BLACK_26),
                    self.local_body,
                ],
            ),
        )

        city_card = ft.Container(
            expand=True,
            padding=14,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        spacing=6,
                        controls=[
                            ft.Icon(ft.Icons.LOCATION_CITY_ROUNDED, color="#5B63D3", size=20),
                            ft.Text(
                                "Погода в обраному місті",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.BLACK_87,
                            ),
                        ],
                    ),
                    self.city_mode_buttons,
                    ft.Divider(height=2, color=ft.Colors.BLACK_26),
                    self.city_body,
                ],
            ),
        )

        self.content = ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Погода", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.BLACK_87),
                        self.city_input,
                        self.search_btn,
                    ],
                ),
                self.suggestions_bar,
                ft.Row(
                    spacing=12,
                    expand=True,
                    controls=[local_card, city_card],
                ),
            ],
        )

    def did_mount(self):
        """Автоматично підтягує локальну погоду після додавання віджета на сторінку."""
        self.ensure_loaded()

    def _create_mode_row(self, target: str) -> ft.Row:
        modes = [
            ("hourly", "Щогодини"),
            ("every3h", "Кожні 3 год"),
            ("weekly", "7 днів"),
        ]
        buttons = []
        for mode_key, label in modes:
            buttons.append(
                ft.TextButton(
                    content=label,
                    on_click=lambda _, t=target, m=mode_key: self._set_mode(t, m),
                    style=ft.ButtonStyle(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                    ),
                )
            )
        return ft.Row(spacing=4, controls=buttons)

    def _refresh_mode_styles(self):
        mode_map = {
            ("local", self.local_mode): self.local_mode_buttons,
            ("city", self.city_mode): self.city_mode_buttons,
        }
        keys = ["hourly", "every3h", "weekly"]
        for (_, active_mode), row in mode_map.items():
            for btn, key in zip(row.controls, keys):
                is_active = key == active_mode
                btn.style = ft.ButtonStyle(
                    bgcolor="#8088FF" if is_active else "#EEF2FF",
                    color=ft.Colors.WHITE if is_active else ft.Colors.BLACK_87,
                    shape=ft.RoundedRectangleBorder(radius=8),
                    padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                )

    def _set_mode(self, target: str, mode: str):
        if target == "local":
            self.local_mode = mode
            if self.local_weather:
                self.local_body.controls = self._build_weather_controls(self.local_weather, mode)
        else:
            self.city_mode = mode
            if self.city_weather:
                self.city_body.controls = self._build_weather_controls(self.city_weather, mode)

        self._refresh_mode_styles()
        self._safe_update()

    def _safe_update(self):
        if self.page is not None:
            self.update()

    def ensure_loaded(self):
        """Завантажує локальну погоду один раз при першій появі на сторінці."""
        if not self._initialized and self.page is not None:
            self._initialized = True
            self._trigger_load_local()

    def _trigger_load_local(self):
        if self.page is not None:
            self.page.run_task(self._load_local_weather)

    async def _load_local_weather(self):
        self.local_body.controls = [
            ft.Row(
                spacing=8,
                controls=[
                    ft.ProgressRing(width=18, height=18, stroke_width=2, color="#8088FF"),
                    ft.Text("Визначаємо локацію та погоду...", size=13, color=ft.Colors.BLACK_54),
                ],
            )
        ]
        self._refresh_mode_styles()
        self._safe_update()

        try:
            loc = await asyncio.to_thread(self.service.detect_local_location)
            weather = await asyncio.to_thread(
                self.service.get_weather, loc["lat"], loc["lon"], loc["name"]
            )
            self.local_weather = weather
            self.local_body.controls = self._build_weather_controls(weather, self.local_mode)
        except Exception as ex:
            self.local_body.controls = [
                ft.Text(f"Не вдалося завантажити погоду: {ex}", size=13, color=ft.Colors.RED_600)
            ]

        self._safe_update()

    def _on_city_input_change(self, e):
        query = (e.control.value or "").strip()
        if self._suggest_task and not self._suggest_task.done():
            self._suggest_task.cancel()

        if len(query) < 2:
            self.suggestions_bar.visible = False
            self.suggestions_bar.controls = []
            self._safe_update()
            return

        if self.page is not None:
            self._suggest_task = self.page.run_task(self._fetch_suggestions, query)

    async def _fetch_suggestions(self, query: str):
        try:
            await asyncio.sleep(0.35)
            suggestions = await asyncio.to_thread(self.service.suggest_cities, query, 5)
            if (self.city_input.value or "").strip() != query:
                return

            if not suggestions:
                self.suggestions_bar.visible = False
                self.suggestions_bar.controls = []
                self._safe_update()
                return

            chips = []
            for item in suggestions:
                chips.append(
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                        bgcolor=ft.Colors.WHITE,
                        border_radius=8,
                        ink=True,
                        on_click=lambda _, s=item: self._select_suggestion(s),
                        content=ft.Row(
                            spacing=4,
                            tight=True,
                            controls=[
                                ft.Icon(ft.Icons.PLACE_ROUNDED, size=14, color="#8088FF"),
                                ft.Text(
                                    item["name"],
                                    size=11,
                                    weight=ft.FontWeight.W_500,
                                    color=ft.Colors.BLACK_87,
                                ),
                            ],
                        ),
                    )
                )

            self.suggestions_bar.controls = chips
            self.suggestions_bar.visible = True
            self._safe_update()
        except asyncio.CancelledError:
            pass

    def _select_suggestion(self, suggestion: dict):
        self.city_input.value = suggestion["short_name"]
        self.suggestions_bar.visible = False
        self.suggestions_bar.controls = []
        self._safe_update()
        if self.page is not None:
            self.page.run_task(
                self._load_weather_for_coords,
                suggestion["lat"],
                suggestion["lon"],
                suggestion["name"],
            )

    def _on_search_city(self, _=None):
        query = (self.city_input.value or "").strip()
        if not query:
            return
        self.suggestions_bar.visible = False
        self.suggestions_bar.controls = []
        if self.page is not None:
            self.page.run_task(self._load_city_weather, query)

    async def _load_city_weather(self, query: str):
        self.city_body.controls = [
            ft.Row(
                spacing=8,
                controls=[
                    ft.ProgressRing(width=18, height=18, stroke_width=2, color="#8088FF"),
                    ft.Text(f"Шукаємо погоду для «{query}»...", size=13, color=ft.Colors.BLACK_54),
                ],
            )
        ]
        self._safe_update()

        try:
            loc = await asyncio.to_thread(self.service.geocode_city, query)
            if not loc:
                self.city_body.controls = [
                    ft.Text(
                        f"Місто «{query}» не знайдено. Перевір назву або обери підказку.",
                        size=13,
                        color=ft.Colors.RED_600,
                    )
                ]
                self._safe_update()
                return

            await self._load_weather_for_coords(loc["lat"], loc["lon"], loc["name"])
        except Exception as ex:
            self.city_body.controls = [
                ft.Text(f"Помилка отримання погоди: {ex}", size=13, color=ft.Colors.RED_600)
            ]
            self._safe_update()

    async def _load_weather_for_coords(self, lat: float, lon: float, location_name: str):
        self.city_body.controls = [
            ft.Row(
                spacing=8,
                controls=[
                    ft.ProgressRing(width=18, height=18, stroke_width=2, color="#8088FF"),
                    ft.Text(f"Завантаження погоди для {location_name}...", size=13, color=ft.Colors.BLACK_54),
                ],
            )
        ]
        self._safe_update()

        try:
            weather = await asyncio.to_thread(
                self.service.get_weather, lat, lon, location_name
            )
            self.city_weather = weather
            self.city_body.controls = self._build_weather_controls(weather, self.city_mode)
        except Exception as ex:
            self.city_body.controls = [
                ft.Text(f"Помилка отримання погоди: {ex}", size=13, color=ft.Colors.RED_600)
            ]

        self._safe_update()

    def _build_weather_controls(self, w: dict, mode: str) -> list[ft.Control]:
        header_block = [
            ft.Text(w["location"], size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.BLACK_87),
            ft.Row(
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(w["emoji"], size=40),
                    ft.Column(
                        spacing=1,
                        controls=[
                            ft.Text(
                                f"{w['temp']:+d}°C",
                                size=30,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.BLACK_87,
                            ),
                            ft.Text(w["condition"], size=13, color=ft.Colors.BLACK_54),
                        ],
                    ),
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text(f"Відчувається: {w['feels_like']:+d}°C", size=12),
                            ft.Text(f"Вологість: {w['humidity']}%", size=12),
                            ft.Text(f"Вітер: {w['wind']} км/год", size=12),
                        ],
                    ),
                ],
            ),
        ]

        if mode == "weekly":
            day_rows = [
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=10, vertical=7),
                    bgcolor="#F4F7FF",
                    border_radius=8,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(d["date"], size=12, weight=ft.FontWeight.BOLD, width=46),
                            ft.Text(d["emoji"], size=18),
                            ft.Text(
                                d["condition"],
                                size=11,
                                color=ft.Colors.BLACK_54,
                                expand=True,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(f"💨{d['wind']} км/г", size=11, color=ft.Colors.BLACK_54),
                            ft.Text(
                                f"{d['temp_min']:+d}° / {d['temp_max']:+d}°",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                    ),
                )
                for d in w.get("daily", [])
            ]
            return header_block + [
                ft.Text("Прогноз на 7 днів:", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLACK_54),
                *day_rows,
            ]

        slots = w.get("hourly", [])
        if mode == "every3h":
            slots = slots[::3]

        hour_rows = [
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                bgcolor="#F4F7FF",
                border_radius=8,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(s["time"], size=12, weight=ft.FontWeight.BOLD, width=46),
                        ft.Text(s["emoji"], size=16),
                        ft.Text(
                            s["condition"],
                            size=11,
                            color=ft.Colors.BLACK_54,
                            expand=True,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(f"💧{s['pop']}%", size=11, color="#2563EB"),
                        ft.Text(f"{s['temp']:+d}°C", size=12, weight=ft.FontWeight.BOLD),
                    ],
                ),
            )
            for s in slots
        ]

        label = "Погодинно (щогодини):" if mode == "hourly" else "Погодинно (кожні 3 години):"
        return header_block + [
            ft.Text(label, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLACK_54),
            *hour_rows,
        ]