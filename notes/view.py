from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import flet as ft
from .storage import NotesStorage
from .exporter import ReferenceExporter


class NotesView(ft.Container):
    def __init__(self, width: int = 880, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=15,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.storage = NotesStorage()
        self.data = self.storage.load_data()
        self.current_group_idx = 0
        self.pending_image_path: str | None = None

        # Пошук по нотатках активної групи
        self.search_input = ft.TextField(
            hint_text="Пошук у поточній групі...",
            prefix_icon=ft.Icons.SEARCH,
            bgcolor=ft.Colors.WHITE,
            border_radius=10,
            height=40,
            content_padding=ft.Padding(left=12, top=4, right=12, bottom=4),
            on_change=lambda _: self._render_feed(),
        )

        # Горизонтальна стрічка груп (вкладок)
        self.groups_row = ft.Row(
            spacing=8,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        # Панель створення нової групи (прихована за замовчуванням)
        self.new_group_input = ft.TextField(
            hint_text="Назва нової групи (напр. Python, Ідеї, Навчання)...",
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
            height=38,
            expand=True,
            content_padding=ft.Padding(left=10, top=4, right=10, bottom=4),
            on_submit=self._create_group,
        )
        self.new_group_bar = ft.Container(
            visible=False,
            padding=ft.Padding(left=8, top=4, right=8, bottom=4),
            bgcolor=ft.Colors.WHITE_60 if hasattr(ft.Colors, "WHITE_60") else ft.Colors.WHITE,
            border_radius=10,
            content=ft.Row(
                spacing=6,
                controls=[
                    self.new_group_input,
                    ft.IconButton(
                        icon=ft.Icons.CHECK,
                        icon_color=ft.Colors.GREEN_700,
                        tooltip="Створити групу",
                        on_click=self._create_group,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_color=ft.Colors.RED_400,
                        tooltip="Скасувати",
                        on_click=lambda _: self._toggle_new_group_bar(False),
                    ),
                ],
            ),
        )

        self.delete_group_btn = ft.IconButton(
            icon=ft.Icons.FOLDER_DELETE_OUTLINED,
            icon_size=20,
            icon_color=ft.Colors.RED_500,
            tooltip="Видалити поточну групу",
            on_click=self._delete_current_group,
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
            hint_text="Напишіть абзац, вставте текст або скріншот (Ctrl+V)...",
            multiline=True,
            min_lines=1,
            max_lines=5,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            expand=True,
            shift_enter=True,
            on_submit=self._send_note,
        )

        self.content = ft.Column(
            spacing=8,
            controls=[
                # Верхній рядок: заголовок + пошук
                # Верхній рядок: заголовок + кнопки експорту + пошук
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Text("Швидкі нотатки", size=20, weight=ft.FontWeight.BOLD),
                        ft.Button(
                            content="DOCX",
                            icon=ft.Icons.DESCRIPTION_OUTLINED,
                            height=36,
                            tooltip="Зберегти поточну групу у Word (.docx)",
                            on_click=lambda _: self._export_notes("docx", full_handbook=False),
                            style=ft.ButtonStyle(
                                bgcolor=ft.Colors.WHITE,
                                color="#2B3A67",
                                shape=ft.RoundedRectangleBorder(radius=8),
                                padding=ft.Padding.symmetric(horizontal=10, vertical=0),
                            ),
                        ),
                        ft.Button(
                            content="PDF",
                            icon=ft.Icons.PICTURE_AS_PDF_OUTLINED,
                            height=36,
                            tooltip="Зберегти поточну групу у PDF (.pdf)",
                            on_click=lambda _: self._export_notes("pdf", full_handbook=False),
                            style=ft.ButtonStyle(
                                bgcolor=ft.Colors.WHITE,
                                color="#C62828",
                                shape=ft.RoundedRectangleBorder(radius=8),
                                padding=ft.Padding.symmetric(horizontal=10, vertical=0),
                            ),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.ARCHIVE_OUTLINED,
                            tooltip="Експортувати ВЕСЬ довідник (усі групи + задачі + словник) у DOCX",
                            bgcolor=ft.Colors.WHITE,
                            icon_color="#5B63D3",
                            on_click=lambda _: self._export_notes("docx", full_handbook=True),
                        ),
                        ft.Container(expand=True),
                        ft.Container(width=250, content=self.search_input),
                    ],
                ),
                # Рядок груп нотаток + кнопки додавання/видалення групи
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        self.groups_row,
                        ft.Button(
                            content="+ Група",
                            height=36,
                            on_click=lambda _: self._toggle_new_group_bar(True),
                            style=ft.ButtonStyle(
                                bgcolor="#80FFB7",
                                color=ft.Colors.BLACK,
                                shape=ft.RoundedRectangleBorder(radius=8),
                                padding=ft.Padding.symmetric(horizontal=12, vertical=0),
                            ),
                        ),
                        self.delete_group_btn,
                    ],
                ),
                # Поле створення нової групи (з'являється при натисканні "+ Група")
                self.new_group_bar,
                ft.Divider(height=2, color=ft.Colors.BLACK_26),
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
                            tooltip="Вставити фото з буфера обміну (Ctrl+V)",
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

        self._render_groups(initial=True)
        self._render_feed(initial=True)

    @property
    def current_group(self) -> dict:
        return self.data["groups"][self.current_group_idx]

    @property
    def notes(self) -> list[dict]:
        return self.current_group["notes"]

    def _safe_update(self):
        if self.page:
            self.update()

    def _toggle_new_group_bar(self, show: bool):
        self.new_group_bar.visible = show
        if show:
            self.new_group_input.value = ""
        self._safe_update()

    def _create_group(self, _=None):
        name = (self.new_group_input.value or "").strip()
        if not name:
            return

        new_group = {
            "id": int(datetime.now().timestamp() * 1000),
            "name": name,
            "notes": [],
        }
        self.data["groups"].append(new_group)
        self.current_group_idx = len(self.data["groups"]) - 1
        self.storage.save_data(self.data)

        self.new_group_input.value = ""
        self.new_group_bar.visible = False
        self.search_input.value = ""
        self._render_groups()
        self._render_feed()
        self._safe_update()

    def _select_group(self, idx: int):
        if 0 <= idx < len(self.data["groups"]):
            self.current_group_idx = idx
            self.search_input.value = ""
            self._render_groups()
            self._render_feed()
            self._safe_update()

    def _delete_current_group(self, _):
        if len(self.data["groups"]) <= 1:
            return

        # Видаляємо локальні фото нотаток цієї групи
        for note in self.current_group.get("notes", []):
            if note.get("image"):
                img_path = Path(note["image"])
                if img_path.exists():
                    try:
                        img_path.unlink()
                    except OSError:
                        pass

        self.data["groups"].pop(self.current_group_idx)
        self.current_group_idx = max(0, self.current_group_idx - 1)
        self.storage.save_data(self.data)

        self._render_groups()
        self._render_feed()
        self._safe_update()

    def _render_groups(self, initial: bool = False):
        self.groups_row.controls.clear()

        for idx, group in enumerate(self.data["groups"]):
            is_active = idx == self.current_group_idx
            count = len(group.get("notes", []))
            label = f"{group['name']} ({count})"

            chip = ft.Container(
                padding=ft.Padding.symmetric(horizontal=14, vertical=7),
                bgcolor="#8088FF" if is_active else ft.Colors.WHITE,
                border_radius=20,
                ink=True,
                on_click=lambda _, i=idx: self._select_group(i),
                content=ft.Text(
                    label,
                    size=13,
                    weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_500,
                    color=ft.Colors.WHITE if is_active else ft.Colors.BLACK_87,
                ),
            )
            self.groups_row.controls.append(chip)

        self.delete_group_btn.disabled = len(self.data["groups"]) <= 1

        if not initial and self.page:
            self.groups_row.update()
            self.delete_group_btn.update()

    def _export_notes(self, fmt: str, full_handbook: bool = False):
        group_name = self.current_group.get("name", "notes").replace(" ", "_")
        default_name = (
            f"Full_Handbook_{datetime.now().strftime('%Y-%m-%d')}"
            if full_handbook
            else f"Notes_{group_name}_{datetime.now().strftime('%Y-%m-%d')}"
        )

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        if fmt == "docx":
            file_path = filedialog.asksaveasfilename(
                title="Зберегти як Word документ (.docx)",
                defaultextension=".docx",
                initialfile=f"{default_name}.docx",
                filetypes=[("Word Document", "*.docx")],
            )
        else:
            file_path = filedialog.asksaveasfilename(
                title="Зберегти як PDF документ (.pdf)",
                defaultextension=".pdf",
                initialfile=f"{default_name}.pdf",
                filetypes=[("PDF Document", "*.pdf")],
            )
        root.destroy()

        if not file_path:
            return

        try:
            if full_handbook:
                ReferenceExporter.export_full_handbook_docx(file_path)
            elif fmt == "docx":
                ReferenceExporter.export_groups_to_docx(
                    [self.current_group],
                    file_path,
                    title=f"Нотатки: {self.current_group['name']}",
                )
            else:
                ReferenceExporter.export_groups_to_pdf(
                    [self.current_group],
                    file_path,
                    title=f"Нотатки: {self.current_group['name']}",
                )

            if self.page:
                snack = ft.SnackBar(
                    content=ft.Text(f"Файл успішно збережено: {Path(file_path).name}"),
                    bgcolor=ft.Colors.GREEN_700,
                )
                self.page.overlay.append(snack)
                snack.open = True
                self.page.update()
        except Exception as ex:
            if self.page:
                snack = ft.SnackBar(
                    content=ft.Text(f"Помилка експорту: {ex}"),
                    bgcolor=ft.Colors.RED_700,
                )
                self.page.overlay.append(snack)
                snack.open = True
                self.page.update()
    
    
    def _open_file_dialog(self, _):
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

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
        self.storage.save_data(self.data)

        self.note_input.value = ""
        self._clear_pending_image()
        self._render_groups()
        self._render_feed()
        if self.page:
            self.note_input.update()

    def _copy_note_text(self, text: str):
        if self.page and text:
            self.page.set_clipboard(text)

    def _delete_note(self, note_id: int):
        target = next((n for n in self.notes if n["id"] == note_id), None)
        if target and target.get("image"):
            img_path = Path(target["image"])
            if img_path.exists():
                try:
                    img_path.unlink()
                except OSError:
                    pass

        self.current_group["notes"] = [n for n in self.notes if n["id"] != note_id]
        self.storage.save_data(self.data)
        self._render_groups()
        self._render_feed()

    def _build_note_bubble(self, note: dict) -> ft.Container:
        card_controls = []

        if note.get("image") and Path(note["image"]).exists():
            card_controls.append(
                ft.Image(
                    src=note["image"],
                    max_height=320,
                    fit=ft.BoxFit.CONTAIN,
                    border_radius=8,
                )
            )

        if note.get("text"):
            card_controls.append(
                ft.Text(
                    note["text"],
                    size=15,
                    color=ft.Colors.BLACK_87,
                )
            )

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
                        f"У групі «{self.current_group['name']}» поки порожньо. Напишіть думку або вставте скріншот через Ctrl+V!",
                        color=ft.Colors.BLACK_54,
                        size=15,
                        text_align=ft.TextAlign.CENTER,
                    ),
                )
            )
        else:
            for note in filtered:
                self.feed_list.controls.append(self._build_note_bubble(note))

        if not initial and self.page:
            self.feed_list.update()