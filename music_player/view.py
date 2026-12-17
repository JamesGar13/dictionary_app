import asyncio
import random
import flet as ft
import pygame
from .service import YTMusicService

DEFAULT_RANDOM_QUERIES = [
    "christmas lofi instrumental",
    "cozy study lofi beats",
    "chill ambient piano focus",
    "warm acoustic guitar instrumental",
    "night synthwave chill",
]


class LofiPlayerPanel(ft.Container):
    def __init__(
        self,
        width: int = 240,
        height: int = 600,
        bgcolor: str = "#80C8FF",
        google_auth=None,
    ):
        super().__init__(
            width=width,
            height=height,
            bgcolor=bgcolor,
            padding=12,
            border_radius=12,
        )
        self.service = YTMusicService(google_auth=google_auth)
        self.service = YTMusicService()
        self.playlist: list[dict] = []
        self.current_idx: int = -1
        self.is_playing: bool = False
        self.volume: int = 50
        self._watcher_started: bool = False

        badge_text = "YT MUSIC • PRO" if self.service.is_authenticated else "YT MUSIC"
        self.status_badge = ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=3),
            bgcolor="#FF0033",
            border_radius=12,
            content=ft.Text(
                badge_text,
                size=10,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.WHITE,
            ),
        )

        # Пошук по YouTube Music
        self.search_input = ft.TextField(
            hint_text="Пошук треку або виконавця...",
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=10),
            height=36,
            text_size=12,
            content_padding=ft.Padding(left=10, top=4, right=10, bottom=4),
            on_submit=self._on_search_submit,
        )

        # Побажання для випадкового запуску (як кнопка міксу/настрою в YouTube Music)
        self.preference_input = ft.TextField(
            hint_text="Побажання (напр. lofi, джаз, фокус)...",
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=10),
            height=36,
            text_size=11,
            content_padding=ft.Padding(left=10, top=4, right=10, bottom=4),
            on_submit=self._on_random_by_preference,
        )

        self.random_vibe_btn = ft.Button(
            content="Випадково за побажаннями",
            height=34,
            on_click=self._on_random_by_preference,
            style=ft.ButtonStyle(
                bgcolor="#8088FF",
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=8),
                padding=ft.Padding.symmetric(horizontal=10, vertical=0),
            ),
        )

        self.cover_image = ft.Image(
            src="https://www.gstatic.com/youtube/media/ytm/images/sbg/icons/ytm_icon_144.png",
            width=46,
            height=46,
            fit=ft.BoxFit.COVER,
            border_radius=8,
        )

        self.track_title = ft.Text(
            "Введи запит для пошуку",
            size=12,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.artist_title = ft.Text(
            "напр. christmas lofi",
            size=10,
            color=ft.Colors.BLACK_54,
            text_align=ft.TextAlign.CENTER,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

        self.liked_btn = ft.IconButton(
            icon=ft.Icons.FAVORITE_ROUNDED,
            icon_size=18,
            bgcolor=ft.Colors.WHITE,
            icon_color=ft.Colors.RED_500 if self.service.is_authenticated else ft.Colors.GREY_400,
            tooltip="Улюблені треки з акаунта",
            on_click=self._load_liked_songs,
        )

        self.play_btn = ft.IconButton(
            icon=ft.Icons.PLAY_ARROW_ROUNDED,
            icon_size=24,
            bgcolor="#80FFB7",
            icon_color=ft.Colors.BLACK,
            tooltip="Старт / Пауза",
            on_click=self._toggle_play,
        )

        self.next_btn = ft.IconButton(
            icon=ft.Icons.SKIP_NEXT_ROUNDED,
            icon_size=22,
            bgcolor=ft.Colors.WHITE,
            icon_color=ft.Colors.BLACK,
            tooltip="Наступний трек",
            on_click=self._next_track,
        )

        self.tracks_list = ft.ListView(
            expand=True,
            spacing=4,
            padding=ft.Padding.all(4),
        )

        self.volume_slider = ft.Slider(
            min=0,
            max=100,
            value=self.volume,
            active_color="#8088FF",
            on_change=self._on_volume_change,
        )

        self.content = ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("MUSIC", size=18, weight=ft.FontWeight.BOLD),
                        self.status_badge,
                    ],
                ),
                self.search_input,
                self.preference_input,
                self.random_vibe_btn,
                ft.Container(
                    width=216,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10,
                    padding=8,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=4,
                        controls=[
                            ft.Row(
                                spacing=8,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    self.cover_image,
                                    ft.Column(
                                        expand=True,
                                        spacing=2,
                                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[
                                            self.track_title,
                                            self.artist_title,
                                        ],
                                    ),
                                ],
                            ),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=6,
                                controls=[self.liked_btn, self.play_btn, self.next_btn],
                            ),
                        ],
                    ),
                ),
                ft.Container(
                    expand=True,
                    width=216,
                    bgcolor=ft.Colors.WHITE_60 if hasattr(ft.Colors, "WHITE_60") else ft.Colors.WHITE,
                    border_radius=10,
                    content=self.tracks_list,
                ),
                ft.Column(
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Гучність", size=11, weight=ft.FontWeight.W_500),
                        self.volume_slider,
                    ],
                ),
            ],
        )

        self._render_playlist(initial=True)

    def _safe_update(self):
        if self.page is not None:
            self.update()

    def _render_playlist(self, initial: bool = False):
        self.tracks_list.controls.clear()

        if not self.playlist:
            self.tracks_list.controls.append(
                ft.Container(
                    padding=12,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "Пошук, ❤️ Улюблені або випадковий мікс за побажаннями",
                        size=11,
                        color=ft.Colors.BLACK_54,
                        text_align=ft.TextAlign.CENTER,
                    ),
                )
            )
        else:
            for idx, track in enumerate(self.playlist):
                is_active = idx == self.current_idx
                thumb_url = track.get("thumbnail")
                if thumb_url:
                    track_icon = ft.Image(
                        src=thumb_url,
                        width=30,
                        height=30,
                        fit=ft.BoxFit.COVER,
                        border_radius=6,
                    )
                else:
                    track_icon = ft.Container(
                        width=30,
                        height=30,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(
                            ft.Icons.EQUALIZER_ROUNDED if is_active else ft.Icons.MUSIC_NOTE_ROUNDED,
                            size=18,
                            color="#FF0033" if is_active else ft.Colors.BLACK_54,
                        ),
                    )

                item = ft.Container(
                    padding=ft.Padding.symmetric(horizontal=6, vertical=5),
                    border_radius=8,
                    bgcolor="#80FFB7" if is_active else ft.Colors.WHITE,
                    ink=True,
                    on_click=lambda _, i=idx: self._select_track(i),
                    content=ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            track_icon,
                            ft.Column(
                                expand=True,
                                spacing=1,
                                controls=[
                                    ft.Text(
                                        track["title"],
                                        size=11,
                                        weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_500,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    ft.Text(
                                        track["artist"],
                                        size=9,
                                        color=ft.Colors.BLACK_54,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
                self.tracks_list.controls.append(item)

        if not initial:
            self._safe_update()

    def _select_track(self, index: int):
        if self.page is None or not (0 <= index < len(self.playlist)):
            return
        self.current_idx = index
        self._render_playlist()
        self.page.run_task(self._start_current_track)

    def _on_search_submit(self, _):
        query = (self.search_input.value or "").strip()
        if not query or self.page is None:
            return
        self.track_title.value = "Пошук треків..."
        self.artist_title.value = query
        self._safe_update()
        self.page.run_task(self._fetch_search, query)

    async def _fetch_search(self, query: str):
        tracks = await asyncio.to_thread(self.service.search_tracks, query, 15, False)
        if not tracks:
            self.track_title.value = "Нічого не знайдено"
            self.artist_title.value = ""
            self._safe_update()
            return

        self.playlist = tracks
        self.current_idx = 0
        self._render_playlist()
        await self._start_current_track()

    def _on_random_by_preference(self, _=None):
        if self.page is None:
            return
        pref = (self.preference_input.value or "").strip()
        query = pref if pref else random.choice(DEFAULT_RANDOM_QUERIES)
        self.track_title.value = "Підбираю випадково..."
        self.artist_title.value = query
        self._safe_update()
        self.page.run_task(self._fetch_random_preference, query)

    async def _fetch_random_preference(self, query: str):
        tracks = await asyncio.to_thread(self.service.search_tracks, query, 20, True)
        if not tracks:
            self.track_title.value = "Нічого не знайдено"
            self.artist_title.value = query
            self._safe_update()
            return

        self.playlist = tracks
        self.current_idx = 0
        self._render_playlist()
        await self._start_current_track()

    def _load_liked_songs(self, _):
        if self.page is None:
            return
        self.track_title.value = "Завантаження улюблених..."
        self.artist_title.value = ""
        self._safe_update()
        self.page.run_task(self._fetch_liked)

    async def _fetch_liked(self):
        tracks, err = await asyncio.to_thread(self.service.get_my_liked_tracks, 40, False)
        if not tracks:
            self.track_title.value = "Улюблені недоступні"
            self.artist_title.value = err or "Перевір data/yt_browser.json"
            self._safe_update()
            return

        self.playlist = tracks
        self.current_idx = 0
        self._render_playlist()
        await self._start_current_track()

    async def _start_current_track(self):
        if not self.playlist or self.current_idx < 0:
            return

        track = self.playlist[self.current_idx]
        if track.get("thumbnail"):
            self.cover_image.src = track["thumbnail"]

        self.track_title.value = "Буферизація..."
        self.artist_title.value = track["title"]
        self._render_playlist()

        try:
            await asyncio.to_thread(self.service.play_video_id, track["videoId"], self.volume)
            self.is_playing = True
            self.play_btn.icon = ft.Icons.PAUSE_ROUNDED
            self.track_title.value = track["title"]
            self.artist_title.value = track["artist"]

            if not self._watcher_started and self.page is not None:
                self._watcher_started = True
                self.page.run_task(self._stream_watcher)
        except Exception as ex:
            self.track_title.value = "Помилка потоку"
            self.artist_title.value = str(ex)[:40]

        self._safe_update()

    def _toggle_play(self, _):
        if not self.playlist:
            return
        self.service.pause_toggle()
        self.is_playing = not self.is_playing
        self.play_btn.icon = ft.Icons.PAUSE_ROUNDED if self.is_playing else ft.Icons.PLAY_ARROW_ROUNDED
        self._safe_update()

    def _next_track(self, _=None):
        if not self.playlist or self.page is None:
            return
        self.current_idx = (self.current_idx + 1) % len(self.playlist)
        self._render_playlist()
        self.page.run_task(self._start_current_track)

    def _on_volume_change(self, e):
        self.volume = int(e.control.value)
        self.service.set_volume(self.volume)

    async def _stream_watcher(self):
        while True:
            await asyncio.sleep(1.0)
            if self.is_playing and self.service.is_ended():
                self.current_idx = (self.current_idx + 1) % len(self.playlist)
                await self._start_current_track()

    async def duck_volume(self, duck_factor: float = 0.2):
        if not self.is_playing:
            return

        steps = 5
        for i in range(steps):
            ratio = 1.0 - (1.0 - duck_factor) * ((i + 1) / steps)
            self.service.set_volume(int(self.volume * ratio))
            await asyncio.sleep(0.03)

        while pygame.mixer.music.get_busy():
            await asyncio.sleep(0.1)

        for i in range(steps):
            ratio = duck_factor + (1.0 - duck_factor) * ((i + 1) / steps)
            self.service.set_volume(int(self.volume * ratio))
            await asyncio.sleep(0.04)