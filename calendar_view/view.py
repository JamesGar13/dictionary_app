import calendar
from datetime import date
import flet as ft
from .storage import CalendarStorage

LOCALE_TEXTS = {
    "ua": {
        "months": [
            "",
            "Січень",
            "Лютий",
            "Березень",
            "Квітень",
            "Травень",
            "Червень",
            "Липень",
            "Серпень",
            "Вересень",
            "Жовтень",
            "Листопад",
            "Грудень",
        ],
        "months_genitive": [
            "",
            "січня",
            "лютого",
            "березня",
            "квітня",
            "травня",
            "червня",
            "липня",
            "серпня",
            "вересня",
            "жовтня",
            "листопада",
            "грудня",
        ],
        "weekdays": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"],
        "today": "Сьогодні",
        "prev_month": "Попередній місяць",
        "next_month": "Наступний місяць",
        "hour_label": "Год",
        "minute_label": "Хв",
        "all_day": "На весь день",
        "repeat_yearly": "Щороку",
        "all_day_badge": "Весь день",
        "yearly_badge": "Щороку",
        "title_hint": "Назва події...",
        "add_event": "Додати подію",
        "no_events": "На цю дату подій немає.\nДодай подію з часом або на весь день.",
        "delete_tooltip": "Видалити подію",
        "del_dialog_title": "Видалити повторювану подію?",
        "del_dialog_text": "Ця подія повторюється щороку. Видалити її лише за цей рік чи з усіх років?",
        "del_only_year": "Лише цей рік",
        "del_all_years": "З усіх років",
        "cancel": "Скасувати",
        "err_no_title": "Введи назву події",
        "err_non_digits": "Час має складатися з цифр (напр. 14 : 30)",
        "err_bad_time": "Некоректний час (години 0–23, хвилини 0–59)",
        "lang_btn": "EN",
        "lang_tooltip": "Змінити мову на English",
    },
    "en": {
        "months": [
            "",
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ],
        "months_genitive": [
            "",
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ],
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "today": "Today",
        "prev_month": "Previous month",
        "next_month": "Next month",
        "hour_label": "Hr",
        "minute_label": "Min",
        "all_day": "All day",
        "repeat_yearly": "Repeat yearly",
        "all_day_badge": "All day",
        "yearly_badge": "Yearly",
        "title_hint": "Event title...",
        "add_event": "Add event",
        "no_events": "No events on this date.\nAdd a timed or all-day event above.",
        "delete_tooltip": "Delete event",
        "del_dialog_title": "Delete recurring event?",
        "del_dialog_text": "This event repeats yearly. Delete it only for this year or from all years?",
        "del_only_year": "This year only",
        "del_all_years": "All years",
        "cancel": "Cancel",
        "err_no_title": "Enter an event title",
        "err_non_digits": "Time must contain digits only (e.g. 14 : 30)",
        "err_bad_time": "Invalid time (hours 0–23, minutes 0–59)",
        "lang_btn": "UA",
        "lang_tooltip": "Switch language to Ukrainian",
    },
}


