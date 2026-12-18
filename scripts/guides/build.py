"""Convert a MyHR guide's Markdown source to an editable Word document."""

import argparse
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import re
import unicodedata
from urllib.parse import unquote
from zipfile import ZipFile

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.shared import Mm, Pt, RGBColor
from lxml import etree
from PIL import Image


INK = "17212B"
SECONDARY = "495663"
ACCENT = "007469"
RULE = "DDE6E5"
SURFACE = "F1F6F5"
SVG_EXTENSION = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
SVG_NAMESPACE = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
HEADING = re.compile(r"^(#{1,4})\s+(.+)$")
LIST = re.compile(r"^(?:([-*])|(\d+)\.)\s+(.+)$")
PICTURE = re.compile(r"^!\[([^]]+)\]\((.+)\)$")
TOKEN = re.compile(r"(\[[^]]+\]\([^)]+\)|`[^`]+`|\*\*[^*]+\*\*|(?<!\*)\*[^*]+\*)")


def element(tag, **attributes):
    node = OxmlElement(tag)
    for key, value in attributes.items():
        node.set(qn(key), str(value))
    return node


def slug(value):
    plain = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def style(doc, name, size, color, *, bold=False, font="Aptos"):
    if name not in doc.styles:
        doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    selected = doc.styles[name]
    selected.font.name = font
    selected.font.size = Pt(size)
    selected.font.color.rgb = RGBColor.from_string(color)
    selected.font.bold = bold
    properties = selected.element.get_or_add_rPr()
    fonts = properties.rFonts
    for attribute in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn(f"w:{attribute}"), None)
    return selected.paragraph_format


def configure(doc, title, edition):
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.top_margin, section.bottom_margin = Mm(23), Mm(21)
    section.left_margin = section.right_margin = Mm(24)
    section.footer_distance = Mm(10)

    normal = style(doc, "Normal", 11, INK)
    normal.line_spacing = 1.15
    normal.space_after = Pt(7)
    normal.keep_together = True
    for name, size, before, after in (
        ("Title", 36, 0, 9),
        ("Heading 1", 25, 18, 8),
        ("Heading 2", 16, 13, 5),
        ("Heading 3", 12, 9, 4),
    ):
        fmt = style(doc, name, size, INK, bold=True)
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.keep_with_next = True
        props = doc.styles[name].element.get_or_add_pPr()
        border = props.find(qn("w:pBdr"))
        if border is not None:
            props.remove(border)
    intro = style(doc, "Guide Intro", 14, SECONDARY)
    intro.space_after = Pt(17)
    intro.line_spacing = 1.15
    edition_style = style(doc, "Guide Edition", 10, ACCENT, bold=True)
    edition_style.space_after = Pt(15)
    edition_style.keep_with_next = True
    contents_label = style(doc, "Guide Contents Label", 14, INK, bold=True)
    contents_label.space_before = Pt(8)
    contents_label.keep_with_next = True
    contents = style(doc, "Guide Contents", 11, ACCENT)
    contents.space_after = Pt(4)
    code = style(doc, "Guide Code", 9.5, INK, font="Consolas")
    code.space_before, code.space_after = Pt(7), Pt(10)
    code.line_spacing = 1.1
    code.left_indent, code.right_indent = Mm(3), Mm(3)
    image = style(doc, "Guide Figure", 10, INK)
    image.space_before, image.space_after = Pt(8), Pt(0)
    image.keep_with_next = True
    image.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption = style(doc, "Caption", 9.5, SECONDARY)
    caption.space_before, caption.space_after = Pt(4), Pt(9)
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.keep_with_next = False
    for name in ("List Bullet", "List Number"):
        fmt = style(doc, name, 11, INK)
        fmt.space_after = Pt(5)
        fmt.line_spacing = 1.13
    foot = style(doc, "Footer", 9, SECONDARY)
    foot.space_after = Pt(0)
    foot.tab_stops.clear_all()
    footer = section.footer.paragraphs[0]
    footer.paragraph_format.tab_stops.add_tab_stop(Mm(162), WD_TAB_ALIGNMENT.RIGHT)
    footer.add_run(f"{title}  /  {edition}\t")
    field = element("w:fldSimple", **{"w:instr": "PAGE"})
    footer._p.append(field)
    now = datetime.now(timezone.utc)
    props = doc.core_properties
    props.title, props.subject = title, f"MyHR documentation {edition}"
    props.author = props.last_modified_by = "MyHR"
    props.created = props.modified = now
    props.comments = ""


