import asyncio
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import flet as ft
from .service import AIChatService


class AIChatView(ft.Container):
    def __init__(self, width: int = 900, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=15,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.service = AIChatService()
        self.messages = self.service.load_history()
        self.pending_image_path: str | None = None
        self.is_waiting = False

        # Стрічка діалогу
        self.chat_list = ft.ListView(
            expand=True,
            spacing=10,
            auto_scroll=True,
        )

        # Індикатор, що ШІ генерує відповідь
        self.thinking_indicator = ft.Row(
            visible=False,
            spacing=8,
            controls=[
                ft.ProgressRing(width=16, height=16, stroke_width=2, color="#8088FF"),
                ft.Text("ШІ аналізує запит...", size=13, italic=True, color=ft.Colors.BLACK_54),
            ],
        )

        # Прев'ю прикріпленого фото
        self.attachment_preview = ft.Container(
            visible=False,
            padding=8,
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
        )

        # Поле вводу запиту
        self.prompt_input = ft.TextField(
            hint_text="Запитайте ШІ, вставте код або скріншот (Ctrl+V)...",
            multiline=True,
            min_lines=1,
            max_lines=5,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            expand=True,
            shift_enter=True,
            on_submit=self._on_send_click,
        )

        self.send_btn = ft.IconButton(
            icon=ft.Icons.SEND_ROUNDED,
            tooltip="Надіслати запит (Enter)",
            bgcolor="#8088FF",
            icon_color=ft.Colors.WHITE,
            on_click=self._on_send_click,
        )

        self.content = ft.Column(
            spacing=10,
            controls=[
                # Верхня панель
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.AUTO_AWESOME, color="#8088FF", size=24),
                        ft.Text("AI Помічник", size=20, weight=ft.FontWeight.BOLD),
                        ft.Container(expand=True),
                        ft.Button(
                            content="Очистити чат",
                            icon=ft.Icons.DELETE_SWEEP_OUTLINED,
                            on_click=self._clear_history,
                            style=ft.ButtonStyle(
                                bgcolor=ft.Colors.WHITE,
                                color=ft.Colors.BLACK_87,
                                shape=ft.RoundedRectangleBorder(radius=8),
                            ),
                        ),
                    ]
                ),
                ft.Divider(height=4, color=ft.Colors.BLACK_26),
                # Історія повідомлень із можливістю виділяти текст мишкою + Ctrl+C
                ft.SelectionArea(
                    expand=True,
                    content=self.chat_list,
                ),
                self.thinking_indicator,
                self.attachment_preview,
                # Нижня панель вводу
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.END,
                    spacing=8,
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.ATTACH_FILE,
                            tooltip="Прикріпити зображення з диска",
                            bgcolor=ft.Colors.WHITE,
                            on_click=self._open_file_dialog,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.CONTENT_PASTE,
                            tooltip="Вставити скріншот з буфера (Ctrl+V)",
                            bgcolor=ft.Colors.WHITE,
                            on_click=lambda _: self.paste_image_from_clipboard(),
                        ),
                        self.prompt_input,
                        self.send_btn,
                    ],
                ),
            ],
        )

        self._render_chat(initial=True)

    def _safe_update(self):
        if self.page is not None:
            self.update()

    def _open_file_dialog(self, _):
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.askopenfilename(
            title="Оберіть зображення для ШІ",
            filetypes=[
                ("Зображення", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"),
                ("Усі файли", "*.*"),
            ],
        )
        root.destroy()

        if file_path:
            saved_path = self.service.copy_image_file(file_path)
            self._set_pending_image(saved_path)

    def paste_image_from_clipboard(self) -> bool:
        saved_path = self.service.save_clipboard_image()
        if saved_path:
            self._set_pending_image(saved_path)
            return True
        return False

    def _set_pending_image(self, image_path: str):
        self.pending_image_path = image_path
        self.attachment_preview.visible = True
        self.attachment_preview.content = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.Image(
                            src=image_path,
                            width=55,
                            height=55,
                            fit=ft.BoxFit.CONTAIN,
                            border_radius=6,
                        ),
                        ft.Text(
                            f"Скріншот для аналізу: {Path(image_path).name}",
                            size=13,
                            weight=ft.FontWeight.W_500,
                        ),
                    ],
                ),
                ft.IconButton(
                    icon=ft.Icons.CLOSE,
                    icon_size=18,
                    tooltip="Прибрати фото",
                    on_click=lambda _: self._clear_pending_image(),
                ),
            ],
        )
        self._safe_update()

    def _clear_pending_image(self):
        self.pending_image_path = None
        self.attachment_preview.visible = False
        self.attachment_preview.content = None
        self._safe_update()

    def _on_send_click(self, _=None):
        if self.is_waiting:
            return
        text = (self.prompt_input.value or "").strip()
        image_path = self.pending_image_path

        if not text and not image_path:
            return

        # 1. Додаємо повідомлення користувача у стрічку
        user_msg = {
            "id": int(datetime.now().timestamp() * 1000),
            "role": "user",
            "text": text,
            "image": image_path,
            "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        }
        self.messages.append(user_msg)
        self.service.save_history(self.messages)

        self.prompt_input.value = ""
        self._clear_pending_image()
        self.is_waiting = True
        self.thinking_indicator.visible = True
        self.send_btn.disabled = True
        self._render_chat()

        # 2. Запускаємо асинхронний запит до ШІ, щоб не блокувати інтерфейс
        if self.page is not None:
            self.page.run_task(self._process_ai_response, text, image_path)

    async def _process_ai_response(self, prompt: str, image_path: str | None):
        ai_reply = await asyncio.to_thread(
            self.service.ask_ai,
            prompt,
            image_path,
            self.messages[:-1],
        )

        ai_msg = {
            "id": int(datetime.now().timestamp() * 1000) + 1,
            "role": "ai",
            "text": ai_reply,
            "image": None,
            "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        }
        self.messages.append(ai_msg)
        self.service.save_history(self.messages)

        self.is_waiting = False
        self.thinking_indicator.visible = False
        self.send_btn.disabled = False
        self._render_chat()

    def _copy_text(self, text: str):
        if not text:
            return
        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()  # Залишає текст у буфері після закриття вікна
        root.destroy()

    def _clear_history(self, _):
        for msg in self.messages:
            if msg.get("image"):
                p = Path(msg["image"])
                if p.exists():
                    try:
                        p.unlink()
                    except OSError:
                        pass
        self.messages = []
        self.service.save_history([])
        self._render_chat()

    def _build_message_bubble(self, msg: dict) -> ft.Row:
        is_user = msg.get("role") == "user"
        card_controls = []

        # Заголовок картки (хто пише)
        header_label = "Ви" if is_user else "Gemini AI"
        header_color = "#5B63D3" if is_user else "#00897B"
        card_controls.append(
            ft.Text(header_label, size=12, weight=ft.FontWeight.BOLD, color=header_color)
        )

        # Фото, якщо прикріплене
        if msg.get("image") and Path(msg["image"]).exists():
            card_controls.append(
                ft.Image(
                    src=msg["image"],
                    max_height=260,
                    fit=ft.BoxFit.CONTAIN,
                    border_radius=8,
                )
            )

        # Текст повідомлення (для ШІ рендеримо Markdown із блоками коду)
        if msg.get("text"):
            if is_user:
                card_controls.append(
                    ft.Text(msg["text"], size=15, color=ft.Colors.BLACK_87)
                )
            else:
                card_controls.append(
                    ft.Markdown(
                        msg["text"],
                        selectable=True,
                        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
                        code_theme=ft.MarkdownCodeTheme.ATOM_ONE_DARK,
                    )
                )

        # Нижня панель: час і кнопка копіювання
        footer = [
            ft.Text(msg.get("created_at", ""), size=11, color=ft.Colors.BLACK_45),
            ft.Container(expand=True),
        ]
        if msg.get("text"):
            footer.append(
                ft.IconButton(
                    icon=ft.Icons.COPY,
                    icon_size=15,
                    tooltip="Скопіювати відповідь",
                    on_click=lambda _, t=msg["text"]: self._copy_text(t),
                )
            )
        card_controls.append(ft.Row(spacing=2, controls=footer))

        bubble = ft.Container(
            width=720,
            padding=12,
            bgcolor="#E8ECFF" if is_user else ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(spacing=6, controls=card_controls),
        )

        return ft.Row(
            alignment=ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START,
            controls=[bubble],
        )

    def _render_chat(self, initial: bool = False):
        self.chat_list.controls.clear()

        if not self.messages:
            self.chat_list.controls.append(
                ft.Container(
                    padding=30,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "Запитай щось у Gemini AI",
                        color=ft.Colors.BLACK_54,
                        size=15,
                    ),
                )
            )
        else:
            for msg in self.messages:
                self.chat_list.controls.append(self._build_message_bubble(msg))

        if not initial:
            self._safe_update()