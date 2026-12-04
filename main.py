import flet as ft
from desk_table.view import DeskTableView
from pomodoro_timer.view import PomodoroTimerView
from notes.view import NotesView
from music_player.view import LofiPlayerPanel
from ai_chat.view import AIChatView
from video_player.view import VideoPlayerView
from calendar_view.view import CalendarView
from weather_view.view import WeatherView

PALETTE = {
    "sidebar": "#80C8FF",
    "content": "#80FFF7",
    "accent": "#80FFB7",
}


class LeftContainer(ft.Container):
    def __init__(self, on_select=None, width: int = 200, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            bgcolor=PALETTE["sidebar"],
            padding=15,
            border_radius=12,
        )
        self.on_select = on_select
        menu_items = [
            ("Home", "home"),
            ("Tasks", "tasks"),
            ("Notes", "notes"),
            ("Calendar", "calendar"),
            ("Weather", "weather"),
            ("AI Chat", "ai"),
            ("Video", "video"),
            ("Timer", "timer"),
        ]
        self.content = ft.Column(
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text("MENU", size=20, weight=ft.FontWeight.BOLD),
                ft.Divider(height=8, color=ft.Colors.BLACK_26),
                *[self._create_button(label, key) for label, key in menu_items],
            ],
        )

    def _create_button(self, text: str, section_key: str) -> ft.Button:
        return ft.Button(
            content=text,
            width=160,
            height=42,
            on_click=lambda _: self.on_select(section_key) if self.on_select else None,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
                bgcolor=PALETTE["content"],
                color=ft.Colors.BLACK,
                overlay_color=PALETTE["accent"],
            ),
        )


def main(page: ft.Page):
    page.title = "Dictionary App"
    page.window.width = 1400
    page.window.height = 700
    page.window.resizable = False
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # 1. Плеєр справа
    right_panel = LofiPlayerPanel(width=240, height=600, bgcolor=PALETTE["sidebar"])

    # 2. Розділи центральної області
    desk_view = DeskTableView(width=880, height=600)
    notes_view = NotesView(width=880, height=600)
    calendar_view = CalendarView(width=880, height=600)
    ai_view = AIChatView(width=880, height=600)
    video_view = VideoPlayerView(width=880, height=600)
    weather_view = WeatherView(width=880, height=600)
    timer_view = PomodoroTimerView(
        width=880,
        height=600,
        on_sound_start=lambda: page.run_task(right_panel.duck_volume),
    )

    main_content = ft.Container(
        width=880,
        height=600,
        bgcolor=PALETTE["content"],
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        content=calendar_view,
    )

    def on_keyboard(e: ft.KeyboardEvent):
        if e.ctrl and e.key.upper() == "V":
            if main_content.content == notes_view:
                notes_view.paste_image_from_clipboard()
            elif main_content.content == ai_view:
                ai_view.paste_image_from_clipboard()

    page.on_keyboard_event = on_keyboard

    def handle_menu_click(section: str):
        if section == "tasks":
            main_content.content = desk_view
        elif section == "notes":
            main_content.content = notes_view
        elif section == "calendar":
            main_content.content = calendar_view
        elif section == "ai":
            main_content.content = ai_view
        elif section == "video":
            main_content.content = video_view
        elif section == "timer":
            main_content.content = timer_view
        elif section == "weather":
            main_content.content = weather_view
            main_content.update()
            weather_view.ensure_loaded()
            return
        else:
            main_content.content = ft.Text(
                f"Розділ: {section.capitalize()}", size=28, weight=ft.FontWeight.W_500
            )
        main_content.update()

    page.add(
        ft.Row(
            spacing=15,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                LeftContainer(on_select=handle_menu_click),
                main_content,
                right_panel,
            ],
        )
    )


if __name__ == "__main__":
    ft.run(main)