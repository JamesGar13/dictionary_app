import json
from datetime import datetime
from pathlib import Path


class DictionaryStorage:
    def __init__(self, file_path: str = "data/translations.json"):
        self.path = Path(file_path)
        self._ensure_file()

    def _ensure_file(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_words([])

    def load_words(self) -> list[dict]:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            self.save_words([])
            return []

    def save_words(self, words: list[dict]):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False, indent=4)

    def add_word(
        self,
        source_text: str,
        translated_text: str,
        source_lang: str,
        target_lang: str,
    ) -> tuple[bool, str]:
        src = source_text.strip()
        dst = translated_text.strip()
        if not src or not dst:
            return False, "Немає тексту для збереження."

        words = self.load_words()

        # Перевіряємо, чи вже є таке слово в такому ж напрямку
        for item in words:
            if (
                item.get("source", "").lower() == src.lower()
                and item.get("source_lang") == source_lang
                and item.get("target_lang") == target_lang
            ):
                return False, "Це слово вже є у словничку."

        entry = {
            "id": int(datetime.now().timestamp() * 1000),
            "source": src,
            "translation": dst,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        words.insert(0, entry)
        self.save_words(words)
        return True, "Збережено в translations.json!"

    def delete_word(self, word_id: int):
        words = [w for w in self.load_words() if w.get("id") != word_id]
        self.save_words(words)