def add_link(paragraph, text, target, anchors):
    link = element("w:hyperlink")
    if target.startswith("#"):
        key = slug(unquote(target[1:]))
        if key not in anchors:
            raise ValueError(f"No heading for link {target!r}")
        link.set(qn("w:anchor"), anchors[key])
    else:
        if not target.lower().startswith(("https://", "http://", "mailto:")):
            raise ValueError(f"Use an absolute URL or document heading for link {target!r}")
        rel = paragraph.part.relate_to(target, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        link.set(qn("r:id"), rel)
    properties = element("w:rPr")
    properties.append(element("w:color", **{"w:val": ACCENT}))
    properties.append(element("w:u", **{"w:val": "single"}))
    run = element("w:r")
    run.append(properties)
    label = element("w:t")
    label.text = text
    run.append(label)
    link.append(run)
    paragraph._p.append(link)


def inline(paragraph, value, anchors):
    for part in TOKEN.split(value):
        if not part:
            continue
        if part[0] == "[" and "](" in part and part.endswith(")"):
            label, address = part[1:-1].split("](", 1)
            add_link(paragraph, label, address, anchors)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(10.5)
        elif part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*"):
            paragraph.add_run(part[1:-1]).italic = True
        else:
            paragraph.add_run(part)


def add_number(paragraph, doc, num_id, start=1):
    numbering = doc.part.numbering_part.element
    if num_id is None:
        definitions = numbering.findall(qn("w:num"))
        num_id = max(int(item.get(qn("w:numId"))) for item in definitions) + 1
        base = doc.styles["List Number"].element.get_or_add_pPr().numPr.numId.val
        base_definition = next(item for item in definitions if int(item.get(qn("w:numId"))) == base)
        abstract = base_definition.find(qn("w:abstractNumId")).get(qn("w:val"))
        new = element("w:num", **{"w:numId": num_id})
        new.append(element("w:abstractNumId", **{"w:val": abstract}))
        override = element("w:lvlOverride", **{"w:ilvl": 0})
        override.append(element("w:startOverride", **{"w:val": start}))
        new.append(override)
        numbering.append(new)
    number = paragraph._p.get_or_add_pPr().get_or_add_numPr()
    number.get_or_add_numId().val = num_id
    number.get_or_add_ilvl().val = 0
    return num_id


def shade(properties, fill=SURFACE):
    properties.append(element("w:shd", **{"w:fill": fill, "w:val": "clear"}))


def draw_picture(doc, path, caption, anchors):
    paragraph = doc.add_paragraph(style="Guide Figure")
    svg = path.suffix.lower() == ".svg"
    if svg:
        import pymupdf

        payload = path.read_bytes()
        with pymupdf.open(stream=payload, filetype="svg") as graphic:
            page = graphic[0]
            scale = max(1.0, 1900 / page.rect.width)
            preview = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            width, height = preview.width, preview.height
            image = BytesIO(preview.tobytes("png"))
    else:
        with Image.open(path) as graphic:
            width, height = graphic.size
        image = str(path)
    width_mm = min(162, 146 * width / height)
    if svg and height / width > 0.85:
        width_mm = min(width_mm, 120)
    if not svg and width / (width_mm / 25.4) < 150:
        raise ValueError(f"{path.name} falls below 150 pixels per inch at its print size")
    shape = paragraph.add_run().add_picture(image, width=Mm(width_mm))
    shape._inline.docPr.set("descr", caption)
    if svg:
        part = paragraph.part
        name = part.package.next_partname("/word/media/diagram%d.svg")
        svg_part = Part(PackURI(name), "image/svg+xml", payload, part.package)
        rel = part.relate_to(svg_part, RELATIONSHIP_TYPE.IMAGE)
        blip = shape._inline.graphic.graphicData.pic.blipFill.blip
        extensions = etree.SubElement(blip, qn("a:extLst"))
        svg_extension = etree.SubElement(extensions, qn("a:ext"), uri=SVG_EXTENSION)
        svg_blip = etree.SubElement(svg_extension, f"{{{SVG_NAMESPACE}}}svgBlip", nsmap={"asvg": SVG_NAMESPACE})
        svg_blip.set(qn("r:embed"), rel)
    inline(doc.add_paragraph(style="Caption"), caption, anchors)


def add_table(doc, grid, anchors):
    headers, *rows = grid
    if any(len(row) != len(headers) for row in rows):
        raise ValueError("A table row has a different number of cells than its header")
    table = doc.add_table(rows=0, cols=len(headers))
    table.style = "Table Grid"
    for index, values in enumerate((headers, *rows)):
        row = table.add_row()
        tr = row._tr.get_or_add_trPr()
        if index == 0:
            tr.append(element("w:tblHeader"))
        tr.append(element("w:cantSplit"))
        for cell, value in zip(row.cells, values):
            para = cell.paragraphs[0]
            para.paragraph_format.space_before = Pt(4)
            para.paragraph_format.space_after = Pt(4)
            inline(para, value, anchors)
            if index == 0:
                shade(cell._tc.get_or_add_tcPr())
                for run in para.runs:
                    run.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def table_cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def build(source, target, edition):
    lines = source.read_text(encoding="utf-8-sig").splitlines()
    headings = [m for line in lines if (m := HEADING.match(line))]
    if len([m for m in headings if m[1] == "#"]) != 1 or not lines or not lines[0].startswith("# "):
        raise ValueError("Start the guide with its unique # title")
    title = headings[0][2]
    sections = [m[2] for m in headings if m[1] == "##"]
    named_headings = [m[2] for m in headings if m[1] != "#"]
    keys = [slug(value) for value in named_headings]
    if len(set(keys)) != len(keys) or "" in keys:
        raise ValueError("Guide headings require unique, nonempty link names")
    anchors = {key: f"GuideSection{index}" for index, key in enumerate(keys, 1)}
    doc = Document()
    configure(doc, title, edition)
    doc.add_paragraph(title, style="Title")
    doc.add_paragraph(f"Documentation {edition}  /  Desktop 1.0.2", style="Guide Edition")

    index = 1
    while index < len(lines) and not lines[index].strip():
        index += 1
    intro_lines = []
    while index < len(lines) and lines[index].strip() and not HEADING.match(lines[index]):
        intro_lines.append(lines[index].strip())
        index += 1
    if intro_lines:
        inline(doc.add_paragraph(style="Guide Intro"), " ".join(intro_lines), anchors)
    doc.add_paragraph("In this guide", style="Guide Contents Label")
    for heading in sections:
        add_link(doc.add_paragraph(style="Guide Contents"), heading, f"#{slug(heading)}", anchors)

    number = None
    while index < len(lines):
        line = lines[index]
        index += 1
        if not line.strip():
            continue
        if match := LIST.match(line):
            bullet, count, value = match.groups()
            para = doc.add_paragraph(style="List Bullet" if bullet else "List Number")
            next_line = next((value for value in lines[index:] if value.strip()), "")
            if count == "1" and LIST.match(next_line):
                para.paragraph_format.keep_with_next = True
            number = None if bullet else add_number(para, doc, None, int(count))
            inline(para, value, anchors)
            continue
        number = None
        if match := HEADING.match(line):
            level, value = len(match[1]) - 1, match[2]
            heading = doc.add_heading(value, level=level)
            anchor = anchors[slug(value)]
            number_id = anchor.removeprefix("GuideSection")
            heading._p.insert(1, element("w:bookmarkStart", **{"w:id": number_id, "w:name": anchor}))
            heading._p.append(element("w:bookmarkEnd", **{"w:id": number_id}))
        elif line == "<!-- pagebreak -->":
            doc.add_page_break()
        elif line.startswith("```"):
            block = []
            while index < len(lines) and not lines[index].startswith("```"):
                block.append(lines[index])
                index += 1
            if index == len(lines):
                raise ValueError("Unclosed code fence")
            index += 1
            para = doc.add_paragraph("\n".join(block), style="Guide Code")
            shade(para._p.get_or_add_pPr())
            para.paragraph_format.keep_together = len(block) <= 16
        elif match := PICTURE.match(line):
            draw_picture(doc, source.parent / match[2], match[1], anchors)
        elif line.startswith("|") and index < len(lines) and re.fullmatch(r"[|\-: ]+", lines[index]):
            rows = [table_cells(line)]
            index += 1
            while index < len(lines) and lines[index].startswith("|"):
                rows.append(table_cells(lines[index]))
                index += 1
            add_table(doc, rows, anchors)
        else:
            paragraph = [line.strip()]
            while index < len(lines) and lines[index].strip() and not (
                HEADING.match(lines[index]) or LIST.match(lines[index]) or PICTURE.match(lines[index])
                or lines[index].startswith(("```", "|", "<!--"))
            ):
                paragraph.append(lines[index].strip())
                index += 1
            joined = " ".join(paragraph)
            previous = doc.paragraphs[-1]
            if joined.startswith("[") and "](" in joined and previous.style.name == "Normal":
                previous.paragraph_format.keep_with_next = True
            inline(doc.add_paragraph(), joined, anchors)
    target.parent.mkdir(parents=True, exist_ok=True)
    doc.save(target)
    with ZipFile(target) as package:
        invalid = package.testzip()
        if invalid:
            raise ValueError(f"Invalid Word package entry {invalid}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--edition", default="v1.2.0")
    args = parser.parse_args()
    build(args.source, args.target, args.edition)
