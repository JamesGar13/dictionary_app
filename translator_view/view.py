import asyncio
import tkinter as tk
import flet as ft
from deep_translator import GoogleTranslator, MyMemoryTranslator
from .storage import DictionaryStorage

LANGUAGES = [
    ("Auto-detect", "auto"),
    ("Ukrainian", "uk"),
    ("English", "en"),
    # EU languages
    ("Bulgarian", "bg"),
    ("Czech", "cs"),
    ("Danish", "da"),
    ("German", "de"),
    ("Greek", "el"),
    ("Spanish", "es"),
    ("Estonian", "et"),
    ("Finnish", "fi"),
    ("French", "fr"),
    ("Irish", "ga"),
    ("Croatian", "hr"),
    ("Hungarian", "hu"),
    ("Italian", "it"),
    ("Lithuanian", "lt"),
    ("Latvian", "lv"),
    ("Maltese", "mt"),
    ("Dutch", "nl"),
    ("Polish", "pl"),
    ("Portuguese", "pt"),
    ("Romanian", "ro"),
    ("Slovak", "sk"),
    ("Slovenian", "sl"),
    ("Swedish", "sv"),
]

TARGET_LANGUAGES = [item for item in LANGUAGES if item[1] != "auto"]

MYMEMORY_LOCALE_MAP = {
    "uk": "uk-UA",
    "en": "en-GB",
    "bg": "bg-BG",
    "cs": "cs-CZ",
    "da": "da-DK",
    "de": "de-DE",
    "el": "el-GR",
    "es": "es-ES",
    "et": "et-EE",
    "fi": "fi-FI",
    "fr": "fr-FR",
    "ga": "ga-IE",
    "hr": "hr-HR",
    "hu": "hu-HU",
    "it": "it-IT",
    "lt": "lt-LT",
    "lv": "lv-LV",
    "mt": "mt-MT",
    "nl": "nl-NL",
    "pl": "pl-PL",
    "pt": "pt-PT",
    "ro": "ro-RO",
    "sk": "sk-SK",
    "sl": "sl-SI",
    "sv": "sv-SE",
}

