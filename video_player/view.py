import asyncio
import webbrowser
import flet as ft
import flet_video as ftv
from .service import YouTubeVideoService


class VideoPlayerView(ft.Container):
    def __init__(self, width: int = 880, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=10,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.service = YouTubeVideoService()
        self.videos: list[dict] = []
        self.active_video: dict | None = None

        self.search_input = ft.TextField(
            hint_text="Введи запит для пошуку відео на YouTube (напр. Python Flet tutorial)...",
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=10),
            expand=True,
            height=42,
            content_padding=ft.Padding(left=12, top=6, right=12, bottom=6),
            on_submit=self._on_search_submit,
        )

        self.status_text = ft.Text(
            "Введи тему відео та натисни Enter або «Знайти»",
            size=12,
            color=ft.Colors.BLACK_54,
        )

        # Максимально великий вбудований відеоплеєр
        self.video_widget = ftv.Video(
            playlist=[],
            playlist_mode=ftv.PlaylistMode.SINGLE,
            fill_color=ft.Colors.BLACK,
            volume=100,
            autoplay=True,
            expand=True,
        )

        self.player_title = ft.Text(
            "",
            size=13,
            weight=ft.FontWeight.W_500,
            color=ft.Colors.WHITE,
            expand=True,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

        # Компактна кругла кнопка закриття з хрестиком
        self.close_btn = ft.Container(
            width=26,
            height=26,
            bgcolor="#FF5252",
            border_radius=13,
            alignment=ft.Alignment.CENTER,
            tooltip="Закрити відео",
            ink=True,
            on_click=self._close_player,
            content=ft.Icon(
                ft.Icons.CLOSE_ROUNDED,
                size=16,
                color=ft.Colors.WHITE,
            ),
        )

        self.player_container = ft.Container(
            visible=False,
            expand=True,
            bgcolor=ft.Colors.BLACK,
            border_radius=12,
            padding=6,
            content=ft.Column(
                spacing=4,
                expand=True,
                controls=[
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                self.player_title,
                                self.close_btn,
                            ],
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        border_radius=8,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        content=self.video_widget,
                    ),
                ],
            ),
        )

        self.videos_list = ft.ListView(
            expand=True,
            spacing=8,
            padding=ft.Padding.all(4),
        )

        self.list_container = ft.Container(
            expand=True,
            bgcolor=ft.Colors.WHITE_60 if hasattr(ft.Colors, "WHITE_60") else ft.Colors.WHITE,
            border_radius=12,
            padding=8,
            content=self.videos_list,
        )

        self.content = ft.Column(
            spacing=6,
            expand=True,
            controls=[
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.ONDEMAND_VIDEO_ROUNDED, color="#FF0033", size=28),
                        self.search_input,
                        ft.Button(
                            content="Знайти",
                            height=42,
                            on_click=self._on_search_submit,
                            style=ft.ButtonStyle(
                                bgcolor="#80FFB7",
                                color=ft.Colors.BLACK,
                                shape=ft.RoundedRectangleBorder(radius=10),
                            ),
                        ),
                    ],
                ),
                self.status_text,
                self.player_container,
                self.list_container,
            ],
        )

        self._render_videos(initial=True)

    def _safe_update(self):
        if self.page is not None:
            self.update()

    def _on_search_submit(self, _=None):
        query = (self.search_input.value or "").strip()
        if not query or self.page is None:
            return

        self._close_player()

        self.status_text.value = f"Пошук відео за запитом «{query}»..."
        self.status_text.color = ft.Colors.BLACK_54
        self._safe_update()
        self.page.run_task(self._fetch_videos, query)

    async def _fetch_videos(self, query: str):
        try:
            results = await asyncio.to_thread(self.service.search_videos, query, 12)
        except Exception as ex:
            self.status_text.value = f"Помилка пошуку: {ex}"
            self.status_text.color = ft.Colors.RED_600
            self._safe_update()
            return

        self.videos = results
        if not results:
            self.status_text.value = "За цим запитом відео не знайдено."
        else:
            self.status_text.value = f"Знайдено відео: {len(results)}. Натисни на ролик для перегляду."
        self._render_videos()

    def _render_videos(self, initial: bool = False):
        self.videos_list.controls.clear()

        if not self.videos:
            self.videos_list.controls.append(
                ft.Container(
                    padding=40,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "Тут з'явиться список відео після пошуку",
                        size=14,
                        color=ft.Colors.BLACK_54,
                    ),
                )
            )
        else:
            for video in self.videos:
                card = ft.Container(
                    padding=10,
                    border_radius=10,
                    bgcolor=ft.Colors.WHITE,
                    ink=True,
                    on_click=lambda _, v=video: self._play_selected(v),
                    content=ft.Row(
                        spacing=12,
                        controls=[
                            ft.Image(
                                src=video["thumbnail"],
                                width=140,
                                height=78,
                                fit=ft.BoxFit.COVER,
                                border_radius=8,
                            ),
                            ft.Column(
                                expand=True,
                                spacing=4,
                                controls=[
                                    ft.Text(
                                        video["title"],
                                        size=14,
                                        weight=ft.FontWeight.BOLD,
                                        max_lines=2,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    ft.Row(
                                        spacing=8,
                                        controls=[
                                            ft.Text(
                                                video["channel"],
                                                size=12,
                                                color=ft.Colors.BLACK_54,
                                            ),
                                            ft.Container(
                                                padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                                                bgcolor="#80C8FF",
                                                border_radius=6,
                                                content=ft.Text(
                                                    video["duration"],
                                                    size=11,
                                                    weight=ft.FontWeight.W_500,
                                                ),
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            ft.IconButton(
                                icon=ft.Icons.OPEN_IN_BROWSER_ROUNDED,
                                tooltip="Відкрити у браузері",
                                on_click=lambda _, vid=video["videoId"]: webbrowser.open(
                                    f"https://www.youtube.com/watch?v={vid}"
                                ),
                            ),
                        ],
                    ),
                )
                self.videos_list.controls.append(card)

        if not initial:
            self._safe_update()

    def _play_selected(self, video: dict):
        if self.page is None:
            return
        self.active_video = video
        self.status_text.value = f"Завантаження відео: {video['title']}..."
        self.status_text.color = ft.Colors.BLACK_54
        self._safe_update()
        self.page.run_task(self._start_stream, video)

    async def _start_stream(self, video: dict):
        try:
            stream_url = await asyncio.to_thread(self.service.get_stream_url, video["videoId"])
        except Exception as ex:
            self.status_text.value = f"Помилка запуску відео: {ex}"
            self.status_text.color = ft.Colors.RED_600
            self._safe_update()
            return

        self.player_title.value = video["title"]
        self.video_widget.playlist = [ftv.VideoMedia(stream_url)]
        self.list_container.visible = False
        self.status_text.visible = False
        self.player_container.visible = True
        self._safe_update()

    def _close_player(self, _=None):
        if self.player_container.visible:
            try:
                self.video_widget.pause()
                self.video_widget.playlist = []
            except Exception:
                pass
            self.player_container.visible = False
            self.status_text.visible = True
            self.list_container.visible = True
            self.active_video = None
            if self.videos:
                self.status_text.value = f"Знайдено відео: {len(self.videos)}. Натисни на ролик для перегляду."
            self._safe_update()