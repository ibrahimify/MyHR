"""Validate and stage only public landing assets; no third-party build dependencies."""
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parent / "dist" / "landing"


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"Duplicate ID: {attrs['id']}"
            self.ids.add(attrs["id"])
        for attr in ("src", "href"):
            if attr in attrs:
                self.refs.append(attrs[attr])


def build():
    parser = PageLinks()
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    parser.feed(html)
    css = (ROOT / "styles.css").read_text(encoding="utf-8")
    refs = parser.refs + re.findall(r'url\("([^\"]+)"\)', css)
    for ref in refs:
        if ref.startswith("#"):
            assert ref == "#" or ref[1:] in parser.ids, f"Missing section: {ref}"
        elif not ref.startswith(("https://", "mailto:")):
            path = (ROOT / ref).resolve()
            assert path.is_relative_to(ROOT), f"Asset escapes landing directory: {ref}"
            assert path.is_file() and path.stat().st_size, f"Missing asset: {ref}"
    assert "figma.com/api/mcp/asset" not in html + css, "Temporary Figma URL"
    for path in (ROOT / "index.html", ROOT / "README.md", ROOT.parent / "README.md"):
        assert "\u2014" not in path.read_text(encoding="utf-8"), f"Em dash in {path.name}"
    assert not re.search(r'(src|href)="/(?!/)', html), "Root-relative path breaks project Pages"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    # A cached stylesheet from an earlier release can break newer markup.
    # Give each CSS/JS revision its own URL instead of relying on cache expiry.
    for name in ("styles.css", "main.js"):
        source = ROOT / name
        digest = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
        versioned = f"{source.stem}.{digest}{source.suffix}"
        html = html.replace(f'"./{name}"', f'"./{versioned}"')
        shutil.copy2(source, OUTPUT / versioned)
    (OUTPUT / "index.html").write_text(html, encoding="utf-8")
    shutil.copytree(ROOT / "assets", OUTPUT / "assets", dirs_exist_ok=True)
    (OUTPUT / ".nojekyll").touch()
    print(f"Validated {len(refs)} references; static output: {OUTPUT}")


if __name__ == "__main__":
    build()
