import asyncio
from pathlib import Path
import flet as ft
import pygame


class PomodoroTimerView(ft.Container):
    def __init__(self, width: int = 900, height: int = 600, on_sound_start=None):
        super().__init__(
            width=width,
            height=height,
            padding=25,
            bgcolor="#80FFF7",
            border_radius=12,
            alignment=ft.Alignment.CENTER,
        )
        self.on_sound_start = on_sound_start

        # Ініціалізація звуку
        pygame.mixer.init()
        base_dir = Path(__file__).parent
        self.break_sound_path = base_dir / "to_break.wav"
        self.work_sound_path = base_dir / "to_work.wav"

        # Стан таймера
        self.work_minutes = 25
        self.break_minutes = 5
        self.seconds_left = self.work_minutes * 60
        self.is_running = False
        self.is_work_session = True
        self._task_started = False

        # Елементи інтерфейсу
        self.mode_badge = ft.Container(
            padding=ft.Padding.symmetric(horizontal=32, vertical=12),
            bgcolor="#8088FF",
            border_radius=24,
            content=ft.Text(
                "ЧАС РОБОТИ",
                size=28,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.WHITE,
            ),
        )

        self.timer_text = ft.Text(
            self._format_time(self.seconds_left),
            size=96,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLACK_87,
        )

        self.work_input = ft.TextField(
            label="Робота (хв)",
            value=str(self.work_minutes),
            width=140,
            text_align=ft.TextAlign.CENTER,
            bgcolor=ft.Colors.WHITE,
            border_radius=10,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_change=self._on_settings_change,
        )

        self.break_input = ft.TextField(
            label="Перерва (хв)",
            value=str(self.break_minutes),
            width=140,
            text_align=ft.TextAlign.CENTER,
            bgcolor=ft.Colors.WHITE,
            border_radius=10,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_change=self._on_settings_change,
        )

        self.start_pause_btn = ft.Button(
            content="Старт",
            width=150,
            height=50,
            on_click=self._toggle_timer,
            style=ft.ButtonStyle(
                bgcolor="#80FFB7",
                color=ft.Colors.BLACK,
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
        )

        self.reset_btn = ft.Button(
            content="Скинути",
            width=150,
            height=50,
            on_click=self._reset_timer,
            style=ft.ButtonStyle(
                bgcolor="#FFB780",
                color=ft.Colors.BLACK,
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
        )

        self.skip_btn = ft.Button(
            content="Наступний етап",
            width=170,
            height=50,
            on_click=self._switch_session,
            style=ft.ButtonStyle(
                bgcolor="#80C8FF",
                color=ft.Colors.BLACK,
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
        )

        self.content = ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=25,
            controls=[
                self.mode_badge,
                ft.Container(
                    width=420,
                    height=180,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=20,
                    alignment=ft.Alignment.CENTER,
                    content=self.timer_text,
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=20,
                    controls=[self.work_input, self.break_input],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=15,
                    controls=[self.start_pause_btn, self.reset_btn, self.skip_btn],
                ),
            ],
        )

    def _format_time(self, total_seconds: int) -> str:
        minutes, seconds = divmod(max(0, total_seconds), 60)
        return f"{minutes:02d}:{seconds:02d}"

    def _play_transition_sound(self, going_to_break: bool):
        sound_file = self.break_sound_path if going_to_break else self.work_sound_path
        print(f"Грає звук: {sound_file.resolve()} (існує: {sound_file.exists()})")
        if sound_file.exists():
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
                pygame.mixer.music.load(str(sound_file))
                pygame.mixer.music.play()
                if self.on_sound_start:
                    self.on_sound_start()
            except Exception as ex:
                print(f"Помилка відтворення звуку: {ex}")

    def _safe_update(self):
        # Оновлюємо інтерфейс ТІЛЬКИ якщо вкладка таймера зараз відкрита на сторінці
        if self.page is not None:
            self.update()

    def _on_settings_change(self, _):
        try:
            w = int(self.work_input.value)
            if w > 0:
                self.work_minutes = w
        except ValueError:
            pass

        try:
            b = int(self.break_input.value)
            if b > 0:
                self.break_minutes = b
        except ValueError:
            pass

        # Якщо таймер на паузі — одразу оновлюємо цифри на екрані
        if not self.is_running:
            self.seconds_left = (
                self.work_minutes * 60 if self.is_work_session else self.break_minutes * 60
            )
            self.timer_text.value = self._format_time(self.seconds_left)
            self._safe_update()

    def _toggle_timer(self, _):
        self.is_running = not self.is_running
        self.start_pause_btn.content = "Пауза" if self.is_running else "Старт"
        self.work_input.disabled = self.is_running
        self.break_input.disabled = self.is_running

        # Запускаємо фоновий цикл один раз при першому старті
        if self.is_running and not self._task_started and self.page is not None:
            self._task_started = True
            self.page.run_task(self._timer_loop)

        self._safe_update()

    def _reset_timer(self, _):
        self.is_running = False
        self.start_pause_btn.content = "Старт"
        self.work_input.disabled = False
        self.break_input.disabled = False
        self.seconds_left = (
            self.work_minutes * 60 if self.is_work_session else self.break_minutes * 60
        )
        self.timer_text.value = self._format_time(self.seconds_left)
        self._safe_update()

    def _switch_session(self, _=None):
        self.is_work_session = not self.is_work_session
        if self.is_work_session:
            self.mode_badge.content.value = "ЧАС РОБОТИ"
            self.mode_badge.bgcolor = "#8088FF"
            self.seconds_left = self.work_minutes * 60
        else:
            self.mode_badge.content.value = "ПЕРЕРВА"
            self.mode_badge.bgcolor = "#FF80C8"
            self.seconds_left = self.break_minutes * 60

        self.timer_text.value = self._format_time(self.seconds_left)
        self._safe_update()

    async def _timer_loop(self):
        while True:
            await asyncio.sleep(1)
            if not self.is_running:
                continue

            if self.seconds_left > 0:
                self.seconds_left -= 1
                self.timer_text.value = self._format_time(self.seconds_left)
                self._safe_update()
            else:
                # Якщо зараз була робота (is_work_session == True), переходимо на перерву
                self._play_transition_sound(going_to_break=self.is_work_session)
                self._switch_session()