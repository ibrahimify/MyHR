# Build the MyHR guides

The edition's Markdown and its adjacent image folders are the guide sources. The
same renderer builds both Word documents. Microsoft Word exports the final PDF
with heading bookmarks, internal and external links, and document structure tags.

## Requirements

- Python with `python-docx`, `Pillow`, and `PyMuPDF`.
- Windows with Microsoft Word desktop for the PDF export.
- Aptos and Consolas for matching the published typography.

From the MyHR repository in PowerShell:

```powershell
python -m pip install python-docx Pillow PyMuPDF
$edition = "docs/guides/v1.2.0"
python scripts/guides/build.py "$edition/User_Guide.md" "$edition/MyHR_User_Guide.docx"
python scripts/guides/build.py "$edition/Developer_Guide.md" "$edition/MyHR_Developer_Guide.docx"
& ./scripts/guides/export-pdf.ps1 -Document @(
    "$edition/MyHR_User_Guide.docx",
    "$edition/MyHR_Developer_Guide.docx"
)
```

For a new edition, pass its version with `--edition`. Close open copies of the output
files before rebuilding. Review the rendered pages and click the links before publishing.

## Write and illustrate

Start with one `#` title and a short description. Use `##` for topics in the
linked contents and `###` for tasks inside a topic. Use numbered steps, fenced code
and descriptive links. A link within a guide uses the heading's lower-case,
hyphenated identifier.

An image line such as `![Validation preview](user-assets/import-validation.png)`
adds a caption and assistive text. Keep screenshots as native-resolution PNGs
captured with fictional data. Keep diagrams as SVGs. Word includes a PNG preview
for older consumers and uses the original vector drawing for supported exports.
