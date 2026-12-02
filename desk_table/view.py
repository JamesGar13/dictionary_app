import flet as ft
from .storage import DeskStorage

COLUMNS_CONFIG = [
    ("to_do", "To Do", "#FFB780"),
    ("in_progress", "In Progress", "#80C8FF"),
    ("review", "Review", "#8088FF"),
    ("completed", "Completed", "#80FFB7"),
]


class DeskTableView(ft.Container):
    def __init__(self, width: int = 1000, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=15,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.storage = DeskStorage()
        self.data = self.storage.load_data()
        self.current_desk_idx = 0

        # Елементи керування дошками
        self.desk_dropdown = ft.Dropdown(
            width=260,
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
            on_select=self._on_desk_change,
        )
        self.new_desk_input = ft.TextField(
            hint_text="Назва нової дошки...",
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
            expand=True,
            on_submit=self._create_desk,
        )
        self.delete_desk_btn = ft.IconButton(
            icon=ft.Icons.DELETE_FOREVER,
            icon_color=ft.Colors.RED_500,
            tooltip="Видалити поточну дошку",
            on_click=self._delete_current_desk,
        )

        # Елементи додавання завдань
        self.new_task_input = ft.TextField(
            hint_text="Нове завдання для поточної дошки...",
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
            expand=True,
            on_submit=self._add_task,
        )
        self.columns_row = ft.Row(spacing=12, expand=True)

        self.content = ft.Column(
            spacing=10,
            controls=[
                # Рядок 1: Вибір та створення дошки
                ft.Row(
                    controls=[
                        self.desk_dropdown,
                        self.delete_desk_btn,
                        ft.VerticalDivider(width=10),
                        self.new_desk_input,
                        ft.Button(
                            content="Створити дошку",
                            height=48,
                            on_click=self._create_desk,
                            style=ft.ButtonStyle(
                                bgcolor="#80FFB7",
                                color=ft.Colors.BLACK,
                                shape=ft.RoundedRectangleBorder(radius=8),
                            ),
                        ),
                    ]
                ),
                ft.Divider(height=4, color=ft.Colors.BLACK_26),
                # Рядок 2: Додавання завдання в активну дошку
                ft.Row(
                    controls=[
                        self.new_task_input,
                        ft.Button(
                            content="Додати в To Do",
                            height=48,
                            on_click=self._add_task,
                            style=ft.ButtonStyle(
                                bgcolor="#8088FF",
                                color=ft.Colors.WHITE,
                                shape=ft.RoundedRectangleBorder(radius=8),
                            ),
                        ),
                    ]
                ),
                # Рядок 3: Колонки завдань
                self.columns_row,
            ],
        )

        self._sync_dropdown(initial=True)
        self._render_columns(initial=True)

    @property
    def current_desk(self) -> dict:
        return self.data["desks"][self.current_desk_idx]

    def _sync_dropdown(self, initial: bool = False):
        self.desk_dropdown.options = [
            ft.dropdown.Option(key=str(idx), text=desk["name"])
            for idx, desk in enumerate(self.data["desks"])
        ]
        self.desk_dropdown.value = str(self.current_desk_idx)
        # Забороняємо видаляти останню дошку, щоб завжди лишалася хоча б одна
        self.delete_desk_btn.disabled = len(self.data["desks"]) <= 1
        if not initial:
            self.desk_dropdown.update()
            self.delete_desk_btn.update()

    def _on_desk_change(self, e):
        if e.control.value is not None:
            self.current_desk_idx = int(e.control.value)
            self._render_columns()

    def _create_desk(self, _):
        name = self.new_desk_input.value.strip()
        if not name:
            return
        new_desk = {
            "name": name,
            "to_do": [],
            "in_progress": [],
            "review": [],
            "completed": [],
        }
        self.data["desks"].append(new_desk)
        self.current_desk_idx = len(self.data["desks"]) - 1
        self.new_desk_input.value = ""
        self.storage.save_data(self.data)
        self._sync_dropdown()
        self._render_columns()
        self.new_desk_input.update()

    def _delete_current_desk(self, _):
        if len(self.data["desks"]) <= 1:
            return
        self.data["desks"].pop(self.current_desk_idx)
        self.current_desk_idx = max(0, self.current_desk_idx - 1)
        self.storage.save_data(self.data)
        self._sync_dropdown()
        self._render_columns()

    def _save_and_refresh(self):
        self.storage.save_data(self.data)
        self._render_columns()

    def _add_task(self, _):
        text = self.new_task_input.value.strip()
        if not text:
            return
        self.current_desk["to_do"].append(text)
        self.new_task_input.value = ""
        self._save_and_refresh()

    def _move_task(self, from_col: str, to_col: str, index: int):
        task = self.current_desk[from_col].pop(index)
        self.current_desk[to_col].append(task)
        self._save_and_refresh()

    def _delete_task(self, col: str, index: int):
        self.current_desk[col].pop(index)
        self._save_and_refresh()

    def _build_task_card(self, col_key: str, col_idx: int, task_idx: int, text: str) -> ft.Container:
        col_keys = [c[0] for c in COLUMNS_CONFIG]
        actions = []

        if col_idx > 0:
            prev_col = col_keys[col_idx - 1]
            actions.append(
                ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    icon_size=16,
                    tooltip="Назад",
                    on_click=lambda _, fc=col_key, tc=prev_col, i=task_idx: self._move_task(fc, tc, i),
                )
            )

        if col_idx < len(col_keys) - 1:
            next_col = col_keys[col_idx + 1]
            actions.append(
                ft.IconButton(
                    icon=ft.Icons.ARROW_FORWARD,
                    icon_size=16,
                    tooltip="Далі",
                    on_click=lambda _, fc=col_key, tc=next_col, i=task_idx: self._move_task(fc, tc, i),
                )
            )

        actions.append(
            ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_size=16,
                icon_color=ft.Colors.RED_400,
                tooltip="Видалити",
                on_click=lambda _, c=col_key, i=task_idx: self._delete_task(c, i),
            )
        )

        return ft.Container(
            padding=10,
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Text(text, size=14, weight=ft.FontWeight.W_500),
                    ft.Row(spacing=0, alignment=ft.MainAxisAlignment.END, controls=actions),
                ],
            ),
        )

    def _render_columns(self, initial: bool = False):
        self.columns_row.controls.clear()

        for col_idx, (col_key, title, header_color) in enumerate(COLUMNS_CONFIG):
            tasks = self.current_desk.get(col_key, [])
            cards = [
                self._build_task_card(col_key, col_idx, idx, task_text)
                for idx, task_text in enumerate(tasks)
            ]

            column_box = ft.Container(
                expand=True,
                padding=10,
                bgcolor=ft.Colors.WHITE_60 if hasattr(ft.Colors, "WHITE_60") else ft.Colors.WHITE,
                border_radius=10,
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Container(
                            padding=8,
                            bgcolor=header_color,
                            border_radius=6,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(f"{title} ({len(tasks)})", weight=ft.FontWeight.BOLD),
                        ),
                        ft.Column(
                            controls=cards,
                            spacing=8,
                            scroll=ft.ScrollMode.AUTO,
                            expand=True,
                        ),
                    ],
                ),
            )
            self.columns_row.controls.append(column_box)

        if not initial:
            self.update()