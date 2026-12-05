import os
from pathlib import Path
import threading
import flet as ft
from PIL import Image, ImageDraw
import pystray
import subprocess

from desk_table.view import DeskTableView
from pomodoro_timer.view import PomodoroTimerView
from notes.view import NotesView
from music_player.view import LofiPlayerPanel
from ai_chat.view import AIChatView
from video_player.view import VideoPlayerView
from calendar_view.view import CalendarView
from weather_view.view import WeatherView
from translator_view.view import TranslatorView

PALETTE = {
    "sidebar": "#80C8FF",
    "content": "#80FFF7",
    "accent": "#80FFB7",
}

ASSETS_DIR = Path(__file__).parent / "assets"
APP_PNG_PATH = ASSETS_DIR / "app_icon.png"
APP_ICO_PATH = ASSETS_DIR / "app_icon.ico"

def _kill_process_tree(pid: int):
    """Завершує процес разом із усіма його дочірніми процесами у Windows."""
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except Exception:
        pass

def _ensure_ico_file() -> Path | None:
    """Повертає шлях до .ico іконки, створюючи її з PNG при потребі."""
    if APP_ICO_PATH.exists():
        return APP_ICO_PATH

    if APP_PNG_PATH.exists():
        try:
            ASSETS_DIR.mkdir(parents=True, exist_ok=True)
            img = Image.open(APP_PNG_PATH).convert("RGBA")
            img.save(
                APP_ICO_PATH,
                format="ICO",
                sizes=[(16, 16), (32, 32), (48, 48), (64, 64)],
            )
            return APP_ICO_PATH
        except Exception as ex:
            print(f"[ICON] Не вдалося створити .ico: {ex}")

    return None


def _create_tray_image() -> Image.Image:
    """Завантажує іконку з файлу або малює запасну для системного трею."""
    ico_path = _ensure_ico_file()
    if ico_path and ico_path.exists():
        return Image.open(ico_path).convert("RGBA")

    if APP_PNG_PATH.exists():
        return Image.open(APP_PNG_PATH).convert("RGBA")

    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([6, 6, 58, 58], radius=14, fill="#8088FF")
    draw.ellipse([20, 20, 44, 44], fill="#80FFB7")
    return img


def _stop_all_audio(right_panel: LofiPlayerPanel | None = None):
    """Зупиняє або ставить на паузу аудіо, щоб зменшити навантаження у фоні."""
    if right_panel is not None:
        try:
            right_panel.is_playing = False
            right_panel.service.pause_toggle()
        except Exception:
            pass

    try:
        import pygame

        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.quit()
    except Exception:
        pass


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
            ("Translator", "translator"),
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
    print("[APP] Запуск Dictionary App...")
    page.title = "Dictionary App"
    page.window.width = 1400
    page.window.height = 700
    page.window.resizable = False
    page.window.prevent_close = True
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    ico_path = _ensure_ico_file()
    if ico_path and ico_path.exists():
        page.window.icon = str(ico_path.resolve())
    elif APP_PNG_PATH.exists():
        page.window.icon = str(APP_PNG_PATH.resolve())

    tray_icon_holder: dict[str, pystray.Icon | None] = {"icon": None}

    # 1. Плеєр справа
    right_panel = LofiPlayerPanel(width=240, height=600, bgcolor=PALETTE["sidebar"])

    # 2. Розділи центральної області
    desk_view = DeskTableView(width=880, height=600)
    notes_view = NotesView(width=880, height=600)
    calendar_view = CalendarView(width=880, height=600)
    ai_view = AIChatView(width=880, height=600)
    video_view = VideoPlayerView(width=880, height=600)
    weather_view = WeatherView(width=880, height=600)
    translator_view = TranslatorView(width=880, height=600)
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

    async def _hide_to_tray_async():
        print("[TRAY] Приховуємо вікно у трей...")
        if right_panel.is_playing:
            try:
                right_panel.service.pause_toggle()
                right_panel.is_playing = False
                right_panel.play_btn.icon = ft.Icons.PLAY_ARROW_ROUNDED
                right_panel.update()
            except Exception:
                pass
        page.window.visible = False
        page.window.skip_task_bar = True
        page.update()

    async def _show_from_tray_async():
        print("[TRAY] Відновлюємо вікно з трею...")
        page.window.visible = True
        page.window.minimized = False
        page.window.skip_task_bar = False
        page.update()
        await page.window.to_front()

    def show_window(icon=None, item=None):
        page.run_task(_show_from_tray_async)

    def exit_app(icon=None, item=None):
        print("[TRAY] Повний вихід із програми...")
        _stop_all_audio(right_panel)

        tray = tray_icon_holder["icon"]
        if tray is not None:
            try:
                tray.stop()
            except Exception:
                pass

        current_pid = os.getpid()
        _kill_process_tree(current_pid)
        os._exit(0)

    def start_tray():
        print("[TRAY] Іконка трею запущена.")
        menu = pystray.Menu(
            pystray.MenuItem("Відкрити", show_window, default=True),
            pystray.MenuItem("Вийти", exit_app),
        )
        icon = pystray.Icon(
            "DictionaryApp",
            _create_tray_image(),
            "Dictionary App",
            menu,
        )
        tray_icon_holder["icon"] = icon
        icon.run()

    def on_window_event(e: ft.WindowEvent):
        event_name = str(e.type).lower()
        if e.type == ft.WindowEventType.CLOSE or event_name.endswith("close"):
            page.run_task(_hide_to_tray_async)

    page.window.on_event = on_window_event

    def on_keyboard(e: ft.KeyboardEvent):
        if e.ctrl and e.key.upper() == "V":
            if main_content.content == notes_view:
                notes_view.paste_image_from_clipboard()
            elif main_content.content == ai_view:
                ai_view.paste_image_from_clipboard()

    page.on_keyboard_event = on_keyboard

    def handle_menu_click(section: str):
        print(f"[NAV] Перехід у розділ: {section}")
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
        elif section == "translator":
            main_content.content = translator_view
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

    threading.Thread(target=start_tray, daemon=True).start()


if __name__ == "__main__":
    ft.run(main)