class CalendarView(ft.Container):
    def __init__(self, width: int = 880, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=15,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.storage = CalendarStorage()
        self.today = date.today()
        self.selected_date = self.today
        self.view_year = self.today.year
        self.view_month = self.today.month
        self.lang = "ua"

        t = self._t()

        self.month_label = ft.Text(
            "",
            size=20,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLACK_87,
        )
        self.today_btn = ft.TextButton(content=t["today"], on_click=self._go_today)
        self.prev_month_btn = ft.IconButton(
            icon=ft.Icons.CHEVRON_LEFT_ROUNDED,
            tooltip=t["prev_month"],
            on_click=self._prev_month,
        )
        self.next_month_btn = ft.IconButton(
            icon=ft.Icons.CHEVRON_RIGHT_ROUNDED,
            tooltip=t["next_month"],
            on_click=self._next_month,
        )
        self.lang_btn = ft.OutlinedButton(
            content=t["lang_btn"],
            tooltip=t["lang_tooltip"],
            height=34,
            on_click=self._toggle_language,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=8),
                side=ft.BorderSide(1, "#8088FF"),
                color="#8088FF",
                padding=ft.Padding.symmetric(horizontal=10, vertical=0),
            ),
        )

        self.weekdays_row = ft.Row(alignment=ft.MainAxisAlignment.SPACE_AROUND)
        self.calendar_grid = ft.Column(spacing=6, expand=True)

        self.selected_date_label = ft.Text(
            "",
            size=18,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLACK_87,
        )

        self.hour_input = ft.TextField(
            hint_text="14",
            label=t["hour_label"],
            width=74,
            max_length=2,
            text_align=ft.TextAlign.CENTER,
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=8),
            content_padding=ft.Padding(left=6, top=4, right=6, bottom=4),
        )
        self.minute_input = ft.TextField(
            hint_text="30",
            label=t["minute_label"],
            width=74,
            max_length=2,
            text_align=ft.TextAlign.CENTER,
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=8),
            content_padding=ft.Padding(left=6, top=4, right=6, bottom=4),
        )
        self.colon_text = ft.Text(":", size=18, weight=ft.FontWeight.BOLD)

        self.all_day_checkbox = ft.Checkbox(
            label=t["all_day"],
            value=False,
            on_change=self._on_all_day_change,
        )
        self.repeat_yearly_checkbox = ft.Checkbox(
            label=t["repeat_yearly"],
            value=False,
        )

        self.event_title_input = ft.TextField(
            hint_text=t["title_hint"],
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=8),
            on_submit=self._add_event,
        )

        self.add_event_btn = ft.Button(
            content=t["add_event"],
            width=float("inf"),
            height=40,
            on_click=self._add_event,
            style=ft.ButtonStyle(
                bgcolor="#80FFB7",
                color=ft.Colors.BLACK,
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
        )

        self.error_text = ft.Text(
            "",
            size=12,
            color=ft.Colors.RED_600,
            visible=False,
        )
        self.events_list = ft.ListView(expand=True, spacing=8)

        left_calendar_panel = ft.Container(
            width=480,
            padding=15,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=2,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[self.prev_month_btn, self.month_label],
                            ),
                            ft.Row(
                                spacing=4,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[self.today_btn, self.next_month_btn, self.lang_btn],
                            ),
                        ],
                    ),
                    self.weekdays_row,
                    ft.Divider(height=2, color=ft.Colors.BLACK_26),
                    self.calendar_grid,
                ],
            ),
        )

        right_events_panel = ft.Container(
            expand=True,
            padding=15,
            bgcolor=ft.Colors.WHITE_60 if hasattr(ft.Colors, "WHITE_60") else ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Icon(ft.Icons.EVENT_NOTE_ROUNDED, color="#8088FF", size=24),
                            self.selected_date_label,
                        ],
                    ),
                    ft.Divider(height=4, color=ft.Colors.BLACK_26),
                    ft.Column(
                        spacing=6,
                        controls=[
                            ft.Row(
                                spacing=6,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    self.hour_input,
                                    self.colon_text,
                                    self.minute_input,
                                    self.all_day_checkbox,
                                ],
                            ),
                            self.repeat_yearly_checkbox,
                            self.event_title_input,
                        ],
                    ),
                    self.error_text,
                    self.add_event_btn,
                    ft.Divider(height=4, color=ft.Colors.BLACK_26),
                    self.events_list,
                ],
            ),
        )

        self.content = ft.Row(
            spacing=15,
            controls=[left_calendar_panel, right_events_panel],
        )

        self._apply_locale()
        self._render_calendar(initial=True)
        self._render_events(initial=True)

    def _t(self) -> dict:
        return LOCALE_TEXTS[self.lang]

    def _safe_update(self):
        if self.page is not None:
            self.update()

    def _date_key(self, d: date) -> str:
        return d.strftime("%Y-%m-%d")

    def _on_all_day_change(self, e):
        is_all_day = bool(e.control.value)
        self.hour_input.disabled = is_all_day
        self.minute_input.disabled = is_all_day
        self.colon_text.opacity = 0.35 if is_all_day else 1.0
        self.error_text.visible = False
        self._safe_update()

    def _apply_locale(self):
        t = self._t()
        self.today_btn.content = t["today"]
        self.prev_month_btn.tooltip = t["prev_month"]
        self.next_month_btn.tooltip = t["next_month"]
        self.lang_btn.content = t["lang_btn"]
        self.lang_btn.tooltip = t["lang_tooltip"]

        self.hour_input.label = t["hour_label"]
        self.minute_input.label = t["minute_label"]
        self.all_day_checkbox.label = t["all_day"]
        self.repeat_yearly_checkbox.label = t["repeat_yearly"]
        self.event_title_input.hint_text = t["title_hint"]
        self.add_event_btn.content = t["add_event"]

        self.weekdays_row.controls = [
            ft.Container(
                width=56,
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    day_name,
                    weight=ft.FontWeight.BOLD,
                    size=13,
                    color="#FF5252" if idx >= 5 else ft.Colors.BLACK_54,
                ),
            )
            for idx, day_name in enumerate(t["weekdays"])
        ]

    def _toggle_language(self, _):
        self.lang = "en" if self.lang == "ua" else "ua"
        self.error_text.visible = False
        self._apply_locale()
        self._render_calendar()
        self._render_events()
        self._safe_update()

    def _prev_month(self, _):
        if self.view_month == 1:
            self.view_month = 12
            self.view_year -= 1
        else:
            self.view_month -= 1
        self._render_calendar()
        self._safe_update()

    def _next_month(self, _):
        if self.view_month == 12:
            self.view_month = 1
            self.view_year += 1
        else:
            self.view_month += 1
        self._render_calendar()
        self._safe_update()

    def _go_today(self, _):
        self.today = date.today()
        self.selected_date = self.today
        self.view_year = self.today.year
        self.view_month = self.today.month
        self._render_calendar()
        self._render_events()
        self._safe_update()

    def _select_day(self, day_num: int):
        self.selected_date = date(self.view_year, self.view_month, day_num)
        self.error_text.visible = False
        self._render_calendar()
        self._render_events()
        self._safe_update()

    def _render_calendar(self, initial: bool = False):
        t = self._t()
        self.month_label.value = f"{t['months'][self.view_month]} {self.view_year}"
        self.calendar_grid.controls.clear()

        all_events = self.storage.load_data()
        month_matrix = calendar.monthcalendar(self.view_year, self.view_month)

        for week in month_matrix:
            week_cells = []
            for day_num in week:
                if day_num == 0:
                    week_cells.append(ft.Container(width=56, height=56))
                    continue

                cell_date = date(self.view_year, self.view_month, day_num)
                cell_key = self._date_key(cell_date)
                day_events = all_events.get(cell_key, [])
                has_events = bool(day_events)
                has_yearly = any(e.get("repeat_yearly") for e in day_events)
                is_selected = cell_date == self.selected_date
                is_today = cell_date == self.today

                if is_selected:
                    bg_color = "#8088FF"
                    text_color = ft.Colors.WHITE
                elif has_events:
                    bg_color = "#E8F8F5"
                    text_color = ft.Colors.BLACK_87
                else:
                    bg_color = ft.Colors.GREY_100
                    text_color = ft.Colors.BLACK_87

                border = ft.Border.all(2, "#FF5252") if is_today else None
                dot_color = (
                    ft.Colors.WHITE
                    if is_selected
                    else ("#8088FF" if has_yearly else "#FF80C8")
                )

                dot_indicator = ft.Container(
                    width=6,
                    height=6,
                    border_radius=3,
                    bgcolor=dot_color,
                    visible=has_events,
                )

                day_cell = ft.Container(
                    width=56,
                    height=56,
                    bgcolor=bg_color,
                    border=border,
                    border_radius=10,
                    ink=True,
                    on_click=lambda _, d=day_num: self._select_day(d),
                    content=ft.Column(
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=3,
                        controls=[
                            ft.Text(
                                str(day_num),
                                size=15,
                                weight=ft.FontWeight.BOLD if (is_selected or is_today) else ft.FontWeight.W_500,
                                color=text_color,
                            ),
                            dot_indicator,
                        ],
                    ),
                )
                week_cells.append(day_cell)

            self.calendar_grid.controls.append(
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_AROUND, controls=week_cells)
            )

    def _add_event(self, _=None):
        t = self._t()
        title = (self.event_title_input.value or "").strip()
        all_day = bool(self.all_day_checkbox.value)
        repeat_yearly = bool(self.repeat_yearly_checkbox.value)

        if not title:
            self._show_error(t["err_no_title"])
            return

        if all_day:
            formatted_time = "00:00"
        else:
            raw_h = (self.hour_input.value or "09").strip()
            raw_m = (self.minute_input.value or "00").strip()

            if not (raw_h.isdigit() and raw_m.isdigit()):
                self._show_error(t["err_non_digits"])
                return

            hour = int(raw_h)
            minute = int(raw_m)
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                self._show_error(t["err_bad_time"])
                return

            formatted_time = f"{hour:02d}:{minute:02d}"

        date_str = self._date_key(self.selected_date)
        self.storage.add_event(
            date_str=date_str,
            time_str=formatted_time,
            title=title,
            all_day=all_day,
            repeat_yearly=repeat_yearly,
        )

        self.event_title_input.value = ""
        self.error_text.visible = False

        self._render_calendar()
        self._render_events()
        self._safe_update()

    def _request_delete_event(self, event: dict):
        date_str = self._date_key(self.selected_date)
        if event.get("repeat_yearly") and self.page is not None:
            t = self._t()

            def close_dialog(_=None):
                dialog.open = False
                if self.page is not None:
                    self.page.update()

            def delete_scope(all_years: bool):
                close_dialog()
                self.storage.delete_event(date_str, event["id"], delete_all_years=all_years)
                self._render_calendar()
                self._render_events()
                self._safe_update()

            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text(t["del_dialog_title"]),
                content=ft.Text(t["del_dialog_text"], size=13),
                actions=[
                    ft.TextButton(content=t["cancel"], on_click=close_dialog),
                    ft.TextButton(
                        content=t["del_only_year"],
                        on_click=lambda _: delete_scope(False),
                    ),
                    ft.Button(
                        content=t["del_all_years"],
                        on_click=lambda _: delete_scope(True),
                        style=ft.ButtonStyle(bgcolor="#FFCDD2", color=ft.Colors.BLACK),
                    ),
                ],
            )
            self.page.overlay.append(dialog)
            dialog.open = True
            self.page.update()
            return

        self.storage.delete_event(date_str, event["id"], delete_all_years=False)
        self._render_calendar()
        self._render_events()
        self._safe_update()

    def _show_error(self, msg: str):
        self.error_text.value = msg
        self.error_text.visible = True
        self._safe_update()

    def _render_events(self, initial: bool = False):
        t = self._t()
        month_name = t["months_genitive"][self.selected_date.month]
        self.selected_date_label.value = (
            f"{self.selected_date.day} {month_name} {self.selected_date.year}"
        )
        self.events_list.controls.clear()

        date_str = self._date_key(self.selected_date)
        events = self.storage.get_events_for_date(date_str)

        if not events:
            self.events_list.controls.append(
                ft.Container(
                    padding=25,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        t["no_events"],
                        size=13,
                        color=ft.Colors.BLACK_54,
                        text_align=ft.TextAlign.CENTER,
                    ),
                )
            )
        else:
            for ev in events:
                is_all_day = bool(ev.get("all_day"))
                is_yearly = bool(ev.get("repeat_yearly"))

                badge_text = t["all_day_badge"] if is_all_day else ev["time"]
                badge_bg = "#80FFB7" if is_all_day else "#80C8FF"

                badges = [
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                        bgcolor=badge_bg,
                        border_radius=6,
                        content=ft.Text(
                            badge_text,
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLACK,
                        ),
                    )
                ]
                if is_yearly:
                    badges.append(
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=6, vertical=3),
                            bgcolor="#EEF2FF",
                            border_radius=6,
                            content=ft.Row(
                                spacing=3,
                                tight=True,
                                controls=[
                                    ft.Icon(ft.Icons.REPEAT_ROUNDED, size=12, color="#8088FF"),
                                    ft.Text(
                                        t["yearly_badge"],
                                        size=11,
                                        weight=ft.FontWeight.W_500,
                                        color="#8088FF",
                                    ),
                                ],
                            ),
                        )
                    )

                card = ft.Container(
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10,
                    content=ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(spacing=4, tight=True, controls=badges),
                            ft.Text(
                                ev["title"],
                                size=14,
                                weight=ft.FontWeight.W_500,
                                expand=True,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_size=18,
                                icon_color=ft.Colors.RED_400,
                                tooltip=t["delete_tooltip"],
                                on_click=lambda _, item=ev: self._request_delete_event(item),
                            ),
                        ],
                    ),
                )
                self.events_list.controls.append(card)