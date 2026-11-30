"""Literal-text audit PDF, embedded open fonts and explicit unsupported codepoints."""
import json
import unicodedata
from functools import lru_cache
from pathlib import Path
from threading import Lock

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

_font_lock = Lock()


@lru_cache(maxsize=1)
def fonts():
    # Registration is process-global; concurrent downloads share immutable faces.
    with _font_lock:
        root = Path(__file__).resolve().parents[1] / "assets" / "audit_fonts"
        result = []
        for name, filename in (("AuditLatin", "NotoSans-Regular.ttf"),
                               ("AuditArabic", "Amiri-Regular.ttf"),
                               ("AuditCJK", "NotoSansCJK-Regular.ttf")):
            face = TTFont(name, str(root / filename))
            pdfmetrics.registerFont(face)
            result.append((name, face.face.charToGlyph))
        return result


@lru_cache(maxsize=65536)
def font_for(char):
    return next((name for name, cmap in fonts() if ord(char) in cmap), None)


def visible_text(value):
    """No invisible controls or silent missing glyphs; CSV retains canonical text."""
    result = []
    for char in str(value):
        if char == "\n": result.append(char)
        elif char == "\t": result.append("    ")
        elif unicodedata.category(char).startswith("C") or not font_for(char):
            result.append(f"[U+{ord(char):04X}]")
        else: result.append(char)
    return "".join(result)


def visual_line(value):
    import arabic_reshaper
    from bidi.algorithm import get_display
    # Retain diacritics; reposition them for the subsequent bidi reversal.
    reshaper = arabic_reshaper.ArabicReshaper(configuration={
        "delete_harakat": False, "shift_harakat_position": True})
    return get_display(reshaper.reshape(value))


def runs(text):
    current = ""; selected = None
    for char in text:
        name = font_for(char)
        if name != selected and current:
            yield selected, current; current = ""
        selected = name; current += char
    if current: yield selected, current


def line_width(text, size):
    return sum(pdfmetrics.stringWidth(value, name, size) for name, value in runs(text))


def lines(text, width, size):
    # Bound layout work per line, including unbroken JSON/URLs. Shape after wrapping.
    for paragraph in visible_text(text).split("\n"):
        current = ""; used = 0
        for char in paragraph:
            char_width = pdfmetrics.stringWidth(char, font_for(char), size)
            if current and (len(current) >= 100 or used + char_width > width):
                yield visual_line(current); current = ""; used = 0
            current += char; used += char_width
        yield visual_line(current)


def write_pdf(rows, stream, serialize):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.pagesizes import A4
    canvas = Canvas(stream, pagesize=A4, pageCompression=1)
    canvas.setTitle("MyHR audit log")
    width, height = A4; margin = 42; y = height-margin; page = 1; count = 0

    def footer():
        canvas.setFont("AuditLatin", 8)
        canvas.drawString(margin, 24, f"MyHR audit log | UTC | Page {page}")

    def draw(text, size=9):
        nonlocal y, page
        for line in lines(text, width-2*margin, size):
            if y < margin+16:
                footer(); canvas.showPage(); page += 1; y = height-margin
            x = margin
            for name, value in runs(line):
                canvas.setFont(name, size); canvas.drawString(x, y, value)
                x += pdfmetrics.stringWidth(value, name, size)
            y -= size*1.6

    fonts(); draw("MyHR audit log", 17)
    draw("Embedded Latin, Arabic and CJK fonts. Unsupported characters appear as [U+XXXX].", 8)
    for row in rows:
        item = serialize(row, True); count += 1; y -= 8
        draw(f'{item["timestamp"]} | {item["actor"]} | {item["action"]}', 10)
        for label, value in (("Target", f'{item["target_table"]} #{item["target_id"]}'),
                             ("Details", item["description"]),
                             ("Before", json.dumps(item["before"], ensure_ascii=False)),
                             ("After", json.dumps(item["after"], ensure_ascii=False))):
            draw(f"{label}: {value}")
    if not count: draw("No matching events.")
    footer(); canvas.save()
    return count
