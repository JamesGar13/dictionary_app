from datetime import datetime
from pathlib import Path
import json

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from PIL import Image as PILImage


def _register_cyrillic_font() -> tuple[str, str]:
    """Реєструє системний шрифт із підтримкою кирилиці для ReportLab."""
    font_candidates = [
        ("AppFont", "AppFontBold", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        ("AppFont", "AppFontBold", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        ("AppFont", "AppFontBold", r"C:\Windows\Fonts\DejaVuSans.ttf", r"C:\Windows\Fonts\DejaVuSans-Bold.ttf"),
    ]
    for reg_name, bold_name, reg_path, bold_path in font_candidates:
        if Path(reg_path).exists():
            if reg_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(reg_name, reg_path))
            if Path(bold_path).exists() and bold_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(bold_name, bold_path))
            else:
                bold_name = reg_name
            return reg_name, bold_name
    return "Helvetica", "Helvetica-Bold"


def _escape_html(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


class ReferenceExporter:
    """Експортує нотатки (окрему групу або весь довідник) у DOCX та PDF."""

    @staticmethod
    def export_groups_to_docx(groups: list[dict], output_path: str, title: str = "Довідник — Нотатки"):
        doc = Document()

        # Головний заголовок
        heading = doc.add_heading(title, level=0)
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0x2B, 0x3A, 0x67)

        meta = doc.add_paragraph(f"Експортовано: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
        meta.runs[0].font.size = Pt(10)
        meta.runs[0].font.color.rgb = RGBColor(0x66, 0x66, 0x66)

        for group in groups:
            doc.add_heading(f"Розділ: {group.get('name', 'Без назви')}", level=1)
            notes = group.get("notes", [])

            if not notes:
                empty_p = doc.add_paragraph("У цій групі поки немає записів.")
                empty_p.runs[0].italic = True
                continue

            for idx, note in enumerate(notes, start=1):
                created_at = note.get("created_at", "")
                header_p = doc.add_paragraph()
                r_num = header_p.add_run(f"#{idx}  ")
                r_num.bold = True
                r_num.font.size = Pt(11)
                r_num.font.color.rgb = RGBColor(0x5B, 0x63, 0xD3)

                if created_at:
                    r_date = header_p.add_run(f"({created_at})")
                    r_date.font.size = Pt(9)
                    r_date.font.color.rgb = RGBColor(0x77, 0x77, 0x77)

                text = (note.get("text") or "").strip()
                if text:
                    p = doc.add_paragraph(text)
                    p.paragraph_format.space_after = Pt(6)
                    for run in p.runs:
                        run.font.size = Pt(11)

                img_path = note.get("image")
                if img_path and Path(img_path).exists():
                    try:
                        doc.add_picture(str(img_path), width=Inches(5.2))
                    except Exception as ex:
                        doc.add_paragraph(f"[Не вдалося вставити зображення: {ex}]")

                doc.add_paragraph("―" * 40)

        doc.save(output_path)

    @staticmethod
    def export_groups_to_pdf(groups: list[dict], output_path: str, title: str = "Довідник — Нотатки"):
        font_reg, font_bold = _register_cyrillic_font()

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
        )

        base_styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DocTitle",
            parent=base_styles["Title"],
            fontName=font_bold,
            fontSize=20,
            textColor=colors.HexColor("#2B3A67"),
            spaceAfter=6,
        )
        meta_style = ParagraphStyle(
            "DocMeta",
            parent=base_styles["Normal"],
            fontName=font_reg,
            fontSize=9,
            textColor=colors.HexColor("#666666"),
            spaceAfter=14,
        )
        group_style = ParagraphStyle(
            "GroupHeader",
            parent=base_styles["Heading1"],
            fontName=font_bold,
            fontSize=14,
            textColor=colors.HexColor("#4A55A2"),
            spaceBefore=12,
            spaceAfter=8,
        )
        note_meta_style = ParagraphStyle(
            "NoteMeta",
            parent=base_styles["Normal"],
            fontName=font_bold,
            fontSize=9,
            textColor=colors.HexColor("#5B63D3"),
            spaceBefore=6,
            spaceAfter=3,
        )
        body_style = ParagraphStyle(
            "NoteBody",
            parent=base_styles["Normal"],
            fontName=font_reg,
            fontSize=11,
            leading=15,
            textColor=colors.HexColor("#1F2937"),
            spaceAfter=8,
        )

        story = [
            Paragraph(_escape_html(title), title_style),
            Paragraph(f"Експортовано: {datetime.now().strftime('%d.%m.%Y %H:%M')}", meta_style),
        ]

        max_img_width = 165 * mm
        max_img_height = 110 * mm

        for group in groups:
            story.append(Paragraph(_escape_html(f"Розділ: {group.get('name', 'Без назви')}"), group_style))
            notes = group.get("notes", [])

            if not notes:
                story.append(Paragraph("<i>У цій групі поки немає записів.</i>", body_style))
                continue

            for idx, note in enumerate(notes, start=1):
                created_at = note.get("created_at", "")
                header_txt = f"#{idx}" + (f" • {created_at}" if created_at else "")
                story.append(Paragraph(_escape_html(header_txt), note_meta_style))

                text = (note.get("text") or "").strip()
                if text:
                    story.append(Paragraph(_escape_html(text), body_style))

                img_path = note.get("image")
                if img_path and Path(img_path).exists():
                    try:
                        with PILImage.open(img_path) as im:
                            w_px, h_px = im.size
                        aspect = h_px / float(w_px) if w_px else 1.0
                        disp_w = max_img_width
                        disp_h = disp_w * aspect
                        if disp_h > max_img_height:
                            disp_h = max_img_height
                            disp_w = disp_h / aspect
                        story.append(RLImage(str(img_path), width=disp_w, height=disp_h))
                        story.append(Spacer(1, 6))
                    except Exception:
                        pass

                story.append(Spacer(1, 6))

        doc.build(story)

    @classmethod
    def export_full_handbook_docx(cls, output_path: str):
        """Збирає в один DOCX усі групи нотаток + задачі + словник перекладів."""
        notes_data = cls._safe_read_json("data/notes.json", {"groups": []})
        groups = notes_data.get("groups", []) if isinstance(notes_data, dict) else []
        cls.export_groups_to_docx(groups, output_path, title="Повний експорт довідника")

        # Додаємо задачі та словник у кінець того ж документа
        doc = Document(output_path)

        tasks_data = cls._safe_read_json("data/tasks.json", {"desks": []})
        desks = tasks_data.get("desks", []) if isinstance(tasks_data, dict) else []
        if desks:
            doc.add_page_break()
            doc.add_heading("Дошка завдань (Tasks)", level=1)
            for idx, desk in enumerate(desks, start=1):
                doc.add_heading(f"Дошка #{idx}", level=2)
                for col_key, col_label in [
                    ("to_do", "To Do"),
                    ("in_progress", "In Progress"),
                    ("review", "Review"),
                    ("completed", "Completed"),
                ]:
                    items = desk.get(col_key, [])
                    p = doc.add_paragraph()
                    p.add_run(f"{col_label}: ").bold = True
                    p.add_run(", ".join(items) if items else "—")

        dict_data = cls._safe_read_json("data/dictionary.json", [])
        if isinstance(dict_data, list) and dict_data:
            doc.add_page_break()
            doc.add_heading("Збережений словник (Translator)", level=1)
            for item in dict_data:
                src = item.get("source_text") or item.get("word") or ""
                trg = item.get("translated_text") or item.get("translation") or ""
                if src or trg:
                    p = doc.add_paragraph(style="List Bullet")
                    p.add_run(str(src)).bold = True
                    p.add_run(f" — {trg}")

        doc.save(output_path)

    @staticmethod
    def _safe_read_json(path_str: str, default):
        p = Path(path_str)
        if not p.exists():
            return default
        try:
            with p.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default