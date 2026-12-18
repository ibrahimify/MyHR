"""Build the developer guide DOCX using python-docx, Pillow and Windows fonts."""

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Mm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

BASE = "https://github.com/ibrahimify/MyHR"
DESKTOP = BASE + "/blob/v1.0.2/"
WEB = BASE + "/blob/web/"
OUTPUT = Path(__file__).resolve().parents[1] / "docs/guides/v1.1.0"

def element(tag, **attrs):
    result = OxmlElement("w:" + tag)
    for key, value in attrs.items():
        result.set(qn("w:" + key), str(value))
    return result


class Guide:
    def __init__(self):
        self.doc = Document()
        section = self.doc.sections[0]
        section.page_width, section.page_height = Mm(210), Mm(297)
        section.top_margin, section.bottom_margin = Mm(22), Mm(20)
        section.left_margin = section.right_margin = Mm(23)
        section.header_distance = section.footer_distance = Mm(11)
        for name, size, color, bold, font in (
            ("Normal", 11, "17212B", False, "Aptos"),
            ("Heading 1", 27, "17212B", True, "Aptos"),
            ("Heading 2", 14, "17212B", True, "Aptos"),
            ("Eyebrow", 9, "007F73", True, "Aptos"),
            ("Deck", 13, "455867", False, "Aptos"),
            ("Code", 9, "17212B", False, "Consolas"),
            ("Guide Note", 9, "455867", False, "Aptos"),
        ):
            styles = self.doc.styles
            style = styles[name] if name in styles else styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            style.font.name = font
            style.font.size = Pt(size)
            style.font.color.rgb = RGBColor.from_string(color)
            style.font.bold = bold
            style.paragraph_format.line_spacing = 1.12
            style.paragraph_format.space_before = Pt(9 if name == "Heading 2" else 0)
            style.paragraph_format.space_after = Pt(7)
        self.doc.styles["Eyebrow"].paragraph_format.keep_with_next = True
        props = self.doc.core_properties
        props.title = "MyHR Developer Guide"
        props.subject = "Desktop development, testing and release"
        props.author = "MyHR"
        props.last_modified_by = "MyHR"
        props.comments = "Developer documentation for MyHR desktop v1.0.2 and the separate web edition."
        props.created = props.modified = datetime.now(timezone.utc)
        header = section.header.paragraphs[0]
        header.style = "Guide Note"
        header.add_run("MyHR").bold = True
        header.add_run("   /   ENGINEERING")
        footer = section.footer.paragraphs[0]
        footer.style = "Guide Note"
        footer.paragraph_format.tab_stops.add_tab_stop(Mm(149))
        footer.add_run("MyHR Developer Guide   /   v1.1.0\t")
        footer._p.append(element("fldSimple", instr="PAGE"))

    def page(self, label, title, page=1, anchor=None):
        p = self.doc.add_paragraph(label, "Eyebrow")
        p.paragraph_format.page_break_before = page > 1
        heading = self.doc.add_heading(title, 1)
        if anchor:
            heading._p.insert(1, element("bookmarkStart", id=page, name=anchor))
            heading._p.append(element("bookmarkEnd", id=page))

    def text(self, text, style=None):
        return self.doc.add_paragraph(text, style)

    def title(self, heading):
        return self.doc.add_heading(heading, 2)

    def note(self, label, text):
        p = self.text("")
        p.add_run(label + " ").bold = True
        p.add_run(text)

    def code(self, text):
        p = self.text(text, "Code")
        p.paragraph_format.left_indent = Mm(3)
        p.paragraph_format.right_indent = Mm(3)
        p.paragraph_format.keep_together = True
        p._p.get_or_add_pPr().append(element("shd", fill="F1F5F6"))

    def link(self, p, title, url=None, anchor=None):
        link = OxmlElement("w:hyperlink")
        if url:
            rid = p.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
            link.set(qn("r:id"), rid)
        else:
            link.set(qn("w:anchor"), anchor)
        run = element("r")
        props = element("rPr")
        for item in (element("color", val="007F73"), element("u", val="single")):
            props.append(item)
        run.append(props)
        text = element("t")
        text.text = title
        run.append(text)
        link.append(run)
        p._p.append(link)

    def links(self, *pairs):
        p = self.text("")
        for i, (title, url) in enumerate(pairs):
            if i:
                p.add_run("    ")
            self.link(p, title, url)

    def table(self, headers, rows, left=58):
        widths = (left, 164-left)
        table = self.doc.add_table(rows=0, cols=2)
        table.autofit = False
        for col, width in zip(table.columns, widths):
            col.width = Mm(width)
        margins = element("tblCellMar")
        for side, value in (("top", 75), ("bottom", 75), ("left", 125), ("right", 125)):
            margins.append(element(side, w=value, type="dxa"))
        table._tbl.tblPr.append(margins)
        borders = element("tblBorders")
        borders.append(element("insideH", val="single", sz=4, color="D6E4E2"))
        table._tbl.tblPr.append(borders)
        for index, values in enumerate((headers, *rows)):
            row = table.add_row()
            row._tr.get_or_add_trPr().append(element("cantSplit"))
            if index == 0:
                row._tr.get_or_add_trPr().append(element("tblHeader"))
            for col, (cell, text) in enumerate(zip(row.cells, values)):
                cell.width = Mm(widths[col])
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                run = p.add_run(text)
                run.font.size = Pt(10)
                run.bold = index == 0 or col == 0
                cell._tc.get_or_add_tcPr().append(element("shd", fill="EDF7F5" if index == 0 else "FFFFFF"))

    def diagram(self, frames, alt, caption):
        image = Image.new("RGB", (1500, 232), "white")
        draw = ImageDraw.Draw(image)
        width = 410 if len(frames) == 3 else 304
        gap = (1500-width*len(frames)) // (len(frames)-1)
        title_font = ImageFont.truetype("segoeuib.ttf", 35)
        detail_font = ImageFont.truetype("segoeui.ttf", 28)
        for index, (title, detail) in enumerate(frames):
            x = index * (width + gap)
            draw.rounded_rectangle((x+1, 19, x+width-2, 210), radius=22,
                                   fill="#EDF7F5", outline="#9ACBC5", width=3)
            draw.text((x+width//2, 82), title, font=title_font, fill="#17212B", anchor="mm")
            draw.text((x+width//2, 135), detail, font=detail_font, fill="#455867", anchor="mm")
            if index < len(frames)-1:
                end = x + width + gap - 13
                draw.line((x+width+12, 116, end, 116), fill="#007F73", width=5)
                draw.polygon([(end, 116), (end-15, 106), (end-15, 126)], fill="#007F73")
        with TemporaryDirectory() as work:
            path = Path(work) / "flow.png"
            image.save(path)
            shape = self.doc.add_picture(str(path), width=Mm(164))
        shape._inline.docPr.set("descr", alt)
        self.doc.paragraphs[-1].paragraph_format.keep_with_next = True
        self.text(caption, "Guide Note")


def build():
    g = Guide()
    g.page("DEVELOPER DOCUMENTATION  /  v1.1.0", "MyHR Developer Guide")
    g.text("Build the desktop application, trace HR decisions to code, and verify changes before release.", "Deck")
    g.text("This edition covers desktop v1.0.2 and links to the separate browser project. Use the release tag to reproduce the desktop baseline. Use the thesis branch when contributing to the current desktop source.")
    g.title("Start the desktop application")
    g.text("Install Git and Python 3.12. Run these commands in PowerShell from a directory where you can create a checkout.")
    g.code(
        "git clone --branch v1.0.2 https://github.com/ibrahimify/MyHR.git\n"
        "Set-Location MyHR\n"
        "py -3.12 -m venv .venv\n"
        ".\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt\n"
        ".\\.venv\\Scripts\\python.exe main.py"
    )
    g.text("On a fresh source checkout, sign in as admin with admin123 or as hr_officer with hr123. These are development credentials. The Windows installer prompts for both passwords on first launch.")
    g.note("Database location", "Source startup creates myhr.db in the checkout. The installed launcher uses %LOCALAPPDATA%\\MyHR\\myhr.db on Windows.")
    g.title("Find a task")
    for title, anchor, page in (
        ("Understand the desktop architecture", "architecture", 2),
        ("Trace a business rule or approval", "workflow", 3),
        ("Run tests and diagnose failures", "verification", 4),
        ("Build and verify the Windows installer", "release", 5),
        ("Develop the separate browser edition", "web", 6),
    ):
        p = g.text("")
        g.link(p, title, anchor=anchor)
        p.add_run("  /  " + str(page))
    g.links(("Desktop release v1.0.2", BASE + "/releases/tag/v1.0.2"), ("Source repository", BASE))

    g.page("DESKTOP ENGINEERING", "Architecture", 2, "architecture")
    g.text("main.py initializes the database and starts the login window. On sign-in, MainWindow opens the available pages for that role. A page may call a shared helper or use SQLAlchemy directly for a workflow.")
    g.diagram(
        [("Desktop UI", "Main window and pages"), ("Database module", "SQLAlchemy and rules"), ("SQLite", "Local employee data")],
        "The desktop UI uses SQLAlchemy helpers and a local SQLite database.",
        "Desktop request path. Widget code runs in the same process as the business rules.",
    )
    g.table(("File or directory", "Start here when changing…"), [
        ("main.py", "Application startup, theme initialization and login."),
        ("src/ui/main_window.py", "Navigation, role visibility and page lifecycle."),
        ("src/ui/pages/", "Employees, hierarchy, promotions, sanctions, imports, audit and settings."),
        ("src/database/models.py", "Entities, columns, constraints and relationships."),
        ("src/database/connection.py", "Sessions, seed data, schema updates, eligibility and audit helpers."),
        ("src/services/reporting_service.py", "Report queries, filters and PDF output."),
        ("src/core/i18n.py", "English, Hungarian and Arabic application strings."),
        ("src/ui/theme.py", "Shared theme tokens. For dropdowns, use AppSelect in src/ui/components/app_select.py."),
    ], left=67)
    g.title("Schema and settings")
    g.text("Desktop startup calls Base.metadata.create_all and then _migrate_schema. A model edit alone does not add a column to an existing SQLite file. When changing schema, verify a fresh database and an upgrade from a disposable copy of an earlier database.")
    g.text("Company presentation preferences use QSettings. Personnel records and business policy live in SQLite.")
    g.links(("Desktop UI rules", DESKTOP + "docs/UI_RULES.md"), ("Desktop database code", DESKTOP + "src/database/connection.py"))

    g.page("BUSINESS RULES", "Trace a promotion", 3, "workflow")
    g.text("Start in src/ui/pages/promotions.py. _approve_promotion reads the employee, checks the active rule and obtains the decision evidence before opening the approval dialog.")
    g.diagram(
        [("Evaluate", "Read eligibility"), ("Review", "Operator confirms"), ("Write", "Employee + history"), ("Commit", "Include audit")],
        "Evaluate time eligibility. The operator confirms. The session commits the employee, history and audit changes.",
        "Promotion approval. The page stages the audit record in the same session as the employee and history changes.",
    )
    g.title("Eligibility calculation")
    g.text("calculate_months_remaining measures completed calendar months from the latest promotion or the join date. Since that start date, commendations credit months and unresolved sanctions add delay. Remaining months are floored at zero. The Other track has annual increment milestones and no next promotion level.")
    g.title("Approval and audit")
    g.text("The operator can cancel, review the employee or approve. Approval updates the level and salary, creates PromotionHistory, and calls log_action before session.commit(). The exception handler rolls back the transaction. log_action copies the operator’s username and full name into the audit record.")
    g.title("Boundaries to preserve")
    g.table(("Boundary", "Check when changing rules"), [
        ("Month arithmetic", "_months_between counts completed months. _add_months clamps forecast dates to the last valid day of a short month."),
        ("Annual increments", "Eligibility uses the join anniversary and the most recent recorded increment. It has a separate approval path."),
        ("Performance", "Review scores and warnings inform the operator’s decision. A score does not independently approve a promotion."),
        ("Audit history", "Keep operator snapshots and before/after values. The audit interface has no edit/delete action. The database file remains writable."),
    ])
    g.links(("Promotion handler", DESKTOP + "src/ui/pages/promotions.py"), ("Business rule tests", DESKTOP + "tests/test_business_logic.py"))

    g.page("VERIFICATION", "Test a change", 4, "verification")
    g.text("Run the suite from the repository root using the same Python environment as startup. The offscreen Qt backend lets test widgets run without a visible window.")
    g.code(
        '$env:QT_QPA_PLATFORM = "offscreen"\n'
        ".\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v\n"
        "Remove-Item Env:QT_QPA_PLATFORM"
    )
    g.table(("Change", "Targeted test module"), [
        ("Promotion, pay, audit identity", "tests/test_business_logic.py"),
        ("Desktop workflow, role UI, PDF or CSV", "tests/test_dashboard_smoke.py"),
        ("Large employee list or refresh", "tests/test_scale_smoke.py"),
        ("Dropdown or shared UI components", "tests/test_ui_component_policy.py"),
        ("Installed data path or first setup", "tests/test_windows_packaging.py and tests/test_windows_setup_ui.py"),
    ])
    g.title("Exercise the affected workflow")
    g.text("Use a disposable source database and fictional records. Try both roles where permissions matter. After testing a state change, inspect the employee record, the corresponding history and the audit entry.")
    g.note("Demo seeder", "scripts/seed_demo_company.py drops and recreates tables. Run it only from a disposable checkout with a disposable database.")
    g.title("Diagnose test failures")
    g.note("Top-level window does not appear.", "Clear QT_QPA_PLATFORM before launching the desktop application interactively.")
    g.note("Behavior differs by account.", "Check the account role and active status. Confirm whether the program is an installed build or a source run.")
    g.note("Scale check exceeds a ceiling.", "Identify the timed workflow in test_scale_smoke.py. Check row limits, lazy page creation and repeated per-employee queries before changing the ceiling.")
    g.links(("Desktop CI configuration", DESKTOP + ".github/workflows/ci.yml"), ("Desktop test source", BASE + "/tree/v1.0.2/tests"))

    g.page("WINDOWS RELEASE", "Build the installer", 5, "release")
    g.text("Build on 64-bit Windows. The desktop v1.0.2 release uses Python 3.13 for packaging, PyInstaller for bundling and Inno Setup for the installer. Begin at the v1.0.2 checkout used for release reproduction.")
    g.code(
        "py -3.13 -m venv .venv-build\n"
        '$buildPython = ".\\.venv-build\\Scripts\\python.exe"\n'
        "& $buildPython -m pip install -r packaging/requirements-windows-lock.txt\n"
        '$innoCompiler = "C:\\Program Files (x86)\\Inno Setup 7\\ISCC.exe"\n'
        ".\\packaging\\build-windows.ps1 -Python $buildPython -InnoCompiler $innoCompiler"
    )
    g.text("Adjust the compiler path to your Inno Setup installation. The v1.0.2 output is dist/thesis-1.0.2/MyHR-setup.exe.")
    g.title("Verify the actual artifact")
    g.code("Get-FileHash .\\dist\\thesis-1.0.2\\MyHR-setup.exe -Algorithm SHA256\nGet-AuthenticodeSignature .\\dist\\thesis-1.0.2\\MyHR-setup.exe")
    g.table(("Check", "Expected behavior"), [
        ("Fresh install", "MyHR starts from the Start Menu. First launch offers account setup and creates the per-user database."),
        ("Existing installation", "The same Windows user can update and sign in with existing credentials. Existing records remain available."),
        ("Uninstall and reinstall", "Program files and shortcuts are removed. A retained database is available when reinstalling under the same Windows account."),
        ("Public download", "A download without GitHub sign-in yields the intended file with the published SHA-256."),
    ])
    g.title("Protect user data")
    g.text("Keep the installer AppId stable for upgrades. Keep databases, backups and private configuration out of the bundle. Test installer workflows on disposable profiles and record release tests separately from source tests. The published v1.0.2 installer is unsigned.")
    g.links(("Packaging guide", DESKTOP + "packaging/README.md"), ("Windows launcher", DESKTOP + "packaging/windows_launcher.py"))

    g.page("BROWSER EDITION", "Develop the web app", 6, "web")
    g.text("The web application lives on the web branch. Its frontend uses Next.js, its backend uses FastAPI, and its schema changes use Alembic. Follow the web README for exact setup and dependency versions.")
    g.diagram(
        [("Browser", "Next.js UI"), ("API", "FastAPI"), ("Hosted data", "Supabase Auth + DB")],
        "The browser frontend calls FastAPI and the hosted web environment uses Supabase identity and PostgreSQL.",
        "Simplified hosted view. The browser also uses Supabase Auth for sign-in.",
    )
    g.title("Create a separate checkout")
    g.code("git clone --branch web https://github.com/ibrahimify/MyHR.git MyHR-web\nSet-Location MyHR-web")
    g.text("Use Python 3.12 and Node.js 20 as specified in the web README. Set up the backend with a disposable local SQLite database and run the web migrations against that database. Start the frontend in a second terminal and point it at the local API.")
    g.table(("Context", "Verify before starting"), [
        ("Local development", "The API health endpoint is http://127.0.0.1:8000/health. The frontend opens on http://localhost:3000."),
        ("Hosted preview", "The web deployment uses Vercel, Render and Supabase. Keep privileged keys and database credentials on the server."),
        ("Data separation", "The hosted database and desktop SQLite are separate. Never target the desktop file with web migrations."),
        ("Identity", "Use an authorized hosted account for the preview. Keep local authentication limited to local development."),
    ])
    g.links(("Web setup instructions", WEB + "README.md#local-development"), ("Web deployment guide", WEB + "docs/WEB_PREVIEW_DEPLOYMENT.md"))
    g.title("Report a defect")
    g.text("Include the app version or commit, operating system, reproduction steps and expected result. A synthetic example and a redacted screenshot usually give maintainers enough context.")
    g.links(("MyHR issues", BASE + "/issues"))

    OUTPUT.mkdir(parents=True, exist_ok=True)
    g.doc.save(OUTPUT / "MyHR_Developer_Guide.docx")


if __name__ == "__main__":
    build()
