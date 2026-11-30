"""Bounded CSV/XLSX parsing. Spreadsheet formulas are never evaluated."""
import csv
import json
import posixpath
import re
from datetime import datetime, timedelta
from io import BytesIO, StringIO
from zipfile import ZipFile, BadZipFile, ZIP_DEFLATED
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from xml.sax.saxutils import escape

from fastapi import HTTPException
from app.schemas.employees import EmployeeCreate
from src.services.import_format import TEMPLATE_HEADERS, REQUIRED_COLUMNS, COLUMN_ALIASES, _cell_to_text, _excel_col_index

MAX_BYTES = 1_000_000
MAX_ROWS = 500
N = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def header(value):
    import re
    key = re.sub(r"[^a-z0-9]+", "_", str(value or "").strip().lower()).strip("_")
    # Numeric API foreign keys keep their meaning; desktop aliases remain shared.
    return key if key in EmployeeCreate.model_fields else COLUMN_ALIASES.get(key, key)


def records(headers, matrix):
    headers = [header(value) for value in headers]
    allowed = set(EmployeeCreate.model_fields) | set(TEMPLATE_HEADERS)
    if not headers or any(not value for value in headers) or len(set(headers)) != len(headers) or set(headers) - allowed:
        raise HTTPException(422, "CSV headers must be unique employee/onboarding field names from the template.")
    required = set(REQUIRED_COLUMNS) if "title_id" not in headers else {name for name, field in EmployeeCreate.model_fields.items() if field.is_required()}
    if required - set(headers):
        raise HTTPException(422, "Missing required columns: " + ", ".join(sorted(required - set(headers))))
    rows = []
    for values in matrix:
        if len(values) > len(headers):
            raise HTTPException(422, "A row has more cells than headers.")
        if not any(str(value or "").strip() for value in values):
            continue
        rows.append({key: _cell_to_text(value) for key, value in zip(headers, values) if _cell_to_text(value)})
        if len(rows) > MAX_ROWS:
            raise HTTPException(422, "Imports are limited to 500 rows.")
    if not rows:
        raise HTTPException(422, "The file contains no employee rows.")
    if len(json.dumps(rows).encode()) > MAX_BYTES:
        raise HTTPException(422, "Expanded employee data must be at most 1 MB.")
    return rows


def parse_csv(content):
    if len(content.encode("utf-8")) > MAX_BYTES:
        raise HTTPException(422, "CSV must be at most 1 MB.")
    try:
        reader = csv.reader(StringIO(content.lstrip("\ufeff")), strict=True)
        return records(next(reader, []), reader)
    except csv.Error as exc:
        raise HTTPException(422, "CSV could not be parsed.") from exc


def parse_xlsx(data):
    if len(data) > MAX_BYTES:
        raise HTTPException(422, "XLSX must be at most 1 MB.")
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 100 or sum(item.file_size for item in entries) > 8_000_000 or len({item.filename for item in entries}) != len(entries):
                raise ValueError("Archive expansion exceeds the import limit.")
            if any(item.flag_bits & 1 or item.filename.startswith("/") or ".." in item.filename.split("/") for item in entries):
                raise ValueError("Unsafe spreadsheet archive.")
            def xml(name):
                content = archive.read(name)
                return ET.fromstring(content, forbid_dtd=True, forbid_entities=True, forbid_external=True)
            workbook = xml("xl/workbook.xml")
            sheet = workbook.find("a:sheets/a:sheet", N)
            if sheet is None:
                raise ValueError("No worksheet.")
            relationship = sheet.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            links = xml("xl/_rels/workbook.xml.rels")
            link = next((item for item in links if item.attrib.get("Id") == relationship), None)
            if link is None or link.attrib.get("TargetMode") == "External":
                raise ValueError("Invalid worksheet relationship.")
            target = link.attrib["Target"]
            path = posixpath.normpath(target.lstrip("/") if target.startswith("/") else "xl/" + target)
            if not path.startswith("xl/worksheets/"):
                raise ValueError("Invalid worksheet path.")
            strings = []
            if "xl/sharedStrings.xml" in archive.namelist():
                strings = ["".join(item.itertext()) for item in xml("xl/sharedStrings.xml").findall("a:si", N)]
            values = []
            for row in xml(path).findall("a:sheetData/a:row", N):
                cells = []
                seen = set()
                for cell in row.findall("a:c", N):
                    reference = cell.attrib.get("r", "")
                    if not re.fullmatch(r"[A-Z]{1,2}[1-9][0-9]*", reference):
                        raise ValueError("Invalid cell reference.")
                    column = _excel_col_index(reference)
                    if column > 64:
                        raise ValueError("Too many columns.")
                    if column in seen: raise ValueError("Duplicate cell reference.")
                    seen.add(column)
                    while len(cells) < column: cells.append("")
                    kind = cell.attrib.get("t")
                    value = cell.findtext("a:v", default="", namespaces=N)
                    if kind == "inlineStr": value = "".join(cell.find("a:is", N).itertext())
                    elif kind == "s":
                        index = int(value)
                        if index < 0: raise ValueError("Invalid shared string reference.")
                        value = strings[index]
                    cells[column - 1] = value
                if any(cells): values.append(cells)
                if len(values) > MAX_ROWS + 1:
                    raise ValueError("Imports are limited to 500 rows.")
            if not values:
                raise ValueError("No employee rows.")
            headers = values.pop(0)
            date1904 = workbook.find("a:workbookPr", N)
            epoch1904 = date1904 is not None and date1904.attrib.get("date1904") in ("1", "true")
            for row in values:
                for i, name in enumerate(headers):
                    if header(name) in ("join_date", "date_of_birth") and i < len(row) and row[i] and str(row[i]).replace(".", "", 1).isdigit():
                        serial = float(row[i])
                        origin = datetime(1904, 1, 1) if epoch1904 else datetime(1899, 12, 30)
                        offset = serial + (1 if not epoch1904 and 0 < serial < 60 else 0)
                        row[i] = (origin + timedelta(days=offset)).strftime("%Y-%m-%d")
            return records(headers, values)
    except (BadZipFile, KeyError, ValueError, IndexError, AttributeError, ET.ParseError, DefusedXmlException, OverflowError, RuntimeError, NotImplementedError) as exc:
        raise HTTPException(422, "XLSX could not be parsed safely. Check its format, cell references and expansion limits.") from exc


def xlsx_template(headers):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        archive.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        archive.writestr("xl/workbook.xml", '<workbook xmlns="'+N['a']+'" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Employees" sheetId="1" r:id="rId1"/></sheets></workbook>')
        archive.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        # Cell references are required by our bounded parser and Excel readers.
        def letters(index):
            result = ""
            while index: index, digit = divmod(index-1, 26); result = chr(65+digit) + result
            return result
        cells = ''.join(f'<c r="{letters(i)}1" t="inlineStr"><is><t>{escape(value)}</t></is></c>' for i,value in enumerate(headers,1))
        archive.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="'+N['a']+'"><sheetData><row r="1">'+cells+'</row></sheetData></worksheet>')
    return stream.getvalue()
