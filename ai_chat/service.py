import json
import time
import os
import shutil
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageGrab
from google import genai
from google.genai import types


class AIChatService:
    def __init__(
        self,
        history_path: str = "data/ai_history.json",
        media_dir: str = "data/ai_media",
    ):
        self.path = Path(history_path)
        self.media_dir = Path(media_dir)
        self._ensure_storage()


        api_key = os.environ.get("GEMINI_API_KEY")
        self.client = genai.Client(api_key=api_key) if api_key and "ВСТАВ_" not in api_key else None
        self.model_name = "gemini-3.8-flash"

    def _ensure_storage(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            self.save_history([])

    def load_history(self) -> list[dict]:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            self.save_history([])
            return []

    def save_history(self, messages: list[dict]):
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(messages, f, ensure_ascii=False, indent=4)

    def copy_image_file(self, source_path: str) -> str:
        src = Path(source_path)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        dest = self.media_dir / f"ai_{timestamp}{src.suffix.lower()}"
        shutil.copy2(src, dest)
        return str(dest)

    def save_clipboard_image(self) -> str | None:
        try:
            clip_data = ImageGrab.grabclipboard()
        except Exception:
            return None

        if isinstance(clip_data, Image.Image):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            dest = self.media_dir / f"ai_clip_{timestamp}.png"
            clip_data.save(dest, "PNG")
            return str(dest)

        if isinstance(clip_data, list):
            for item in clip_data:
                p = Path(item)
                if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"} and p.exists():
                    return self.copy_image_file(str(p))

        return None

    def ask_ai(self, prompt: str, image_path: str | None = None, history: list[dict] | None = None) -> str:
        """Відправляє запит із автоматичним повтором при тимчасовому перевантаженні (503)."""
        if not self.client:
            return (
                "⚠️ API-ключ не налаштовано.\n"
                "Отримай безкоштовний ключ у Google AI Studio та вкажи його в ai_chat/service.py "
                "або через змінну середовища GEMINI_API_KEY."
            )

        contents = []

        if history:
            recent = history[-6:]
            context_lines = []
            for msg in recent:
                role_label = "Користувач" if msg["role"] == "user" else "Асистент"
                if msg.get("text"):
                    context_lines.append(f"{role_label}: {msg['text']}")
            if context_lines:
                contents.append(
                    "Контекст попередньої розмови:\n" + "\n".join(context_lines) + "\n\nПоточний запит:"
                )

        if prompt:
            contents.append(prompt)

        if image_path and Path(image_path).exists():
            img = Image.open(image_path)
            contents.append(img)

       
        models_to_try = [self.model_name, "gemini-3.5-flash-lite"]
        try:
            for m in self.client.models.list():
                name = m.name.replace("models/", "")
                if "flash" in name and name not in models_to_try:
                    models_to_try.append(name)
        except Exception:
            pass
        
        last_error = None

        for model in models_to_try:
            for attempt in range(2):
                try:
                    response = self.client.models.generate_content(
                        model=model,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=(
                                "Ти вбудований ШІ-помічник у десктопному додатку-довіднику користувача. "
                                "Відповідай чітко, по суті, українською мовою. Використовуй Markdown для коду та списків."
                            ),
                            temperature=0.7,
                        ),
                    )
                    return response.text or "Порожня відповідь від моделі."
                except Exception as ex:
                    last_error = ex
                    err_str = str(ex)

                    if "503" in err_str or "UNAVAILABLE" in err_str:
                        time.sleep(2)
                        continue
                   
                    if "404" in err_str or "NOT_FOUND" in err_str:
                        break
                    return f"❌ Помилка запиту до ШІ: {ex}"

        return f"❌ Сервери ШІ тимчасово перевантажені. Спробуй за хвилину.\nДеталі: {last_error}"