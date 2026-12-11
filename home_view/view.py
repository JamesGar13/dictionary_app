from __future__ import annotations

import asyncio
import calendar
from datetime import date, datetime
from pathlib import Path
import random
import webbrowser
import flet as ft
import requests

from calendar_view.storage import CalendarStorage
from weather_view.service import WeatherService
from .storage import HomeShortcutsStorage

MONTHS_SHORT_UA = [
    "", "Січень", "Лютий", "Березень", "Квітень", "Травень", "Червень",
    "Липень", "Серпень", "Вересень", "Жовтень", "Листопад", "Грудень",
]
WEEKDAYS_UA = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
ACCENT_COLORS = ["#8088FF", "#80C8FF", "#80FFB7", "#FF80C8", "#FFB780"]

FALLBACK_AFFIRMATIONS = [
    "✨ Я вірю у себе та свій щоденний прогрес!",
    "🚀 Кожен маленький крок наближає мене до великої мети.",
    "💡 У мене є всі ресурси, щоб впоратися з будь-якою задачею.",
    "🌿 Я зберігаю спокій, фокус і впевненість у власних силах.",
    "🔥 Мої ідеї варті того, щоб втілювати їх у життя вже сьогодні!",
]


class HomeView(ft.Container):
    def __init__(self, on_navigate=None, width: int = 880, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=15,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.on_navigate = on_navigate
        self.shortcuts_storage = HomeShortcutsStorage()
        self.calendar_storage = CalendarStorage()
        self.weather_service = WeatherService()
        self._weather_loaded = False
        self._cat_loaded = False
        self._clock_started = False
        self._current_affirmation: str | None = None
        self._seen_urls: set[str] = set()

        # Стан міні-календаря
        self.today = date.today()
        self.selected_date = self.today
        self.view_year = self.today.year
        self.view_month = self.today.month

        # 1. Блок погоди (верхній лівий)
        self.weather_content = ft.Column(
            spacing=4,
            controls=[
                ft.Text("Завантаження погоди...", size=13, color=ft.Colors.BLACK_54)
            ],
        )
        weather_card = ft.Container(
            height=175,
            padding=14,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Icon(ft.Icons.WB_SUNNY_ROUNDED, color="#FFB780", size=20),
                                    ft.Text("Погода зараз", size=15, weight=ft.FontWeight.BOLD),
                                ],
                            ),
                            ft.Row(
                                spacing=0,
                                controls=[
                                    ft.IconButton(
                                        icon=ft.Icons.REFRESH_ROUNDED,
                                        icon_size=18,
                                        tooltip="Оновити",
                                        on_click=lambda _: self._trigger_weather_load(),
                                    ),
                                    ft.TextButton(
                                        content="Детальніше →",
                                        on_click=lambda _: self._go_section("weather"),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    self.weather_content,
                ],
            ),
        )

        # 2. Блок афірмацій / випадкових смішних котиків з інтернету
        self.affirmation_slot = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
        )

        refresh_affirmation_btn = ft.Container(
            width=30,
            height=30,
            right=10,
            top=10,
            bgcolor=ft.Colors.WHITE,
            border_radius=15,
            border=ft.Border.all(1, ft.Colors.BLACK_26),
            alignment=ft.Alignment.CENTER,
            tooltip="Новий котик / афірмація",
            ink=True,
            on_click=self._shuffle_affirmation,
            content=ft.Icon(
                ft.Icons.REFRESH_ROUNDED,
                size=17,
                color="#8088FF",
            ),
        )

        affirmation_card = ft.Container(
            expand=True,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Stack(
                expand=True,
                controls=[
                    self.affirmation_slot,
                    refresh_affirmation_btn,
                ],
            ),
        )

        left_column = ft.Column(
            width=410,
            spacing=12,
            controls=[weather_card, affirmation_card],
        )

        # 3. Годинник + Міні-календар (правий блок)
        self.clock_label = ft.Text(
            datetime.now().strftime("%H:%M:%S"),
            size=24,
            weight=ft.FontWeight.BOLD,
            color="#8088FF",
        )
        self.clock_date_label = ft.Text(
            self._format_full_date_ua(self.today),
            size=12,
            color=ft.Colors.BLACK_54,
        )

        clock_header = ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            bgcolor="#F4F6FF",
            border_radius=10,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=6,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(ft.Icons.ACCESS_TIME_ROUNDED, size=20, color="#8088FF"),
                            self.clock_label,
                        ],
                    ),
                    self.clock_date_label,
                ],
            ),
        )

        self.cal_month_label = ft.Text("", size=16, weight=ft.FontWeight.BOLD)
        self.cal_grid = ft.Column(spacing=4, expand=True)
        self.cal_day_info = ft.Text(
            "",
            size=12,
            color=ft.Colors.BLACK_54,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

        calendar_card = ft.Container(
            expand=True,
            padding=14,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=6,
                controls=[
                    clock_header,
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.CHEVRON_LEFT_ROUNDED,
                                icon_size=20,
                                on_click=self._prev_month,
                            ),
                            self.cal_month_label,
                            ft.Row(
                                spacing=0,
                                controls=[
                                    ft.TextButton(content="Сьогодні", on_click=self._go_today),
                                    ft.IconButton(
                                        icon=ft.Icons.CHEVRON_RIGHT_ROUNDED,
                                        icon_size=20,
                                        on_click=self._next_month,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        controls=[
                            ft.Container(
                                width=38,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Text(
                                    d,
                                    size=12,
                                    weight=ft.FontWeight.BOLD,
                                    color="#FF5252" if idx >= 5 else ft.Colors.BLACK_54,
                                ),
                            )
                            for idx, d in enumerate(WEEKDAYS_UA)
                        ],
                    ),
                    self.cal_grid,
                    ft.Divider(height=2, color=ft.Colors.BLACK_26),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Container(expand=True, content=self.cal_day_info),
                            ft.TextButton(
                                content="Відкрити календар",
                                on_click=lambda _: self._go_section("calendar"),
                            ),
                        ],
                    ),
                ],
            ),
        )

        # 4. Нижній горизонтальний слайдер вкладок/ярликів
        self.shortcuts_row = ft.Row(
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        bottom_slider_card = ft.Container(
            height=115,
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=self.shortcuts_row,
        )

        self.content = ft.Column(
            spacing=12,
            controls=[
                ft.Row(
                    spacing=12,
                    expand=True,
                    controls=[left_column, calendar_card],
                ),
                bottom_slider_card,
            ],
        )

        self._set_local_fallback_affirmation(initial=True)
        self._render_mini_calendar()
        self._render_shortcuts()

    def did_mount(self):
        self._render_mini_calendar()
        self._update_clock_text()
        if self.page is not None and not self._clock_started:
            self._clock_started = True
            self.page.run_task(self._clock_loop)
        if not self._weather_loaded:
            self._weather_loaded = True
            self._trigger_weather_load()
        if not self._cat_loaded:
            self._cat_loaded = True
            self._shuffle_affirmation()

    def _safe_update(self):
        if self.page is not None:
            self.update()

    def _go_section(self, key: str):
        if self.on_navigate:
            self.on_navigate(key)

    # --- Годинник над календарем ---
    def _format_full_date_ua(self, d: date) -> str:
        weekday_name = WEEKDAYS_UA[d.weekday()]
        month_name = MONTHS_SHORT_UA[d.month]
        return f"{weekday_name}, {d.day} {month_name} {d.year}"

    def _update_clock_text(self):
        now = datetime.now()
        self.clock_label.value = now.strftime("%H:%M:%S")
        if now.date() != self.today:
            self.today = now.date()
            self.clock_date_label.value = self._format_full_date_ua(self.today)
            self._render_mini_calendar()

    async def _clock_loop(self):
        while self.page is not None:
            self._update_clock_text()
            if self.page is not None:
                try:
                    self.clock_label.update()
                    self.clock_date_label.update()
                except Exception:
                    pass
            await asyncio.sleep(1)

    # --- Випадкове фото funny cats з інтернету + локальний fallback ---
    def _fetch_funny_cat_url(self) -> str:
        """Отримує випадкове фото тваринок із кількох джерел без повторів."""
        def from_cataas(tag: str | None = None) -> str:
            nonce = random.randint(1, 10_000_000)
            base = f"https://cataas.com/cat/{tag}" if tag else "https://cataas.com/cat"
            resp = requests.get(f"{base}?json=true&_={nonce}", timeout=5)
            resp.raise_for_status()
            raw_url = resp.json().get("url")
            if not raw_url:
                raise ValueError("Empty Cataas URL")
            return f"https://cataas.com{raw_url}" if raw_url.startswith("/") else raw_url

        def from_thecatapi() -> str:
            resp = requests.get("https://api.thecatapi.com/v1/images/search", timeout=5)
            resp.raise_for_status()
            return resp.json()[0]["url"]

        def from_dog_ceo() -> str:
            resp = requests.get("https://dog.ceo/api/breeds/image/random", timeout=5)
            resp.raise_for_status()
            return resp.json()["message"]

        def from_randomfox() -> str:
            resp = requests.get("https://randomfox.ca/floof/", timeout=5)
            resp.raise_for_status()
            return resp.json()["image"]

        sources = [
            lambda: from_cataas("funny"),
            lambda: from_cataas("meme"),
            lambda: from_cataas("cute"),
            lambda: from_cataas("kitten"),
            lambda: from_cataas("sleepy"),
            lambda: from_cataas("orange"),
            lambda: from_cataas("box"),
            lambda: from_cataas(None),
            from_thecatapi,
            from_thecatapi,
            from_dog_ceo,
            from_dog_ceo,
            from_randomfox,
        ]

        last_url: str | None = None
        for _ in range(5):
            random.shuffle(sources)
            for fetch_fn in sources:
                try:
                    url = fetch_fn()
                    if not url:
                        continue
                    last_url = url
                    if url not in self._seen_urls:
                        self._seen_urls.add(url)
                        if len(self._seen_urls) > 40:
                            self._seen_urls.pop()
                        return url
                    break
                except Exception:
                    continue

        if last_url:
            return last_url

        raise RuntimeError("Не вдалося отримати фото з жодного джерела")

    def _get_local_affirmation_images(self) -> list[Path]:
        assets_dir = Path(__file__).resolve().parent.parent / "assets"
        aff_dir = assets_dir / "affirmations"
        allowed_ext = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

        images: list[Path] = []
        if aff_dir.exists() and aff_dir.is_dir():
            images.extend(
                sorted(
                    p for p in aff_dir.iterdir()
                    if p.is_file() and p.suffix.lower() in allowed_ext
                )
            )
        return images

    def _shuffle_affirmation(self, _=None):
        if self.page is not None:
            self.page.run_task(self._load_random_cat_async)
        else:
            self._set_local_fallback_affirmation(initial=True)

    async def _load_random_cat_async(self):
        self.affirmation_slot.content = ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.ProgressRing(width=24, height=24, stroke_width=2.5, color="#8088FF"),
                ft.Text("Шукаємо смішного котика...", size=12, color=ft.Colors.BLACK_54),
            ],
        )
        self._safe_update()

        try:
            cat_url = await asyncio.to_thread(self._fetch_funny_cat_url)
            self._current_affirmation = cat_url
            self.affirmation_slot.content = ft.Image(
                src=cat_url,
                fit=ft.BoxFit.COVER,
                width=410,
                height=260,
            )
            self._safe_update()
        except Exception:
            self._set_local_fallback_affirmation(initial=False)

    def _set_local_fallback_affirmation(self, initial: bool = False):
        images = self._get_local_affirmation_images()

        if images:
            candidates = [str(p) for p in images if str(p) != self._current_affirmation]
            chosen_path = random.choice(candidates or [str(p) for p in images])
            self._current_affirmation = chosen_path
            self.affirmation_slot.content = ft.Image(
                src=chosen_path,
                fit=ft.BoxFit.COVER,
                width=410,
                height=260,
            )
        else:
            candidates = [t for t in FALLBACK_AFFIRMATIONS if t != self._current_affirmation]
            chosen_text = random.choice(candidates or FALLBACK_AFFIRMATIONS)
            self._current_affirmation = chosen_text
            self.affirmation_slot.content = ft.Container(
                padding=16,
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_LEFT,
                    end=ft.Alignment.BOTTOM_RIGHT,
                    colors=["#8088FF", "#80C8FF", "#80FFB7"],
                ),
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    chosen_text,
                    size=17,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                ),
            )

        if not initial:
            self._safe_update()

    # --- Погода ---
    def _trigger_weather_load(self):
        if self.page is not None:
            self.page.run_task(self._load_weather)

    async def _load_weather(self):
        self.weather_content.controls = [
            ft.Row(
                spacing=8,
                controls=[
                    ft.ProgressRing(width=16, height=16, stroke_width=2, color="#8088FF"),
                    ft.Text("Оновлюємо погоду...", size=12, color=ft.Colors.BLACK_54),
                ],
            )
        ]
        self._safe_update()

        try:
            loc = await asyncio.to_thread(self.weather_service.detect_local_location)
            w = await asyncio.to_thread(
                self.weather_service.get_weather, loc["lat"], loc["lon"], loc["name"]
            )
            self.weather_content.controls = [
                ft.Text(w["location"], size=12, color=ft.Colors.BLACK_54),
                ft.Row(
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(w["emoji"], size=36),
                        ft.Text(f"{w['temp']:+d}°C", size=28, weight=ft.FontWeight.BOLD),
                        ft.Column(
                            spacing=1,
                            controls=[
                                ft.Text(w["condition"], size=13, weight=ft.FontWeight.W_500),
                                ft.Text(
                                    f"Відчувається: {w['feels_like']:+d}°C",
                                    size=11,
                                    color=ft.Colors.BLACK_54,
                                ),
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    spacing=16,
                    controls=[
                        ft.Text(f"💨 Вітер: {w['wind']} км/год", size=11, color=ft.Colors.BLACK_54),
                        ft.Text(f"💧 Вологість: {w['humidity']}%", size=11, color=ft.Colors.BLACK_54),
                    ],
                ),
            ]
        except Exception:
            self.weather_content.controls = [
                ft.Text("Не вдалося завантажити погоду", size=12, color=ft.Colors.RED_600)
            ]
        self._safe_update()

    # --- Міні-календар ---
    def _prev_month(self, _):
        if self.view_month == 1:
            self.view_month = 12
            self.view_year -= 1
        else:
            self.view_month -= 1
        self._render_mini_calendar()
        self._safe_update()

    def _next_month(self, _):
        if self.view_month == 12:
            self.view_month = 1
            self.view_year += 1
        else:
            self.view_month += 1
        self._render_mini_calendar()
        self._safe_update()

    def _go_today(self, _):
        self.today = date.today()
        self.selected_date = self.today
        self.view_year = self.today.year
        self.view_month = self.today.month
        self.clock_date_label.value = self._format_full_date_ua(self.today)
        self._render_mini_calendar()
        self._safe_update()

    def _select_day(self, day_num: int):
        self.selected_date = date(self.view_year, self.view_month, day_num)
        self._render_mini_calendar()
        self._safe_update()

    def _render_mini_calendar(self):
        self.cal_month_label.value = f"{MONTHS_SHORT_UA[self.view_month]} {self.view_year}"
        self.cal_grid.controls.clear()

        all_events = self.calendar_storage.load_data()
        month_matrix = calendar.monthcalendar(self.view_year, self.view_month)

        for week in month_matrix:
            row_cells = []
            for day_num in week:
                if day_num == 0:
                    row_cells.append(ft.Container(width=38, height=32))
                    continue

                d_obj = date(self.view_year, self.view_month, day_num)
                d_key = d_obj.strftime("%Y-%m-%d")
                has_events = bool(all_events.get(d_key))
                is_today = d_obj == self.today
                is_selected = d_obj == self.selected_date

                bg = "#8088FF" if is_selected else ("#E8F8F5" if has_events else ft.Colors.GREY_100)
                fg = ft.Colors.WHITE if is_selected else ft.Colors.BLACK_87
                border = ft.Border.all(2, "#80FFB7") if is_today else None

                cell = ft.Container(
                    width=38,
                    height=32,
                    bgcolor=bg,
                    border=border,
                    border_radius=8,
                    ink=True,
                    on_click=lambda _, d=day_num: self._select_day(d),
                    content=ft.Column(
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=1,
                        controls=[
                            ft.Text(
                                str(day_num),
                                size=12,
                                weight=ft.FontWeight.BOLD if (is_today or is_selected) else ft.FontWeight.W_500,
                                color=fg,
                            ),
                            ft.Container(
                                width=4,
                                height=4,
                                border_radius=2,
                                bgcolor=ft.Colors.WHITE if is_selected else "#FF80C8",
                                visible=has_events,
                            ),
                        ],
                    ),
                )
                row_cells.append(cell)

            self.cal_grid.controls.append(
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_AROUND, controls=row_cells)
            )

        sel_key = self.selected_date.strftime("%Y-%m-%d")
        day_events = all_events.get(sel_key, [])
        if day_events:
            first = day_events[0]
            more = f" (+{len(day_events) - 1})" if len(day_events) > 1 else ""
            self.cal_day_info.value = f"{sel_key}: {first['time']} {first['title']}{more}"
        else:
            self.cal_day_info.value = f"{sel_key}: подій немає"

    # --- Нижній горизонтальний слайдер ---
    def _open_shortcut(self, target: str):
        if target.startswith("section:"):
            section_key = target.split(":", 1)[1].strip()
            self._go_section(section_key)
        else:
            url = target if target.startswith(("http://", "https://")) else f"https://{target}"
            webbrowser.open(url)

    def _delete_shortcut(self, item_id: int):
        self.shortcuts_storage.delete_shortcut(item_id)
        self._render_shortcuts()
        self._safe_update()

    def _open_add_shortcut_dialog(self, _):
        if self.page is None:
            return

        title_field = ft.TextField(
            label="Назва ярлика",
            hint_text="Напр. Canva або Нотатки",
            autofocus=True,
        )
        target_field = ft.TextField(
            label="Посилання або розділ",
            hint_text="https://... або section:notes",
        )

        def close_dialog(_=None):
            dialog.open = False
            self.page.update()

        def save_item(_=None):
            title = (title_field.value or "").strip()
            target = (target_field.value or "").strip()
            if not title or not target:
                return
            color_idx = len(self.shortcuts_storage.load_shortcuts()) % len(ACCENT_COLORS)
            self.shortcuts_storage.add_shortcut(title, target, ACCENT_COLORS[color_idx])
            self._render_shortcuts()
            close_dialog()
            self._safe_update()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Новий ярлик у слайдер"),
            content=ft.Column(
                tight=True,
                width=340,
                spacing=10,
                controls=[
                    title_field,
                    target_field,
                    ft.Text(
                        "Для розділів додатку: section:tasks, section:notes, section:timer, section:calendar",
                        size=11,
                        color=ft.Colors.BLACK_54,
                    ),
                ],
            ),
            actions=[
                ft.TextButton(content="Скасувати", on_click=close_dialog),
                ft.Button(
                    content="Додати",
                    on_click=save_item,
                    style=ft.ButtonStyle(bgcolor="#80FFB7", color=ft.Colors.BLACK),
                ),
            ],
        )
        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()

    def _render_shortcuts(self):
        self.shortcuts_row.controls.clear()
        items = self.shortcuts_storage.load_shortcuts()

        for item in items:
            letter = (item.get("title") or "?")[0].upper()
            bg_circle = item.get("color", "#8088FF")

            card = ft.Container(
                width=96,
                padding=4,
                border_radius=10,
                ink=True,
                on_click=lambda _, t=item["target"]: self._open_shortcut(t),
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                    controls=[
                        ft.Stack(
                            width=54,
                            height=48,
                            controls=[
                                ft.Container(
                                    width=46,
                                    height=46,
                                    left=4,
                                    bgcolor=bg_circle,
                                    border_radius=23,
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Text(
                                        letter,
                                        size=18,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.WHITE,
                                    ),
                                ),
                                ft.Container(
                                    width=18,
                                    height=18,
                                    right=0,
                                    top=0,
                                    bgcolor=ft.Colors.WHITE,
                                    border_radius=9,
                                    alignment=ft.Alignment.CENTER,
                                    tooltip="Видалити ярлик",
                                    on_click=lambda _, iid=item["id"]: self._delete_shortcut(iid),
                                    content=ft.Icon(
                                        ft.Icons.CLOSE_ROUNDED,
                                        size=12,
                                        color=ft.Colors.RED_400,
                                    ),
                                ),
                            ],
                        ),
                        ft.Text(
                            item["title"],
                            size=11,
                            weight=ft.FontWeight.W_500,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                ),
            )
            self.shortcuts_row.controls.append(card)

        add_btn = ft.Container(
            width=96,
            padding=4,
            border_radius=10,
            ink=True,
            on_click=self._open_add_shortcut_dialog,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
                controls=[
                    ft.Container(
                        width=46,
                        height=46,
                        bgcolor="#EEF2FF",
                        border=ft.Border.all(1.5, "#8088FF"),
                        border_radius=23,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.ADD_ROUNDED, size=24, color="#8088FF"),
                    ),
                    ft.Text(
                        "Додати ярлик",
                        size=11,
                        weight=ft.FontWeight.W_500,
                        color="#8088FF",
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )
        self.shortcuts_row.controls.append(add_btn)