class TranslatorView(ft.Container):
    def __init__(self, width: int = 880, height: int = 600):
        super().__init__(
            width=width,
            height=height,
            padding=14,
            bgcolor="#80FFF7",
            border_radius=12,
        )
        self.storage = DictionaryStorage(file_path="data/translations.json")
        self._translate_task: asyncio.Task | None = None
        self._cache: dict[tuple[str, str, str], tuple[str, str]] = {}
        self._cooldown_until: float = 0.0

        self.source_lang_dd = ft.Dropdown(
            value="en",
            width=185,
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
            options=[ft.dropdown.Option(key=code, text=name) for name, code in LANGUAGES],
            on_select=self._on_lang_or_text_changed,
        )

        self.target_lang_dd = ft.Dropdown(
            value="uk",
            width=185,
            bgcolor=ft.Colors.WHITE,
            border_radius=8,
            options=[ft.dropdown.Option(key=code, text=name) for name, code in TARGET_LANGUAGES],
            on_select=self._on_lang_or_text_changed,
        )

        self.swap_btn = ft.IconButton(
            icon=ft.Icons.SWAP_HORIZ_ROUNDED,
            tooltip="Поміняти мови місцями",
            icon_color="#8088FF",
            on_click=self._swap_languages,
        )

        self.source_input = ft.TextField(
            hint_text="Введіть слово або текст для перекладу...",
            multiline=True,
            min_lines=5,
            max_lines=6,
            bgcolor=ft.Colors.WHITE,
            border=ft.OutlineInputBorder(border_radius=10),
            on_change=self._on_lang_or_text_changed,
            on_submit=self._on_manual_translate,
        )

        self.translation_output = ft.TextField(
            hint_text="Тут з'явиться переклад...",
            multiline=True,
            min_lines=5,
            max_lines=6,
            read_only=True,
            bgcolor="#F4F7FF",
            border=ft.OutlineInputBorder(border_radius=10),
        )

        self.status_text = ft.Text(
            "Готово до перекладу",
            size=12,
            color=ft.Colors.BLACK_54,
            expand=True,
        )

        self.saved_list = ft.ListView(
            expand=True,
            spacing=6,
        )

        top_translator_card = ft.Container(
            padding=12,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=6,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    self.source_lang_dd,
                                    self.swap_btn,
                                    self.target_lang_dd,
                                ],
                            ),
                            ft.Row(
                                spacing=8,
                                controls=[
                                    ft.Button(
                                        content="Перекласти",
                                        height=38,
                                        on_click=self._on_manual_translate,
                                        style=ft.ButtonStyle(
                                            bgcolor="#80C8FF",
                                            color=ft.Colors.BLACK,
                                            shape=ft.RoundedRectangleBorder(radius=8),
                                        ),
                                    ),
                                    ft.Button(
                                        content="Зберегти в JSON",
                                        height=38,
                                        on_click=self._save_current_word,
                                        style=ft.ButtonStyle(
                                            bgcolor="#80FFB7",
                                            color=ft.Colors.BLACK,
                                            shape=ft.RoundedRectangleBorder(radius=8),
                                        ),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=12,
                        controls=[
                            ft.Column(
                                expand=True,
                                spacing=4,
                                controls=[
                                    self.source_input,
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.END,
                                        controls=[
                                            ft.TextButton(
                                                content="Очистити",
                                                on_click=self._clear_text,
                                            )
                                        ],
                                    ),
                                ],
                            ),
                            ft.Column(
                                expand=True,
                                spacing=4,
                                controls=[
                                    self.translation_output,
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.END,
                                        controls=[
                                            ft.TextButton(
                                                content="Копіювати переклад",
                                                on_click=self._copy_translation,
                                            )
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    self.status_text,
                ],
            ),
        )

        saved_words_card = ft.Container(
            expand=True,
            padding=12,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Icon(ft.Icons.BOOKMARK_ADDED_ROUNDED, color="#8088FF", size=20),
                            ft.Text(
                                "Збережені слова (data/translations.json)",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.BLACK_87,
                            ),
                        ],
                    ),
                    ft.Divider(height=2, color=ft.Colors.BLACK_26),
                    self.saved_list,
                ],
            ),
        )

        self.content = ft.Column(
            spacing=12,
            controls=[top_translator_card, saved_words_card],
        )

        self._render_saved_words()

    def _safe_update(self):
        if self.page is not None:
            self.update()

    @staticmethod
    def _is_rate_limit_error(err_msg: str) -> bool:
        low = err_msg.lower()
        return any(
            token in low
            for token in (
                "too many requests",
                "server error",
                "429",
                "503",
                "rate limit",
                "requests per second",
            )
        )

    def _translate_sync(self, text: str, src: str, dst: str) -> tuple[str, str]:
        """Повертає (переклад, назва_сервісу)."""
        try:
            res = GoogleTranslator(source=src, target=dst).translate(text)
            if res:
                return res, "Google"
        except Exception as ex:
            err_msg = str(ex)
            if self._is_rate_limit_error(err_msg) and src != "auto":
                mm_src = MYMEMORY_LOCALE_MAP.get(src, src)
                mm_dst = MYMEMORY_LOCALE_MAP.get(dst, dst)
                fallback_res = MyMemoryTranslator(source=mm_src, target=mm_dst).translate(text)
                if fallback_res:
                    return fallback_res, "MyMemory"
            raise

        raise RuntimeError("Порожня відповідь перекладача.")

    def _on_lang_or_text_changed(self, _=None):
        text = (self.source_input.value or "").strip()
        if not text:
            self.translation_output.value = ""
            self.status_text.value = "Готово до перекладу"
            self._safe_update()
            return

        if self.page is None:
            return

        if self._translate_task and not self._translate_task.done():
            self._translate_task.cancel()

        self._translate_task = self.page.run_task(self._debounced_translate, text)

    async def _debounced_translate(self, text: str):
        try:
            await asyncio.sleep(1.3)
            await self._run_translation(text)
        except asyncio.CancelledError:
            pass

    def _on_manual_translate(self, _=None):
        text = (self.source_input.value or "").strip()
        if not text or self.page is None:
            return
        if self._translate_task and not self._translate_task.done():
            self._translate_task.cancel()
        self._translate_task = self.page.run_task(self._run_translation, text)

    async def _run_translation(self, text: str):
        loop = asyncio.get_running_loop()
        now = loop.time()
        if now < self._cooldown_until:
            wait_sec = round(self._cooldown_until - now, 1)
            self.status_text.value = f"Ліміт запитів. Пауза {wait_sec} сек — спробуй пізніше."
            self._safe_update()
            return

        src = self.source_lang_dd.value or "auto"
        dst = self.target_lang_dd.value or "uk"
        cache_key = (text, src, dst)

        if cache_key in self._cache:
            cached_text, provider = self._cache[cache_key]
            self.translation_output.value = cached_text
            self.status_text.value = f"З кешу [{provider}] ({src.upper()} → {dst.upper()})"
            self._safe_update()
            return

        self.status_text.value = "Перекладаю..."
        self._safe_update()

        try:
            result, provider = await asyncio.to_thread(self._translate_sync, text, src, dst)
            self.translation_output.value = result
            self._cache[cache_key] = (result, provider)
            self.status_text.value = f"Перекладено через {provider} ({src.upper()} → {dst.upper()})"
        except Exception as ex:
            err_msg = str(ex)
            if self._is_rate_limit_error(err_msg):
                self._cooldown_until = loop.time() + 15.0
                self.status_text.value = "Ліміт запитів Google. Пауза 15 сек — спробуй пізніше."
            else:
                self.status_text.value = f"Помилка перекладу: {ex}"
        self._safe_update()

    def _swap_languages(self, _):
        src = self.source_lang_dd.value
        dst = self.target_lang_dd.value
        if src == "auto":
            self.status_text.value = "Неможливо поставити «Автовизначення» мовою перекладу"
            self._safe_update()
            return

        self.source_lang_dd.value = dst
        self.target_lang_dd.value = src

        current_trans = (self.translation_output.value or "").strip()
        if current_trans:
            self.source_input.value = current_trans
            self.translation_output.value = ""

        self._safe_update()
        self._on_lang_or_text_changed()

    def _clear_text(self, _):
        self.source_input.value = ""
        self.translation_output.value = ""
        self.status_text.value = "Очищено"
        self._safe_update()

    def _copy_translation(self, _):
        text = (self.translation_output.value or "").strip()
        if not text:
            return
        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()
        self.status_text.value = "Переклад скопійовано в буфер обміну"
        self._safe_update()

    def _save_current_word(self, _):
        src = (self.source_input.value or "").strip()
        dst = (self.translation_output.value or "").strip()
        src_lang = self.source_lang_dd.value or "auto"
        dst_lang = self.target_lang_dd.value or "uk"

        ok, msg = self.storage.add_word(src, dst, src_lang, dst_lang)
        self.status_text.value = msg
        if ok:
            self._render_saved_words()
        self._safe_update()

    def _delete_saved_word(self, word_id: int):
        self.storage.delete_word(word_id)
        self._render_saved_words()
        self._safe_update()

    def _render_saved_words(self):
        self.saved_list.controls.clear()
        words = self.storage.load_words()

        if not words:
            self.saved_list.controls.append(
                ft.Text(
                    "Поки що немає збережених слів. Натисніть «Зберегти в JSON» після перекладу.",
                    size=12,
                    color=ft.Colors.BLACK_54,
                )
            )
            return

        for item in words:
            pair_badge = f"{item.get('source_lang', '').upper()} → {item.get('target_lang', '').upper()}"
            row = ft.Container(
                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                bgcolor=ft.Colors.GREY_100,
                border_radius=8,
                content=ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=6, vertical=2),
                            bgcolor="#80C8FF",
                            border_radius=6,
                            content=ft.Text(pair_badge, size=11, weight=ft.FontWeight.BOLD),
                        ),
                        ft.Text(
                            f"{item.get('source', '')}  —  {item.get('translation', '')}",
                            size=13,
                            weight=ft.FontWeight.W_500,
                            expand=True,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            icon_size=18,
                            icon_color=ft.Colors.RED_400,
                            tooltip="Видалити зі словничка",
                            on_click=lambda _, wid=item["id"]: self._delete_saved_word(wid),
                        ),
                    ],
                ),
            )
            self.saved_list.controls.append(row)