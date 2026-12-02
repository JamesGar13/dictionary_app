from datetime import datetime
from pathlib import Path
import flet as ft
from .storage import NotesStorage
import tkinter as tk
from tkinter import filedialog


class NotesView(ft.Container):
    def __init__(self, width: int = 1000, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=15,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.storage = NotesStorage()
        self.notes = self.storage.load_notes()
        self.pending_image_path: str | None = None


        # Пошук по нотатках
        self.search_input = ft.TextField(
            hint_text="Пошук по занотованих матеріалах...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor=ft.Colors.WHITE,
            border_radius=10,
            height=42,
            content_padding=ft.Padding(left=12, top=4, right=12, bottom=4),
            on_change=lambda _: self._render_feed(),
        )

        # Стрічка повідомлень (Telegram-стиль)
        self.feed_list = ft.ListView(
            expand=True,
            spacing=10,
            auto_scroll=True,
        )

        # Прев'ю прикріпленого фото перед відправкою
        self.attachment_preview = ft.Container(
            visible=False,
            padding=8,
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
        )

        # Поле вводу тексту (підтримує Ctrl+A, Ctrl+C, Ctrl+V, Ctrl+Z, багаторядковість)
        self.note_input = ft.TextField(
            hint_text="Напишіть абзац, вставте текст або скріншот",
            multiline=True,
            min_lines=1,
            max_lines=5,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            expand=True,
            shift_enter=True,  # Enter відправляє, Shift+Enter робить новий абзац
            on_submit=self._send_note,
        )

        self.content = ft.Column(
            spacing=10,
            controls=[
                # Верхня панель з пошуком
                ft.Row(
                    controls=[
                        ft.Text("Швидкі нотатки", size=20, weight=ft.FontWeight.BOLD),
                        ft.Container(expand=True),
                        ft.Container(width=350, content=self.search_input),
                    ]
                ),
                ft.Divider(height=4, color=ft.Colors.BLACK_26),
                # Стрічка нотаток з можливістю виділяти текст мишкою + Ctrl+C
                ft.SelectionArea(
                    expand=True,
                    content=self.feed_list,
                ),
                # Прев'ю фото (якщо прикріплено)
                self.attachment_preview,
                # Нижня панель вводу (як у месенджері)
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.END,
                    spacing=8,
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.ATTACH_FILE,
                            tooltip="Прикріпити фото з диска",
                            bgcolor=ft.Colors.WHITE,
                            on_click=self._open_file_dialog,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.CONTENT_PASTE,
                            tooltip="Вставити фото з буфера обміну",
                            bgcolor=ft.Colors.WHITE,
                            on_click=lambda _: self.paste_image_from_clipboard(),
                        ),
                        self.note_input,
                        ft.IconButton(
                            icon=ft.Icons.SEND,
                            tooltip="Зберегти нотатку (Enter)",
                            bgcolor="#8088FF",
                            icon_color=ft.Colors.WHITE,
                            on_click=self._send_note,
                        ),
                    ],
                ),
            ],
        )

        self._render_feed(initial=True)


    def _open_file_dialog(self, _):
        # Створюємо приховане вікно tkinter для виклику системного провідника
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)  # Вікно вибору файлу буде поверх програми

        file_path = filedialog.askopenfilename(
            title="Оберіть зображення",
            filetypes=[
                ("Зображення", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"),
                ("Усі файли", "*.*"),
            ],
        )
        root.destroy()

        if file_path:
            saved_path = self.storage.copy_image_file(file_path)
            self._set_pending_image(saved_path)

    def paste_image_from_clipboard(self) -> bool:
        """Намагається витягнути фото з буфера обміну. Повертає True, якщо фото знайдено."""
        saved_path = self.storage.save_clipboard_image()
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
                            width=60,
                            height=60,
                            fit=ft.BoxFit.CONTAIN,
                            border_radius=6,
                        ),
                        ft.Text(
                            f"Прикріплено фото: {Path(image_path).name}",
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
        if self.page:
            self.attachment_preview.update()

    def _clear_pending_image(self):
        self.pending_image_path = None
        self.attachment_preview.visible = False
        self.attachment_preview.content = None
        if self.page:
            self.attachment_preview.update()

    def _send_note(self, _=None):
        text = (self.note_input.value or "").strip()
        if not text and not self.pending_image_path:
            return

        new_note = {
            "id": int(datetime.now().timestamp() * 1000),
            "text": text,
            "image": self.pending_image_path,
            "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        }
        self.notes.append(new_note)
        self.storage.save_notes(self.notes)

        self.note_input.value = ""
        self._clear_pending_image()
        self._render_feed()
        if self.page:
            self.note_input.update()

    def _copy_note_text(self, text: str):
        if not text:
            return
        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()

    def _delete_note(self, note_id: int):
        target = next((n for n in self.notes if n["id"] == note_id), None)
        if target and target.get("image"):
            img_path = Path(target["image"])
            if img_path.exists():
                try:
                    img_path.unlink()
                except OSError:
                    pass

        self.notes = [n for n in self.notes if n["id"] != note_id]
        self.storage.save_notes(self.notes)
        self._render_feed()

    def _build_note_bubble(self, note: dict) -> ft.Container:
        card_controls = []

        # Якщо є фото — відображаємо його
        if note.get("image") and Path(note["image"]).exists():
            card_controls.append(
                ft.Image(
                    src=note["image"],
                    max_height=320,
                    fit=ft.BoxFit.CONTAIN,
                    border_radius=8,
                )
            )

        # Якщо є текст — додаємо абзаци
        if note.get("text"):
            card_controls.append(
                ft.Text(
                    note["text"],
                    size=15,
                    color=ft.Colors.BLACK_87,
                )
            )

        # Нижній рядок картки: час створення та дії
        footer_actions = [
            ft.Text(note.get("created_at", ""), size=11, color=ft.Colors.BLACK_45),
            ft.Container(expand=True),
        ]
        if note.get("text"):
            footer_actions.append(
                ft.IconButton(
                    icon=ft.Icons.COPY,
                    icon_size=15,
                    tooltip="Скопіювати весь текст",
                    on_click=lambda _, t=note["text"]: self._copy_note_text(t),
                )
            )
        footer_actions.append(
            ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_size=16,
                icon_color=ft.Colors.RED_400,
                tooltip="Видалити нотатку",
                on_click=lambda _, nid=note["id"]: self._delete_note(nid),
            )
        )

        card_controls.append(ft.Row(spacing=2, controls=footer_actions))

        return ft.Container(
            padding=12,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(spacing=8, controls=card_controls),
        )

    def _render_feed(self, initial: bool = False):
        query = (self.search_input.value or "").strip().lower()
        self.feed_list.controls.clear()

        filtered = [
            n for n in self.notes
            if not query or query in n.get("text", "").lower()
        ]

        if not filtered:
            self.feed_list.controls.append(
                ft.Container(
                    padding=30,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(
                        "Тут поки порожньо. Напишіть думку або вставте скріншот",
                        color=ft.Colors.BLACK_54,
                        size=15,
                    ),
                )
            )
        else:
            for note in filtered:
                self.feed_list.controls.append(self._build_note_bubble(note))

        if not initial and self.page:
            self.feed_list.update()